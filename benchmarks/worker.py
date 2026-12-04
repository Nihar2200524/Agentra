"""JSON-line task lifecycle worker; run using the benchmark's own Python environment.

Only trusted operator-supplied task IDs are loaded. Never execute model code.
"""
import contextlib
import importlib.metadata
import json
import sys


class Worker:
    def __init__(self):
        self.task = self.pw = self.browser = self.env = None
        self.messages = []

    def handle(self, request):
        command = request['command']
        if command == 'dependencies':
            package = 'browsergym-' + request['suite']
            version = importlib.metadata.version(package)
            playwright = importlib.metadata.version('playwright')
            if playwright != '1.44.0':
                raise RuntimeError('Benchmark worker requires Playwright 1.44.0')
            return {'package': package, 'version': version, 'playwright': playwright}
        if command == 'initialize':
            suite = request['suite']
            if suite == 'fixture':
                from fixture_task import FixtureTask
                self.task = FixtureTask(request['seed'], request['start_url'])
            else:
                if suite not in {'webarena', 'workarena'}:
                    raise ValueError('Unsupported suite')
                __import__('browsergym.' + suite)
                import gymnasium as gym
                task_id = request['task_id']
                if not task_id.startswith('browsergym/' + suite + '.'):
                    raise ValueError('Task ID does not match suite')
                self.env = gym.make(task_id)
                env = self.env.unwrapped
                self.task = env.task_entrypoint(seed=request['seed'], **env.task_kwargs)
            versions = {}
            for name in ('playwright', 'browsergym-core', 'browsergym-webarena', 'browsergym-workarena'):
                try:
                    versions[name] = importlib.metadata.version(name)
                except importlib.metadata.PackageNotFoundError:
                    pass
            dependencies = {d.metadata['Name']: d.version for d in importlib.metadata.distributions() if d.metadata.get('Name')}
            return {'viewport': self.task.viewport, 'locale': self.task.locale,
                'timezone_id': self.task.timezone_id, 'timeout': self.task.timeout,
                'slow_mo': self.task.slow_mo, 'versions': versions, 'dependencies': dependencies}
        if command == 'setup':
            from playwright.sync_api import sync_playwright
            self.pw = sync_playwright().start()
            self.browser = self.pw.chromium.connect_over_cdp(request['endpoint'])
            if len(self.browser.contexts) != 1:
                raise ValueError('Expected one isolated benchmark context')
            self.context = self.browser.contexts[0]
            goal, _ = self.task.setup(self.context.pages[0])
            if not isinstance(goal, str):
                raise ValueError('Multimodal benchmark goals are not supported by this adapter')
            self.messages = [{'role': 'user', 'message': goal}]
            return {'goal': goal}
        if command == 'reset':
            if not hasattr(self.task, 'webarena_instance'):
                raise ValueError('Full reset is only supported for WebArena')
            return {'reset': self.task.webarena_instance.full_reset(skip_if_not_set=False)}
        if command == 'validate':
            if request.get('answer') is not None:
                self.messages.append({'role': 'assistant', 'message': request['answer']})
            page = self.context.pages[request['page_index']]
            reward, done, message, info = self.task.validate(page, self.messages)
            if message:
                self.messages.append({'role': 'user', 'message': message})
            return {'reward': float(reward), 'terminated': bool(done), 'message': message,
                'evaluator_info': info}
        if command == 'close':
            try:
                if self.task:
                    self.task.teardown()
            finally:
                if self.pw:
                    self.pw.stop()
            return {'closed': True}
        raise ValueError('Unknown worker command')


def main():
    worker = Worker()
    for line in sys.stdin:
        request = json.loads(line)
        try:
            with contextlib.redirect_stdout(sys.stderr):
                result = worker.handle(request)
            response = {'ok': True, 'result': result}
        except Exception as exc:
            # Error type only: library messages can contain credentials or private data.
            response = {'ok': False, 'error_type': type(exc).__name__}
        print(json.dumps(response), flush=True)
        if request['command'] == 'close':
            break


if __name__ == '__main__':
    main()
