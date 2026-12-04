"""Profile repeated research tasks through the deployed API; never auto-approve edits."""
import argparse
import asyncio
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import platform
import shutil
import subprocess
import time

import httpx
import psutil


def percentile(values, fraction):
    if not values:
        return None
    ordered = sorted(values)
    index = (len(ordered) - 1) * fraction
    low = math.floor(index)
    return ordered[low] + (ordered[math.ceil(index)] - ordered[low]) * (index - low)


def summarize(runs):
    def distribution(values):
        return {'n': len(values), 'p50': percentile(values, .5), 'p95': percentile(values, .95)}
    return {
        'attempts': len(runs),
        'completed': sum(r.get('task_completed') is True for r in runs),
        'elapsed_all_seconds': distribution([r['wall_seconds'] for r in runs]),
        'elapsed_completed_seconds': distribution([r['wall_seconds'] for r in runs if r.get('task_completed') is True]),
        'model_seconds': distribution([r['metrics']['model_seconds'] for r in runs if 'model_seconds' in r.get('metrics', {})]),
        'tool_seconds_excluding_approval': distribution([r['metrics']['tool_seconds'] for r in runs if 'tool_seconds' in r.get('metrics', {})]),
        'generation_tokens_per_second_per_call': distribution([
            call['eval_count'] / (call['eval_duration'] / 1e9)
            for run in runs for call in run.get('metrics', {}).get('model_calls', [])
            if call.get('eval_duration', 0) > 0 and 'eval_count' in call]),
    }


def hardware_sample():
    sample = {'time': datetime.now(timezone.utc).isoformat(), 'cpu_percent_system': psutil.cpu_percent(interval=.2),
              'ram_used_bytes_system': psutil.virtual_memory().used, 'gpus': []}
    executable = shutil.which('nvidia-smi')
    if executable:
        try:
            result = subprocess.run([executable, '--query-gpu=index,name,memory.used,memory.total,utilization.gpu',
                '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=5,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            if result.returncode == 0:
                for line in result.stdout.splitlines():
                    index, name, used, total, utilization = [v.strip() for v in line.split(',')]
                    sample['gpus'].append({'index': index, 'name': name, 'used_mib': float(used),
                        'total_mib': float(total), 'utilization_percent': float(utilization)})
            else:
                sample['gpu_status'] = 'query_failed'
        except (OSError, ValueError, subprocess.TimeoutExpired):
            sample['gpu_status'] = 'query_failed'
    else:
        sample['gpu_status'] = 'nvidia_smi_unavailable'
    return sample


async def main(args):
    # Credentials are read locally, never written to output or model messages.
    config = {}
    env_file = Path(__file__).resolve().parents[1] / '.env'
    if env_file.exists():
        config = dict(line.split('=', 1) for line in env_file.read_text().splitlines()
                      if '=' in line and not line.lstrip().startswith('#'))
    token = os.getenv('AGENTRA_PROFILE_TOKEN') or json.loads(config.get('AGENTRA_TOKENS', '{}')).get('local')
    approver = os.getenv('AGENTRA_APPROVER_TOKEN') or config.get('AGENTRA_APPROVER_TOKEN')
    if not token or not approver:
        raise SystemExit('Set local .env credentials or AGENTRA_PROFILE_TOKEN and AGENTRA_APPROVER_TOKEN.')
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=False)
    report = {'started': datetime.now(timezone.utc).isoformat(), 'prompt': args.prompt,
        'requested_runs': args.runs, 'max_steps': args.max_steps,
        'platform': platform.platform(), 'processor': platform.processor(), 'cpu_count': psutil.cpu_count(),
        'ram_total_bytes': psutil.virtual_memory().total, 'runs': [],
        'notes': ['System/GPU samples include other applications.', 'No forced model unload; cold/warm status is observed through Ollama load_duration.',
                  'Task completion is the Agentra model/quotation assessment, not an independent benchmark score.',
                  'Tool time includes browser execution, extraction and validation, but excludes approval waits.']}
    async with httpx.AsyncClient(base_url=args.url, headers={'Authorization': 'Bearer ' + token}, timeout=30, trust_env=False) as client, \
            httpx.AsyncClient(base_url=args.ollama_url, timeout=10, trust_env=False) as ollama:
        for endpoint, key in [('/api/version', 'ollama_version'), ('/api/tags', 'installed_models')]:
            try:
                response = await ollama.get(endpoint)
                response.raise_for_status()
                report[key] = response.json()
            except httpx.HTTPError:
                report[key] = {'status': 'unavailable'}
        async def sample_loop(index):
            with (output / f'hardware-{index}.jsonl').open('w', encoding='utf-8') as stream:
                while True:
                    sample = await asyncio.to_thread(hardware_sample)
                    try:
                        response = await ollama.get('/api/ps')
                        response.raise_for_status()
                        sample['ollama_processes'] = response.json()
                    except httpx.HTTPError:
                        sample['ollama_processes'] = {'status': 'unavailable'}
                    stream.write(json.dumps(sample) + '\n')
                    stream.flush()
                    await asyncio.sleep(2)
        for index in range(1, args.runs + 1):
            started = time.monotonic()
            job = None
            sampler = asyncio.create_task(sample_loop(index))
            try:
                response = await client.post('/tasks', json={'prompt': args.prompt, 'approval_token': approver,
                    'max_steps': args.max_steps, 'allow_interactions': False, 'allow_screenshots': False})
                response.raise_for_status()
                job = response.json()
                async with asyncio.timeout(960):
                    while job['status'] in {'QUEUED', 'RUNNING', 'AWAITING_APPROVAL'}:
                        await asyncio.sleep(1)
                        response = await client.get('/tasks/' + job['id'])
                        response.raise_for_status()
                        job = response.json()
                record = {key: job[key] for key in ('id', 'status', 'task_completed', 'metrics') if key in job}
                record['wall_seconds'] = time.monotonic() - started
                report['runs'].append(record)
                print(f"Run {index}/{args.runs}: {job['status']} ({record['wall_seconds']:.1f}s)", flush=True)
            except (httpx.HTTPError, TimeoutError):
                report['runs'].append({'status': 'CLIENT_ERROR', 'task_completed': False, 'wall_seconds': time.monotonic() - started})
                raise
            except asyncio.CancelledError:
                report['runs'].append({'status': 'INTERRUPTED', 'task_completed': False, 'wall_seconds': time.monotonic() - started})
                raise
            finally:
                sampler.cancel()
                await asyncio.gather(sampler, return_exceptions=True)
                report['summary'] = summarize(report['runs'])
                (output / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
                if job:
                    if job['status'] in {'QUEUED', 'RUNNING', 'AWAITING_APPROVAL'}:
                        await client.delete('/tasks/' + job['id'])
                        response = await client.get('/tasks/' + job['id'])
                        if response.is_success:
                            job = response.json()
                    if job.get('session_id'):
                        await client.delete('/sessions/' + job['session_id'])
    print('Saved ' + str(output.resolve() / 'report.json'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prompt', default='Open https://example.com and explain what the domain is for, citing an exact quote.')
    parser.add_argument('--runs', type=int, default=10)
    parser.add_argument('--max-steps', type=int, default=12)
    parser.add_argument('--url', default='http://127.0.0.1:8000')
    parser.add_argument('--ollama-url', default='http://127.0.0.1:11434')
    parser.add_argument('--output', default='profile-' + datetime.now().strftime('%Y%m%d-%H%M%S'))
    args = parser.parse_args()
    if not 1 <= args.runs <= 100 or not 2 <= args.max_steps <= 40:
        parser.error('runs must be 1–100 and max-steps 2–40')
    asyncio.run(main(args))
