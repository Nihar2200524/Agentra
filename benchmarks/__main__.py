import argparse
import asyncio
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import platform

import httpx
from .live import run_live, TaskWorker
from .mind2web import run_offline
from .policy import BenchmarkPolicy


def validate_config(config):
    if config.get('suite') not in {'webarena', 'workarena', 'mind2web'}:
        raise ValueError('suite must be webarena, workarena or mind2web')
    if not isinstance(config.get('task_ids'), list) or not config['task_ids'] or len(set(config['task_ids'])) != len(config['task_ids']):
        raise ValueError('Provide unique task_ids')
    if not all(isinstance(t, str) and t for t in config['task_ids']):
        raise ValueError('Task IDs must be strings')
    if not re.fullmatch('[0-9a-f]{64}', config.get('model_digest', '')):
        raise ValueError('A full 64-character Ollama model_digest is required')
    if not isinstance(config.get('model'), str) or not config['model']:
        raise ValueError('An explicit model is required')
    if not 2 <= config.get('max_steps', 40) <= 40 or not 100 <= config.get('max_chars', 12000) <= 24000:
        raise ValueError('Invalid context/step bounds')
    if config['suite'] != 'mind2web':
        BenchmarkPolicy(config['destinations'])
        if config.get('approval_mode') != 'benchmark-preauthorized':
            raise ValueError('Explicit benchmark-preauthorized approval mode is required')
        if not Path(config['worker_python']).is_file():
            raise ValueError('worker_python must point to the separate benchmark environment interpreter')
        if not config.get('seeds') or any(type(s) is not int or s < 0 for s in config['seeds']):
            raise ValueError('Explicit non-negative integer seeds required')
        if any(not t.startswith('browsergym/' + config['suite'] + '.') for t in config['task_ids']):
            raise ValueError('Use registered BrowserGym IDs matching the suite')
        if config['suite'] == 'webarena':
            if config.get('reset_mode') not in {'official-full-reset', 'manual-fresh-instance'}:
                raise ValueError('WebArena requires reset_mode')
            if config['reset_mode'] == 'manual-fresh-instance' and len(config['task_ids']) * len(config['seeds']) != 1:
                raise ValueError('Manual reset mode permits one episode per run; reset the instance before each run')
    elif not Path(config['dataset']).is_dir():
        raise ValueError('Mind2Web dataset directory is missing')


async def verify_model(config):
    async with httpx.AsyncClient(base_url=config['ollama_url'], timeout=15, trust_env=False) as client:
        response = await client.get('/api/tags')
        response.raise_for_status()
        matches = [m for m in response.json()['models'] if m['name'] == config['model']]
        if len(matches) != 1 or matches[0]['digest'] != config['model_digest']:
            raise ValueError('Installed model name/digest does not match manifest')


async def main(args):
    raw = Path(args.config).read_bytes()
    config = json.loads(raw)
    validate_config(config)
    if config['suite'] != 'mind2web':
        policy = BenchmarkPolicy(config['destinations'])
        if config['suite'] == 'workarena':
            required = ['SNOW_INSTANCE_URL', 'SNOW_INSTANCE_UNAME', 'SNOW_INSTANCE_PWD']
            urls = ['SNOW_INSTANCE_URL']
        else:
            urls = ['WA_' + name for name in ('SHOPPING', 'SHOPPING_ADMIN', 'REDDIT', 'GITLAB', 'WIKIPEDIA', 'MAP', 'HOMEPAGE')]
            required = list(urls)
            if config['reset_mode'] == 'official-full-reset':
                required.append('WA_FULL_RESET')
        missing = [key for key in required if not os.environ.get(key)]
        if missing:
            raise ValueError('Missing benchmark environment variables: ' + ', '.join(missing))
        for key in urls:
            await policy.validate(os.environ[key])
    await verify_model(config)
    if config['suite'] != 'mind2web':
        worker = TaskWorker(config['worker_python'])
        await worker.start()
        try:
            await worker.call('dependencies', suite=config['suite'])
        finally:
            await worker.close()
    if args.check:
        print('PASS: manifest, model digest and installed worker dependencies. Site setup/authentication has not been tested.')
        return
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=False)
    os.environ['AGENTRA_OLLAMA_URL'] = config['ollama_url']
    os.environ['AGENTRA_OLLAMA_MODEL'] = config['model']
    metadata = {'manifest_sha256': hashlib.sha256(raw).hexdigest(), 'model': config['model'],
        'model_digest': config['model_digest'], 'playwright': importlib.metadata.version('playwright'),
        'platform': platform.platform(), 'python': platform.python_version(),
        'suite': config['suite'], 'results': []}
    root = Path(__file__).resolve().parents[1]
    metadata['source_sha256'] = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for folder in ('agentra', 'benchmarks') for p in sorted((root / folder).rglob('*.py'))}
    try:
        if config['suite'] == 'mind2web':
            metadata['results'].append(await run_offline(config, output))
        else:
            for task_id in config['task_ids']:
                for seed in config['seeds']:
                    result = await run_live({**config, 'task_id': task_id, 'seed': seed})
                    metadata['results'].append(result)
                    (output / 'results.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
                    print(task_id, seed, result['status'], 'reward:', result['reward'], flush=True)
    finally:
        if config['suite'] != 'mind2web':
            results = metadata['results']
            successes = sum(r.get('evaluator_success') is True for r in results)
            metadata['summary'] = {'attempted': len(results),
                'scored': sum(r.get('reward') is not None for r in results), 'successes': successes,
                'success_rate_all_attempts': successes / len(results) if results else None,
                'success_definition': 'evaluator terminated and reward >= 1.0'}
        (output / 'results.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Isolated Agentra benchmark adapters')
    parser.add_argument('config')
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--output', default='benchmark-runs/latest')
    args = parser.parse_args()
    asyncio.run(main(args))
