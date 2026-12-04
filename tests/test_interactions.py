import asyncio
import json
import httpx
import pytest
from agentra.research import ResearchRunner, ResearchJob, TaskDecision
from agentra.session_manager import SessionManager
from fastapi.testclient import TestClient
from agentra.server import app, research
from agentra.research import ACTIVE_JOB


async def test_model_tools_are_scoped_to_active_task(monkeypatch):
    payloads = []
    def respond(request):
        payloads.append(json.loads(request.content))
        return httpx.Response(200, json={'message': {'role': 'assistant', 'content': 'done'},
            'model': 'test-model', 'eval_duration': 2000000000, 'eval_count': 12,
            'load_duration': 1000000, 'unexpected': 'must not enter metrics'})
    original_client = httpx.AsyncClient
    monkeypatch.setattr(httpx, 'AsyncClient', lambda **kwargs: original_client(
        **kwargs, transport=httpx.MockTransport(respond)))
    runner = ResearchRunner(SessionManager())
    unrelated = ResearchJob('other', 'test', 'Other task', 12, allow_interactions=True, allow_screenshots=True)
    unrelated.status = 'RUNNING'
    runner.jobs['other'] = unrelated
    await runner.chat([])
    assert 'click' not in {t['function']['name'] for t in payloads[-1]['tools']}
    job = ResearchJob('active', 'test', 'Current task', 12, allow_interactions=True)
    token = ACTIVE_JOB.set(job)
    try:
        await runner.chat([])
        names = {t['function']['name'] for t in payloads[-1]['tools']}
        assert 'click' in names and 'get_screenshot' not in names
        job.allow_screenshots = True
        await runner.chat([{'role': 'user', 'content': 'image', 'images': ['encoded-image']}])
        assert 'get_screenshot' in {t['function']['name'] for t in payloads[-1]['tools']}
        assert payloads[-1]['messages'][0]['images'] == ['encoded-image']
        assert job.metrics['model'] == 'test-model'
        assert job.metrics['model_calls'][-1]['eval_count'] == 12
        assert job.metrics['model_calls'][-1]['eval_duration'] == 2000000000
        assert 'unexpected' not in job.metrics['model_calls'][-1]
    finally:
        ACTIVE_JOB.reset(token)
    await runner.chat([])
    assert 'click' not in {t['function']['name'] for t in payloads[-1]['tools']}


@pytest.fixture
async def setup():
    manager = SessionManager()
    await manager.start()
    session = await manager.create('test')
    runner = ResearchRunner(manager)
    job = ResearchJob('job', 'test', 'Fill the demo form', 20, allow_interactions=True)
    page = session.pages['tab_0']
    await page.set_content('<h1>Demo form</h1><label>Name<input></label><button onclick="document.querySelector(\'output\').textContent=\'Submission received successfully\'">Submit</button><output></output>')
    try:
        yield runner, job, session, page
    finally:
        await manager.close()


async def wait_proposal(job):
    async with asyncio.timeout(10):
        while job.pending_action is None:
            await asyncio.sleep(.01)


async def test_form_requires_approval_and_executes_once(setup, monkeypatch):
    runner, job, session, page = setup
    monkeypatch.setenv('AGENTRA_APPROVER_TOKEN', 'a'*40)
    state = await runner.execute(job, session, 'get_page_state', {})
    ref = next(n['ref'] for n in state['nodes'] if n['name'] == 'Name')
    task = asyncio.create_task(runner.execute(job, session, 'type', {'scoped_ref':ref, 'text':'Demo User'}))
    await wait_proposal(job)
    assert await page.locator('input').input_value() == ''
    assert 'Demo User' not in str(job.public())
    decision = TaskDecision(action_id=job.pending_action['action_id'], approval_token='a'*40, approve=True)
    with pytest.raises(PermissionError):
        runner.decide(job, decision.model_copy(update={'approval_token': __import__('pydantic').SecretStr('bad')}))
    runner.decide(job, decision)
    with pytest.raises(ValueError): runner.decide(job, decision)
    assert (await task)['status'] == 'VERIFIED'
    assert await page.locator('input').input_value() == 'Demo User'
    state = await runner.execute(job, session, 'get_page_state', {})
    ref = next(n['ref'] for n in state['nodes'] if n['name'] == 'Submit')
    task = asyncio.create_task(runner.execute(job, session, 'click', {'scoped_ref':ref,
        'postcondition': {'kind':'text','selector':'output','value':'Submission received successfully'}}))
    await wait_proposal(job)
    runner.decide(job, TaskDecision(action_id=job.pending_action['action_id'],approval_token='a'*40,approve=True))
    assert (await task)['status'] == 'VERIFIED'
    assert 'Submission received successfully' in (await page.locator('output').inner_text())


async def test_cancel_cleans_proposal(setup):
    runner, job, session, page = setup
    state = await runner.execute(job, session, 'get_page_state', {})
    ref = next(n['ref'] for n in state['nodes'] if n['name'] == 'Name')
    task = asyncio.create_task(runner.execute(job, session, 'type', {'scoped_ref':ref,'text':'Must not run'}))
    await wait_proposal(job)
    task.cancel()
    with pytest.raises(asyncio.CancelledError): await task
    assert not session.pending and job.pending_action is None
    assert await page.locator('input').input_value() == ''


async def test_consent_and_stale_target(setup, monkeypatch):
    runner, job, session, page = setup
    with pytest.raises(ValueError, match='Screenshot'):
        await runner.execute(job, session, 'get_screenshot', {})
    job.allow_screenshots = True
    screenshot = await runner.execute(job, session, 'get_screenshot', {})
    assert screenshot['status'] == 'IMAGE_AVAILABLE'
    assert any(n['name'] == 'Name' and n['ref'] for n in screenshot['state']['nodes'])
    from agentra.state_engine import resolve
    image_ref = next(n['ref'] for n in screenshot['state']['nodes'] if n['name'] == 'Name')
    assert await (await resolve(session, image_ref)).count() == 1
    assert job.image and 'image' not in job.public()
    monkeypatch.setenv('AGENTRA_APPROVER_TOKEN', 'a'*40)
    state = await runner.execute(job, session, 'get_page_state', {})
    ref = next(n['ref'] for n in state['nodes'] if n['name'] == 'Name')
    task = asyncio.create_task(runner.execute(job, session, 'type', {'scoped_ref':ref,'text':'Should not run'}))
    await wait_proposal(job)
    await page.locator('input').evaluate("e=>e.setAttribute('disabled','')")
    runner.decide(job,TaskDecision(action_id=job.pending_action['action_id'],approval_token='a'*40,approve=True))
    assert (await task)['status'] == 'STALE_REFERENCE_ERROR'
    assert await page.locator('input').input_value() == ''


async def test_select_check_and_reject(setup, monkeypatch):
    runner, job, session, page = setup
    monkeypatch.setenv('AGENTRA_APPROVER_TOKEN', 'a'*40)
    await page.set_content('<h1>Preferences</h1><p>Select the demonstration options before continuing to the next step.</p><label>Plan<select><option value="basic">Basic</option><option value="pro">Pro</option></select></label><label>Accept<input type="checkbox"></label>')
    for name, label, extra in [('select_option','Plan',{'value':'pro'}),('check','Accept',{})]:
        state=await runner.execute(job,session,'get_page_state',{})
        ref=next(n['ref'] for n in state['nodes'] if n['name']==label)
        task=asyncio.create_task(runner.execute(job,session,name,{'scoped_ref':ref,**extra}))
        await wait_proposal(job)
        runner.decide(job,TaskDecision(action_id=job.pending_action['action_id'],approval_token='a'*40,approve=True))
        assert (await task)['status']=='VERIFIED'
    assert await page.locator('select').input_value()=='pro'

    assert await page.locator('input').is_checked()
    state=await runner.execute(job,session,'get_page_state',{})
    ref=next(n['ref'] for n in state['nodes'] if n['name']=='Plan')
    task=asyncio.create_task(runner.execute(job,session,'select_option',{'scoped_ref':ref,'value':'basic'}))
    await wait_proposal(job)
    runner.decide(job,TaskDecision(action_id=job.pending_action['action_id'],approval_token='a'*40,approve=False))
    assert (await task)['status']=='REJECTED'
    assert job.status=='HUMAN_REQUIRED' and not session.pending
    assert await page.locator('select').input_value()=='pro'


async def test_popup_tabs_read_action_and_closed_tab(setup, monkeypatch):
    runner, job, session, page = setup
    monkeypatch.setenv('AGENTRA_APPROVER_TOKEN', 'a'*40)
    await session.context.route('https://demo.example/**', lambda route: route.fulfill(
        content_type='text/html', body='<h1>Popup form</h1><p>This is the second tab for the browser interaction test. Read this page and enter a name in its form.</p><label>Popup name<input></label>'))
    async with page.expect_popup() as popup_info:
        await page.evaluate("window.open('https://demo.example/popup')")
    popup = await popup_info.value
    await popup.wait_for_load_state()
    tabs = await runner.execute(job, session, 'list_tabs', {})
    tab_id = next(t['tab_id'] for t in tabs['tabs'] if t['url'].endswith('/popup'))
    await runner.execute(job, session, 'switch_tab', {'tab_id': tab_id})
    assert (await runner.execute(job, session, 'read_page', {'offset': 0}))['url'].endswith('/popup')
    state = await runner.execute(job, session, 'get_page_state', {})
    ref = next(n['ref'] for n in state['nodes'] if n['name'] == 'Popup name')
    # The action reference controls the target tab, even when another tab is selected.
    await runner.execute(job, session, 'switch_tab', {'tab_id': 'tab_0'})
    task = asyncio.create_task(runner.execute(job, session, 'type', {'scoped_ref': ref, 'text': 'Popup only'}))
    await wait_proposal(job)
    runner.decide(job, TaskDecision(action_id=job.pending_action['action_id'], approval_token='a'*40, approve=True))
    result = await task
    assert result['status'] == 'VERIFIED' and result['observation']['url'].endswith('/popup')
    assert job.active_tab == tab_id
    assert await popup.locator('input').input_value() == 'Popup only'
    assert await page.locator('input').input_value() == ''
    await popup.close()
    with pytest.raises(ValueError, match='closed'):
        await runner.execute(job, session, 'read_page', {'offset': 0})
    with pytest.raises(ValueError, match='closed'):
        await runner.execute(job, session, 'switch_tab', {'tab_id': tab_id})
    assert len((await runner.execute(job, session, 'list_tabs', {}))['tabs']) == 1
    job.allow_interactions = False
    with pytest.raises(ValueError, match='not enabled'):
        await runner.execute(job, session, 'switch_tab', {'tab_id': 'tab_0'})

def test_decision_api_hides_other_tenants_and_checks_credential(monkeypatch):
    monkeypatch.setenv('AGENTRA_TOKENS', '{"owner":"'+'x'*40+'","other":"'+'y'*40+'"}')
    monkeypatch.setenv('AGENTRA_APPROVER_TOKEN','a'*40)
    monkeypatch.setattr(research,'jobs',{'job':ResearchJob('job','owner','demo',12)})
    client=TestClient(app)
    body={'action_id':'proposal','approval_token':'a'*40,'approve':True}
    assert client.post('/tasks/job/decision',json=body).status_code==401
    assert client.post('/tasks/job/decision',headers={'Authorization':'Bearer '+'y'*40},json=body).status_code==404
    headers={'Authorization':'Bearer '+'x'*40}
    assert client.post('/tasks/job/decision',headers=headers,json={**body,'approval_token':'bad'}).status_code==403
    assert client.post('/tasks/job/decision',headers=headers,json=body).status_code==409
