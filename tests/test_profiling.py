import json
from types import SimpleNamespace
import httpx
import pytest
from scripts.profile_tasks import main, summarize


def test_summary_retains_failures_and_separates_completed_latency():
    result = summarize([
        {'wall_seconds': 10, 'task_completed': True},
        {'wall_seconds': 100, 'task_completed': False},
    ])
    assert result['attempts'] == 2 and result['completed'] == 1
    assert result['elapsed_all_seconds']['p50'] == 55
    assert result['elapsed_all_seconds']['p95'] == 95.5
    assert result['elapsed_completed_seconds']['p50'] == 10
    assert summarize([])['elapsed_all_seconds']['p95'] is None


async def test_profile_api_records_metrics_and_cleans_session(tmp_path, monkeypatch):
    monkeypatch.setenv('AGENTRA_PROFILE_TOKEN', 'test-secret-token')
    monkeypatch.setenv('AGENTRA_APPROVER_TOKEN', 'test-approval-secret')
    requests = []
    def respond(request):
        requests.append(request)
        if request.url.path == '/tasks':
            body = json.loads(request.content)
            assert body['allow_interactions'] is False
            return httpx.Response(200, json={'id': 'j', 'session_id': 's', 'status': 'ANSWER_READY',
                'task_completed': True, 'metrics': {'model_seconds': 2, 'tool_seconds': 1}})
        return httpx.Response(200, json={})
    original = httpx.AsyncClient
    monkeypatch.setattr(httpx, 'AsyncClient', lambda **kwargs: original(**kwargs, transport=httpx.MockTransport(respond)))
    output = tmp_path / 'run'
    await main(SimpleNamespace(output=str(output), url='http://localhost:8000', ollama_url='http://localhost:11434',
        runs=1, max_steps=2, prompt='Read example.com'))
    report_text = (output / 'report.json').read_text()
    report = json.loads(report_text)
    assert report['summary']['completed'] == 1
    assert 'test-secret-token' not in report_text and 'test-approval-secret' not in report_text
    assert any(r.method == 'DELETE' and r.url.path == '/sessions/s' for r in requests)
    assert all('authorization' not in r.headers for r in requests if r.url.port == 11434)
