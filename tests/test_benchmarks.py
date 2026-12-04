import asyncio
import json
import sys
import os
import pytest
from benchmarks.policy import BenchmarkPolicy, BenchmarkProxy
from benchmarks.live import run_live
from benchmarks.mind2web import observation, score, aggregate
from benchmarks.mind2web import run_offline
import httpx


async def test_benchmark_policy_exact_origin_and_pins():
    policy = BenchmarkPolicy({'http://example.test:8123': ['127.0.0.1']})
    await policy.validate('http://example.test:8123/path')
    for url in ('http://example.test:8124', 'https://example.test:8123',
                'http://example.test.evil:8123', 'http://secret@example.test:8123', 'file:///tmp/a'):
        with pytest.raises(ValueError):
            await policy.validate(url)
    proxy = BenchmarkProxy(policy)
    assert proxy.allowed_destination('http', 'example.test', 8123)
    assert not proxy.allowed_destination('https', 'example.test', 8123)
    assert not proxy.allowed_destination('http', 'attacker.test', 8123)
    with pytest.raises(ValueError):
        await proxy.connect('attacker.test', 8123)


def test_offline_observation_excludes_current_and_future_labels():
    task = {'confirmed_task': 'Choose the right thing', 'action_reprs': ['SECRET_ANSWER'], 'actions': [
        {'cleaned_html': '<button backend_node_id="1">Go</button>',
         'operation': {'op': 'TYPE', 'value': 'SECRET_ANSWER'},
         'pos_candidates': [{'backend_node_id': '1', 'rank': 0}]},
        {'operation': {'op': 'TYPE', 'value': 'FUTURE_SECRET'}}]}
    data = observation(task, 0, 1000)
    assert 'SECRET' not in json.dumps(data) and 'pos_candidates' not in data
    assert score(task['actions'][0], {'backend_node_id': '1', 'op': 'TYPE', 'value': 'SECRET_ANSWER'})['step_success'] == 1
    assert score(task['actions'][0], {})['step_success'] == 0
    rows = [{'annotation_id': 'a', **score(task['actions'][0], {})},
            {'annotation_id': 'b', **score(task['actions'][0], {'backend_node_id': '1', 'op': 'TYPE', 'value': 'SECRET_ANSWER'})}]
    assert aggregate(rows)['macro']['step_success'] == .5


async def test_offline_runner_keeps_invalid_predictions_in_denominator(tmp_path, monkeypatch):
    dataset = tmp_path / 'data'
    dataset.mkdir()
    tasks = [{'annotation_id': 'task', 'confirmed_task': 'Click then type', 'actions': [
        {'action_uid': 'a', 'cleaned_html': '<button backend_node_id="1">Start</button>',
         'operation': {'op': 'CLICK', 'value': ''}, 'pos_candidates': [{'backend_node_id': '1'}]},
        {'action_uid': 'b', 'cleaned_html': '<input backend_node_id="2">',
         'operation': {'op': 'TYPE', 'value': 'private-ground-truth'}, 'pos_candidates': [{'backend_node_id': '2'}]}]}]
    (dataset / 'part.json').write_text(json.dumps(tasks))
    calls = []
    def respond(request):
        body = json.loads(request.content)
        assert 'private-ground-truth' not in json.dumps(body)
        calls.append(body)
        content = json.dumps({'backend_node_id': '1', 'op': 'CLICK', 'value': ''}) if len(calls) == 1 else 'invalid'
        return httpx.Response(200, json={'message': {'content': content}})
    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, 'AsyncClient', lambda **kwargs: original(**kwargs, transport=httpx.MockTransport(respond)))
    output = tmp_path / 'out'
    output.mkdir()
    result = await run_offline({'dataset': str(dataset), 'task_ids': ['task'], 'ollama_url': 'http://localhost:11434', 'model': 'test'}, output)
    assert result['metrics']['steps'] == 2
    assert result['metrics']['macro']['step_success'] == .5
    assert len((output / 'predictions.jsonl').read_text().splitlines()) == 2


async def test_adapter_setup_error_has_no_false_zero_reward():
    result = await run_live({'suite': 'fixture', 'task_id': 'local', 'seed': 1,
        'worker_python': 'missing-benchmark-interpreter', 'approval_mode': 'benchmark-preauthorized',
        'destinations': {'http://example.test': ['127.0.0.1']}})
    assert result['status'] == 'ADAPTER_ERROR'
    assert result['reward'] is None and result['error_stage'] == 'initialize'


async def test_live_adapter_same_browser_official_contract_and_dispatcher():
    body = b'''<h1>Adapter form</h1><p>Enter a name to complete this local integration fixture.</p>
    <label>Name<input></label><button onclick="document.querySelector('output').textContent='Saved '+document.querySelector('input').value+' successfully'">Submit</button><output></output>'''
    async def serve(reader, writer):
        try:
            await reader.readuntil(b'\r\n\r\n')
            writer.write(b'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Length: ' + str(len(body)).encode() + b'\r\nConnection: close\r\n\r\n' + body)
            await writer.drain()
        finally:
            writer.close()
            await writer.wait_closed()
    server = await asyncio.start_server(serve, '127.0.0.1', 0)
    port = server.sockets[0].getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    calls = 0
    async def chat(messages):
        nonlocal calls
        calls += 1
        if calls == 1:
            name, args = 'get_page_state', {}
        else:
            data = json.loads(messages[-1]['content'])
            state = data if calls == 2 else data['state']
            label = 'Name' if calls == 2 else 'Submit'
            ref = next(n['ref'] for n in state['nodes'] if n['name'] == label)
            name = 'type' if calls == 2 else 'click'
            args = {'scoped_ref': ref, 'text': 'Adapter Test'} if calls == 2 else {
                'scoped_ref': ref, 'postcondition': {'kind': 'text', 'selector': 'output', 'value': 'Saved Adapter Test successfully'}}
        return {'tool_calls': [{'function': {'name': name, 'arguments': args}}]}
    try:
        result = await run_live({'suite': 'fixture', 'task_id': 'local-contract', 'seed': 1,
            'start_url': url, 'worker_python': os.getenv('AGENTRA_BENCHMARK_TEST_PYTHON', sys.executable), 'max_steps': 4,
            'destinations': {url: ['127.0.0.1']}, 'approval_mode': 'benchmark-preauthorized'}, chat_override=chat)
        assert result['reward'] == 1, result
        assert result['evaluator_terminated'] is True
        assert [r['status'] for r in result['receipts']] == ['VERIFIED', 'VERIFIED']
        assert len(result['validations']) == 2
        assert 'teardown_error_type' not in result
    finally:
        server.close()
        await server.wait_closed()
