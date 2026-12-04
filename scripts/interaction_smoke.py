"""Real local-Qwen form smoke test. Only allowlisted synthetic edits are approved.

Run: python -m scripts.interaction_smoke (Ollama must be running).
No fixture traffic reaches the internet; all other browser requests are aborted.
"""
import asyncio
import json
import os
import secrets
from pathlib import Path
from agentra.session_manager import SessionManager
from agentra.research import ResearchRunner, ResearchRequest, TaskDecision

HTML = '''<h1>Local interaction demonstration</h1><p>Fill the name, then submit this synthetic form. No account or external transaction is involved.</p>
<label>Name<input id="name"></label><button onclick="document.querySelector('output').textContent='Submission received successfully for '+document.querySelector('input').value">Submit</button><output></output>'''

class DemoManager(SessionManager):
    async def create(self, tenant):
        session = await super().create(tenant)
        async def route(r):
            if r.request.url == 'https://demo.example/form':
                await r.fulfill(status=200,content_type='text/html',body=HTML)
            else:
                await r.abort()
        await session.context.route('**/*', route)
        await session.pages['tab_0'].goto('https://demo.example/form')
        return session

async def main():
    secret=secrets.token_urlsafe(40)
    os.environ['AGENTRA_APPROVER_TOKEN']=secret
    manager=DemoManager();await manager.start()
    runner=ResearchRunner(manager)
    job=runner.start('demo',ResearchRequest(prompt='The browser already contains the local demonstration form. Do not navigate. Get page state, type Demo User into Name, get fresh page state, and click Submit. For the click use postcondition kind=text, selector=output, value=Submission received successfully for Demo User. Read the resulting confirmation and finish with its exact source quote.',approval_token=secret,allow_interactions=True,max_steps=16))
    try:
        async with asyncio.timeout(900):
            while job.worker and not job.worker.done():
                if job.pending_action and job.decision and not job.decision.done():
                    session=manager.sessions[job.session_id]
                    action,_=session.pending[job.pending_action['action_id']]
                    allowed=(action.kind=='TYPE' and action.text=='Demo User') or (action.kind=='CLICK' and action.postcondition and action.postcondition.selector=='output' and action.postcondition.value=='Submission received successfully for Demo User')
                    runner.decide(job,TaskDecision(action_id=job.pending_action['action_id'],approval_token=secret,approve=bool(allowed)))
                    print('Synthetic fixture decision:',action.kind,bool(allowed),flush=True)
                await asyncio.sleep(.2)
        page=manager.sessions[job.session_id].pages['tab_0']
        effect=await page.locator('output').inner_text()
        result={'status':job.status,'completed':job.completed,'effect':effect,'events':job.events}
        Path('interaction-smoke-result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
        print(json.dumps(result,indent=2))
        assert effect=='Submission received successfully for Demo User' and job.completed
    finally:
        await runner.close();await manager.close()

if __name__=='__main__':asyncio.run(main())
