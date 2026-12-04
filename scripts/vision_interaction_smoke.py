"""Real model screenshot-to-form smoke; all traffic stays in an isolated fixture.

python -m scripts.vision_interaction_smoke
The code exists only as canvas pixels, never in model-visible DOM text.
The fixture reviewer approves only numeric entry and the fixed Check button.
"""
import asyncio
import json
import os
from pathlib import Path
import secrets
import time
import httpx
from agentra.research import ResearchRunner, ResearchRequest, TaskDecision
from agentra.session_manager import SessionManager


class FixtureManager(SessionManager):
    def __init__(self, code):
        super().__init__()
        self.code = code

    async def create(self, owner):
        session = await super().create(owner)
        async def route(r):
            if r.request.url != 'https://demo.example/vision':
                await r.abort()
                return
            await r.fulfill(content_type='text/html', body='''<style>body{font:24px sans-serif;padding:30px;background:white;color:black}input,button{font:24px sans-serif;margin:15px}</style>
                <h1>Visual entry demonstration</h1><p>Read the four digits displayed in the canvas, enter them below and check the result.</p>
                <canvas width="500" height="150"></canvas><br><label>Code<input maxlength="4"></label><button>Check</button><output></output>''')
        await session.context.route('**/*', route)
        page = session.pages['tab_0']
        await page.goto('https://demo.example/vision')
        await page.evaluate('''code => {
          const c=document.querySelector('canvas').getContext('2d');
          c.fillStyle='white';c.fillRect(0,0,500,150);c.fillStyle='black';c.font='bold 90px sans-serif';c.fillText(code,40,110);
          document.querySelector('button').onclick=()=>{document.querySelector('output').textContent=document.querySelector('input').value===code?'Visual code accepted successfully':'Code does not match';};
        }''', self.code)
        return session


class TracedRunner(ResearchRunner):
    def __init__(self, manager):
        super().__init__(manager)
        self.decisions=[]

    async def chat(self, messages):
        started=time.monotonic()
        response=await super().chat(messages)
        self.decisions.append({'seconds':time.monotonic()-started,
            'images_delivered':sum(len(m.get('images',[])) for m in messages),
            'tool_calls':response.get('tool_calls',[]), 'content':response.get('content','')})
        print('Model decision',len(self.decisions),'images',self.decisions[-1]['images_delivered'],flush=True)
        return response


async def main():
    code=''.join(secrets.choice('23456789') for _ in range(4))
    credential=secrets.token_urlsafe(40)
    os.environ['AGENTRA_APPROVER_TOKEN']=credential
    base=os.getenv('AGENTRA_OLLAMA_URL','http://127.0.0.1:11434').rstrip('/')
    async with httpx.AsyncClient(timeout=10,trust_env=False) as client:
        models=(await client.get(base+'/api/tags')).json()
        version=(await client.get(base+'/api/version')).json()
    manager=FixtureManager(code);await manager.start()
    runner=TracedRunner(manager)
    job=runner.start('vision-demo',ResearchRequest(prompt='The browser is already on a local visual entry demonstration. Do not navigate. Use get_screenshot to read the four digits in the canvas. The screenshot result includes page state and scoped references: use these to type the digits into Code, then click Check. The click postcondition is kind=text, selector=output, value=Visual code accepted successfully. Finish with an exact quote from the resulting confirmation. Do not guess the digits or use other sources.',
        approval_token=credential,allow_interactions=True,allow_screenshots=True,max_steps=12))
    approvals=[];started=time.monotonic()
    try:
        async with asyncio.timeout(920):
            while job.worker and not job.worker.done():
                if job.pending_action and job.decision and not job.decision.done():
                    session=manager.sessions[job.session_id]
                    action,_=session.pending[job.pending_action['action_id']]
                    locator=session.refs.get(action.scoped_ref)
                    target_ok=False
                    if locator:
                        target_ok=await locator.evaluate("e => e.tagName==='INPUT' || (e.tagName==='BUTTON' && e.textContent==='Check')")
                    allowed=target_ok and ((action.kind=='TYPE' and action.text.isdigit() and len(action.text)==4) or
                        (action.kind=='CLICK' and action.postcondition and action.postcondition.selector=='output' and action.postcondition.value=='Visual code accepted successfully'))
                    approvals.append({'kind':action.kind,'approved':bool(allowed)})
                    runner.decide(job,TaskDecision(action_id=job.pending_action['action_id'],approval_token=credential,approve=bool(allowed)))
                await asyncio.sleep(.2)
        page=manager.sessions[job.session_id].pages['tab_0']
        effect=await page.locator('output').inner_text()
        result={'expected_code':code,'entered_code':await page.locator('input').input_value(),
            'status':job.status,'completed':job.completed,'effect':effect,'elapsed_seconds':time.monotonic()-started,
            'decisions':runner.decisions,'approvals':approvals,'events':job.events,'ollama_version':version,
            'model':next((m for m in models.get('models',[]) if m['name']==os.getenv('AGENTRA_OLLAMA_MODEL','qwen3.5:latest')),None)}
        Path('vision-interaction-result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
        print(json.dumps({k:result[k] for k in ['status','completed','effect','elapsed_seconds']}),flush=True)
        assert effect=='Visual code accepted successfully' and job.completed
        assert any(d['images_delivered'] for d in runner.decisions)
    finally:
        await runner.close();await manager.close()


if __name__=='__main__':asyncio.run(main())
