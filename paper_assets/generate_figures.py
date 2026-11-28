"""Rebuild manuscript vector figures (matplotlib required for measured plots).

Historical measurements are transcribed from VALIDATION.md, not new experiments.
Run from any working directory: python paper_assets/generate_figures.py
"""
from pathlib import Path
from html import escape
import csv
import textwrap
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'svg.fonttype':'none', 'font.family':'DejaVu Sans', 'font.size':11})

OUT = Path(__file__).resolve().parent

def start(title, width, height):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img"><title>{escape(title)}</title>',
            '<defs><marker id="arrow" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="#475569"/></marker></defs>',
            '<rect width="100%" height="100%" fill="white"/>',
            f'<text x="24" y="30" font-family="Arial,sans-serif" font-size="20" font-weight="bold" fill="#0f172a">{escape(title)}</text>']

def label(parts, x, y, text, size=14, anchor="middle", color="#0f172a"):
    parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="Arial,sans-serif" font-size="{size}" fill="{color}">{escape(str(text))}</text>')

def diagram(name, title, nodes, note):
    # A vertical protocol makes ordering and crossings unambiguous at print scale.
    width, boxw, boxh, gap = 800, 650, 68, 30
    height = 72 + len(nodes)*(boxh+gap) + 65
    p = start(title, width, height)
    for i, text in enumerate(nodes):
        y = 60+i*(boxh+gap)
        color = "#fff7ed" if "UNTRUSTED" in text else "#eff6ff"
        p.append(f'<rect x="75" y="{y}" width="{boxw}" height="{boxh}" rx="5" fill="{color}" stroke="#334155"/>')
        lines = textwrap.wrap(text, 79)
        for k, line in enumerate(lines):
            label(p, 400, y+25+k*20, line)
        if i < len(nodes)-1:
            p.append(f'<path d="M400,{y+boxh} V{y+boxh+gap-5}" stroke="#475569" stroke-width="1.5" marker-end="url(#arrow)"/>')
    for k, line in enumerate(textwrap.wrap(note, 96)):
        label(p, 24, height-45+k*17, line, 12, "start")
    p.append('</svg>')
    (OUT / (name+'.svg')).write_text('\n'.join(p), encoding='utf-8')

FIGURES = [
 ('architecture', '1. Agentra system architecture', [
  'Operator / presentation UI / API client: tenant credential; separate approver credential',
  'FastAPI + body limiter: task and session endpoints; ownership checks',
  'Research controller <-> trusted host Ollama (control path, outside browser proxy)',
  'Session manager + dispatcher + state engine: serialized operations, receipts, snapshots',
  'Per-session Chromium worker: Playwright control; CDP observations; isolated profile',
  'Browser network path: route checks -> authenticated egress proxy -> public web (UNTRUSTED)'],
  'Telemetry observes middleware actions. The research controller calls the same navigation dispatcher with task-level approval.'),
 ('trust_boundaries', '2. Trust boundaries', [
  'Operator boundary: tenant credentials and approver credential identify authority, not human presence',
  'Trusted application: Python runtime, API, research controller, configuration and host Ollama',
  'Browser boundary: Playwright/Chromium are trusted enforcement dependencies; pages are UNTRUSTED',
  'Network boundary: proxy validates public destinations; Ollama uses a separate trusted control path',
  'Host boundary: container controls are deployment defenses; no per-session kernel isolation proof'],
  'Arrows show layers of trust, not a claim that arbitrary browser exploitation is contained.'),
 ('data_flow', '3. Research data flow', [
  'User task + task-level approver credential -> API authorization',
  'Task text + system policy + latest observation -> local model (credential excluded from prompt)',
  'First tool call -> allowlisted research tool -> serialized browser navigation or read',
  'UNTRUSTED page text -> bounded excerpt + compact links -> next model context',
  'Delivered excerpts also accumulate in URL-indexed evidence memory',
  'Model answer + quotes -> membership check -> answer and evidence displayed to user'],
  'Data flow does not imply semantic trust. A matching quote can still be false, stale or irrelevant.'),
 ('action_sequence', '4. Action execution sequence', [
  'Client -> API: bounded request; framework parsing, validation and dependencies',
  'API: fingerprint action -> session.operation lock/lifecycle -> cached-key check',
  'Dispatcher: validate target/URL -> store proposal -> AUTHORIZATION_REQUIRED',
  'Approver -> authorize: verify credential -> lock -> consume unexpired proposal',
  'API: cache pessimistic FAILED/unknown receipt -> dispatcher approved execution',
  'Dispatcher: revalidate reference; check applicable precondition; execute; observe outcome',
  'API -> client: final receipt; replace cache entry if execution returns normally'],
  'Cancellation may leave the pessimistic receipt. A new key is not duplicate-effect protection.'),
 ('authorization', '5. Two authorization paths', [
  'General action path: agent proposes exact typed action; server stores proposal for up to 300 s',
  'Separate approver reviews stored action; authorize consumes proposal once',
  'Authorized dispatcher can execute the stored action after reference/URL validation',
  'Separate research path: POST /tasks verifies approver credential once at task creation',
  'Research grants bounded public navigation/read tools; each navigation uses approved=True'],
  'The lower two boxes describe an alternative path, not steps after individual approval. No proof of human review exists.'),
 ('receipt_states', '6. Uncertainty-aware receipt transitions', [
  'Proposal -> AUTHORIZATION_REQUIRED (no action dispatched by that proposal)',
  'Authorization -> internal execution reservation encoded as FAILED + unknown-outcome detail',
  'Execution -> VERIFIED when required browser-level observations succeed',
  'Alternative outcomes -> TIMEOUT / FAILED: effects may have occurred; inspect before retry',
  'Other outcomes -> STALE_REFERENCE_ERROR / HUMAN_REQUIRED / BLOCKED',
  'Repeated cached key -> prior stored receipt; recovery -> blank worker, no action replay'],
  'Boxes 3-5 are alternative branches. This diagram adds no new wire status and does not claim remote commit verification.'),
 ('session_lifecycle', '7. Browser session lifecycle', [
  'Create: reserve capacity -> temporary profile -> launch Chromium -> ACTIVE',
  'ACTIVE -> CRASHED on matching worker disconnect or resource-stop path',
  'CRASHED -> recover: clear pending refs, increment generation, launch blank worker -> ACTIVE',
  'ACTIVE or CRASHED -> delete / idle cleanup / service close -> CLOSED',
  'CLOSED is terminal for that session; recovery never replays browser actions'],
  'Only ACTIVE, CRASHED and CLOSED are lifecycle values. Recovery is a procedure, not an additional stored state.'),
 ('network', '8. Browser network security path', [
  'UNTRUSTED page requests -> Playwright route validation; WebSocket routes closed',
  'Chromium proxy settings -> authenticated HTTP forward proxy / HTTPS CONNECT',
  'Proxy: check scheme, credentials and port policy; resolve host; require all IPs global',
  'Proxy: connect to selected numeric validated IP; preserve HTTP Host / end-to-end TLS',
  'Public remote server; redirects and later requests encounter browser/proxy policy again'],
  'HTTPS tunnel payload is opaque. Proxy alone cannot block wss. Kernel-enforced complete transport mediation is unproven.'),
 ('snapshot', '9. Semantic snapshot generation', [
  'Acquire session operation -> enumerate tabs and frames -> record epoch/fingerprint',
  'CDP Page.getFrameTree + Accessibility.getFullAXTree -> candidate semantic controls',
  'Require supported, named, uniquely resolvable controls; attach snapshot/tab/frame reference',
  'Pack content and nodes within configured cl100k token budget; mark truncation',
  'Compare capture epochs; return READY or PARTIAL; resolve later against current generation'],
  'Fingerprints are advisory page observations, not tamper-proof attestations. The budget is not a Qwen tokenizer bound.'),
 ('research', '10. Bounded autonomous research loop', [
  'Authorize task -> create browser session -> RUNNING; initialize system/task messages',
  'Call Ollama: 4096 context, 700 prediction limit, temperature 0, thinking disabled',
  'Consume first tool call: search_web / open_url / read_page / finish',
  'Navigation/read -> latest excerpt and up to 8 links; record elapsed times and evidence',
  'Repeat decision with latest observation; bounded by step limit and 900 s task deadline',
  'Finish -> ANSWER_READY or INCOMPLETE; challenge, cancellation, failure or deadline can stop'],
  'A decision is a model HTTP call, not a token or browser action. The controller has no model-driven click/form tool.'),
 ('evidence', '11. Quotation validation pipeline', [
  'Observed CONTENT_AVAILABLE excerpt -> append with newline to memory for exact observed URL',
  'Model finish request -> validate answer, completed flag and evidence structure',
  'For first 8 evidence entries: validate URL, quote length 12-1000, exact substring membership',
  'Model completed=true + at least one accepted quote -> task_completed=true',
  'Separate, unimplemented evaluation: claim entailment, date/unit/location checks, independent corroboration'],
  'Quotation membership is implemented. Factual correctness and support for every answer claim are not verified.'),
]

for args in FIGURES:
    diagram(*args)

def graph(name,title,nodes,edges,height,note,zones=()):
    p=start(title,880,height)
    for x,y,w,h,title in zones:
        p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#f8fafc" stroke="#64748b" stroke-dasharray="6 4"/>')
        label(p,x+12,y+20,title,12,'start')
    def port(key,side):
        x,y,w,h,_=nodes[key]
        return {'top':(x+w/2,y),'bottom':(x+w/2,y+h),'left':(x,y+h/2),'right':(x+w,y+h/2)}[side]
    for a,sa,b,sb,text in edges:
        x1,y1=port(a,sa); x2,y2=port(b,sb)
        if sa in ('top','bottom') and sb in ('top','bottom'):
            ym=(y1+y2)/2; points=f'M{x1},{y1} V{ym} H{x2} V{y2}'
        elif sa in ('left','right') and sb in ('left','right'):
            xm=(x1+x2)/2; points=f'M{x1},{y1} H{xm} V{y2} H{x2}'
        else: points=f'M{x1},{y1} L{x2},{y2}'
        p.append(f'<path d="{points}" fill="none" stroke="#475569" stroke-width="1.5" marker-end="url(#arrow)"/>')
        if text: label(p,(x1+x2)/2+6,(y1+y2)/2-7,text,11,'start')
    for x,y,w,h,text in nodes.values():
        p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" fill="white" stroke="#334155"/>')
        lines=textwrap.wrap(text,max(16,int(w/7.6)))
        for i,line in enumerate(lines): label(p,x+w/2,y+h/2-(len(lines)-1)*9+5+i*18,line,13)
    for i,line in enumerate(textwrap.wrap(note,110)): label(p,20,height-36+i*16,line,11,'start')
    p.append('</svg>'); (OUT/(name+'.svg')).write_text('\n'.join(p),encoding='utf-8')

graph('architecture','2. Agentra system architecture',{
 'user':(300,60,240,65,'Operator / client / presentation UI'),
 'api':(300,180,240,65,'Body limiter + API ownership / authorization'),
 'research':(600,180,240,65,'Bounded research controller'),
 'ollama':(600,60,240,65,'Trusted host Ollama'),
 'session':(300,310,240,65,'Session manager + dispatcher'),
 'state':(20,310,240,65,'State engine / page reader'),
 'browser':(300,440,240,65,'Per-session Chromium + profile'),
 'proxy':(600,440,240,65,'Authenticated egress proxy'),
 'web':(600,570,240,65,'UNTRUSTED public web'),
 'metrics':(20,440,240,65,'Metrics and audit events')},[
 ('user','bottom','api','top',''),('api','right','research','left',''),
 ('research','top','ollama','bottom',''),('api','bottom','session','top',''),
 ('research','bottom','session','right',''),('session','left','state','right',''),
 ('session','bottom','browser','top',''),('session','left','metrics','top',''),
 ('browser','right','proxy','left',''),('proxy','bottom','web','top','')],710,
 'Control and observation responses return along their request paths. Ollama traffic is outside browser egress policy.')

graph('trust_boundaries','1. Trust boundaries',{
 'operator':(70,80,280,65,'Operator credentials / trusted configuration'),
 'model':(520,80,280,65,'Trusted model-service endpoint; decisions not authority'),
 'app':(280,245,320,65,'Trusted middleware: API, controller, ownership, dispatcher'),
 'browser':(70,420,290,65,'Browser enforcement dependencies; untrusted page execution'),
 'proxy':(520,420,280,65,'Application egress proxy'),
 'web':(280,590,320,65,'UNTRUSTED website content / remote servers')},[
 ('operator','bottom','app','top',''),('model','bottom','app','top',''),
 ('app','bottom','browser','top',''),('browser','right','proxy','left',''),
 ('proxy','bottom','web','top','')],730,
 'Dashed boxes mark application/host layers, not independently verified per-session OS security boundaries.',
 [(30,190,820,340,'Host/application trust assumptions'),(45,385,335,130,'Browser boundary')])

graph('receipt_states','9. Receipt outcome state machine',{
 'proposal':(300,70,280,60,'AUTHORIZATION_REQUIRED'),
 'exec':(300,210,280,70,'Internal execution reservation: FAILED + unknown outcome'),
 'good':(20,395,240,70,'VERIFIED: browser checks succeeded'),
 'uncertain':(320,395,240,70,'TIMEOUT / FAILED: effects may have occurred'),
 'other':(620,395,240,70,'STALE_REFERENCE_ERROR / HUMAN_REQUIRED / BLOCKED'),
 'cache':(300,560,280,60,'Store receipt; same keyed request returns cached result')},[
 ('proposal','bottom','exec','top','approve'),('exec','bottom','good','top',''),
 ('exec','bottom','uncertain','top',''),('exec','bottom','other','top',''),
 ('good','bottom','cache','top',''),('uncertain','bottom','cache','top',''),('other','bottom','cache','top','')],700,
 'Simplified authorized branch. Proposal validation can fail earlier. FAILED also encodes pre-execution failures.')

graph('session_lifecycle','5. Browser session lifecycle',{
 'create':(60,90,220,60,'Create session'),
 'active':(330,90,220,60,'ACTIVE'),
 'crashed':(330,290,220,60,'CRASHED'),
 'closed':(620,290,220,60,'CLOSED')},[
 ('create','right','active','left',''),('active','bottom','crashed','top','failure'),
 ('crashed','left','active','left','recover'),('active','right','closed','top','close'),
 ('crashed','right','closed','left','delete')],470,
 'Recovery launches a blank worker and invalidates pending references/approvals. CLOSED is terminal; no actions replay.')

def sequence(name,title,actors,events,note):
    height=155+len(events)*57
    p=start(title,880,height)
    xs=[70+i*(740/(len(actors)-1)) for i in range(len(actors))]
    for x,actor in zip(xs,actors):
        label(p,x,72,actor,13)
        p.append(f'<path d="M{x},85 V{height-60}" stroke="#94a3b8" stroke-dasharray="5 5"/>')
    for i,(a,b,txt) in enumerate(events):
        y=120+i*57; x1,x2=xs[a],xs[b]
        p.append(f'<path d="M{x1},{y} H{x2}" stroke="#334155" marker-end="url(#arrow)"/>')
        label(p,(x1+x2)/2,y-10,txt,11)
    label(p,20,height-20,note,11,'start');p.append('</svg>')
    (OUT/(name+'.svg')).write_text('\n'.join(p),encoding='utf-8')

sequence('action_sequence','8. Action execution sequence',
 ['Client','API/cache','Approver','Dispatcher','Browser'],[
 (0,1,'Propose typed action + key'),(1,3,'Locked cache miss; validate proposal'),
 (3,1,'Store pending proposal'),(1,0,'AUTHORIZATION_REQUIRED'),
 (2,1,'Review and authorize exact proposal'),(1,3,'Consume proposal; reserve unknown receipt; dispatch'),
 (3,4,'Revalidate; check precondition; execute'),(4,3,'Observe postcondition or failure'),
 (3,1,'Final receipt if dispatch returns'),(1,2,'Return result; update cached receipt')],
 'Request-body limiting precedes parsing. Cancellation can leave the pessimistic unknown-outcome receipt.')

graph('authorization','4. Authorization protocol branches',{
 'client':(300,60,280,60,'Tenant-authenticated request'),
 'general':(60,200,300,70,'General action: store exact proposal + expiry'),
 'research':(520,200,300,70,'Research task: validate separate approver credential'),
 'review':(60,350,300,70,'Separate approver reviews and consumes stored proposal'),
 'grant':(520,350,300,70,'Task grant: bounded public navigation and reads'),
 'dispatch':(300,520,280,70,'Shared dispatcher: approved execution; URL/reference policy')},[
 ('client','bottom','general','top',''),('client','bottom','research','top',''),
 ('general','bottom','review','top',''),('research','bottom','grant','top',''),
 ('review','bottom','dispatch','top',''),('grant','bottom','dispatch','top','')],670,
 'Credential possession is not proof of human review. A research grant does not authorize general clicks or forms.')

# Number remaining linear-flow figures by first appearance in the manuscript.
for name,old,new in [('network','8.','6.'),('snapshot','9.','7.')]:
    path=OUT/(name+'.svg'); path.write_text(path.read_text(encoding='utf-8').replace(old,new),encoding='utf-8')

ROWS = [(1,.372,.491,847,2435,422297600,3.219),
        (2,.732,.892,847,2435,754708480,5.578),
        (3,.639,.850,847,2435,1088614400,8.094)]
with (OUT/'historical_measurements.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f)
    w.writerow(['workers','capture_s','action_s','html_tokens','state_tokens','rss_bytes','cumulative_cpu_s'])
    w.writerows(ROWS)

def plot(name,title,series,ymax,unit):
    fig,ax=plt.subplots(figsize=(8,4.3))
    for j,(legend,values) in enumerate(series):
        ax.scatter([1,2,3],values,label=legend,color=['#1d4ed8','#b45309'][j],marker=['o','s'][j])
        for i,v in enumerate(values): ax.annotate(f'{v:.3f}',(i+1,v),xytext=(0,9),textcoords='offset points',ha='center',fontsize=9)
    ax.set(xticks=[1,2,3],xlim=(.6,3.4),ylim=(0,ymax),xlabel='Cumulative live workers',ylabel=unit,title=title)
    ax.grid(axis='y',alpha=.25); ax.legend(loc='upper left')
    fig.text(.5,.02,'Historical single samples; no distribution or confidence interval inferred.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.05,1,1))
    fig.savefig(OUT/(name+'.svg')); fig.savefig(OUT/(name+'.png'),dpi=140); plt.close(fig)

plot('latency','12. Observed browser latency', [('Capture',[r[1] for r in ROWS]),('Action',[r[2] for r in ROWS])],1,'Seconds')
plot('memory','13. Observed process-tree memory', [('RSS',[r[5]/1048576 for r in ROWS])],1200,'MiB')
plot('cpu','14. Observed cumulative CPU time', [('CPU time',[r[6] for r in ROWS])],10,'CPU seconds (not utilization %)')
fig,ax=plt.subplots(figsize=(8,3.6))
bars=ax.barh(['HTML','Semantic state'],[847,2435],color=['#64748b','#1d4ed8'])
ax.bar_label(bars,padding=6); ax.set(xlim=(0,2800),xlabel='cl100k tokens',title='15. Representation size on the 101-button fixture')
ax.invert_yaxis(); ax.grid(axis='x',alpha=.2)
fig.text(.5,.02,'Representation comparison only; structured state / HTML = 2.875.',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.07,1,1)); fig.savefig(OUT/'tokens.svg'); fig.savefig(OUT/'tokens.png',dpi=140); plt.close(fig)
print(f'Generated {len(FIGURES)+4} SVG figures and historical_measurements.csv')
(OUT/'figure_environment.txt').write_text('Matplotlib '+matplotlib.__version__+'\nHistorical data source: VALIDATION.md\n',encoding='utf-8')
