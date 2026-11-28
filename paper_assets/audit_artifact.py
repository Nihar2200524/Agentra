"""Reproduce paper inventory without reading credentials or invoking the browser."""
from pathlib import Path
import ast
import hashlib
import importlib.metadata
import json
import platform
import re
import subprocess

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'paper_assets'
modules = {}
routes = []
cdp = set()
instruments = []
for path in sorted((ROOT / 'agentra').glob('*.py')):
    source = path.read_text(encoding='utf-8')
    modules[path.name] = len(source.splitlines())
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for d in node.decorator_list:
                if (isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute)
                    and isinstance(d.func.value, ast.Name) and d.func.value.id == 'app'
                    and d.func.attr in {'get','post','delete','put','patch'}):
                    routes.append({'method':d.func.attr.upper(),'path':ast.literal_eval(d.args[0]),
                                   'schema':not any(k.arg=='include_in_schema' and isinstance(k.value,ast.Constant) and k.value.value is False for k in d.keywords)})
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr=='send' and node.args and isinstance(node.args[0],ast.Constant):
            value=node.args[0].value
            if isinstance(value,str) and re.match(r'^(Page|Accessibility|SystemInfo)\.',value): cdp.add(value)
        if path.name=='telemetry.py' and isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in {'Counter','Gauge','Histogram'}:
            instruments.append({'type':node.func.id,'name':ast.literal_eval(node.args[0])})

tests={}
for path in sorted((ROOT/'tests').glob('test_*.py')):
    funcs=[n for n in ast.walk(ast.parse(path.read_text(encoding='utf-8'))) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name.startswith('test_')]
    cases=0
    for fn in funcs:
        n=1
        for d in fn.decorator_list:
            if isinstance(d,ast.Call) and isinstance(d.func,ast.Attribute) and d.func.attr=='parametrize':
                n*=len(ast.literal_eval(d.args[1]))
        cases+=n
    tests[path.name]={'functions':len(funcs),'static_expanded_cases':cases}

tracked=[*sorted((ROOT/'agentra').glob('*.py')),*sorted((ROOT/'tests').glob('*.py')),
         *sorted((ROOT/'agentra'/'static').glob('*.html'))]
tracked += [ROOT/n for n in ['FINAL_PAPER.md','RESEARCH_DRAFT.md','VALIDATION.md','AI_HANDOFF.md','pyproject.toml','Dockerfile','compose.yaml','seccomp_profile.json'] if (ROOT/n).exists()]
hashes={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in tracked}
versions={}
for name in ['fastapi','pydantic','uvicorn','playwright','tiktoken','prometheus-client','psutil','httpx','pytest','pytest-asyncio','mypy']:
    try: versions[name]=importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError: versions[name]='not installed in this interpreter'
try:
    commit=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,capture_output=True,text=True,timeout=5)
    git_head=commit.stdout.strip() if commit.returncode==0 else 'not available'
except (OSError,subprocess.TimeoutExpired): git_head='not available'

record={'audit_date':'2026-11-24','date_note':'Manuscript revision date, not a clock-derived historical experiment date',
        'python':platform.python_version(),'platform':platform.platform(),'versions':versions,
        'git_head':git_head,'physical_python_lines':modules,'total_lines':sum(modules.values()),
        'declared_routes':routes,'schema_operation_count':sum(r['schema'] for r in routes),
        'cdp_methods':sorted(cdp),'custom_metrics':instruments,'test_inventory':tests,
        'test_functions':sum(t['functions'] for t in tests.values()),
        'static_expanded_test_cases':sum(t['static_expanded_cases'] for t in tests.values()),
        'chromium_case_count':16,'chromium_count_method':'Manual call-path inspection; see manuscript table',
        'sha256':hashes}
(OUT/'artifact_audit.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:record[k] for k in ['total_lines','test_functions','static_expanded_test_cases','schema_operation_count','cdp_methods']},indent=2))
print('modules',len(modules),'routes',len(routes),'custom metrics',len(instruments))
