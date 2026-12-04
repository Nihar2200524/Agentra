"""Create a source-only transfer archive from an explicit allowlist, excluding secrets."""
import hashlib
import json
from pathlib import Path
import zipfile


def package(root, destination):
    root = Path(root).resolve()
    files = [root / name for name in ('Dockerfile', 'compose.yaml', 'pyproject.toml',
        'seccomp_profile.json', '.dockerignore', '.env.example', 'README.md', 'AI_HANDOFF.md',
        'INTERACTION_SETUP.md', 'PROFILING.md', 'BENCHMARK_READINESS.md', 'VALIDATION.md',
        'OLLAMA_SETUP.md', 'ARCHITECTURE.md', 'REQUIREMENTS.md', 'BENCHMARK_SETUP.md')]
    files.extend(root / 'benchmarks' / 'examples' / name for name in ('webarena.json', 'workarena.json', 'mind2web.json'))
    files.append(root / 'benchmarks' / 'requirements-worker.txt')
    for directory in ('agentra', 'scripts', 'tests', 'benchmarks'):
        files.extend(p for p in (root / directory).rglob('*')
                     if p.suffix in {'.py', '.ps1', '.html'} and '__pycache__' not in p.parts)
    manifest = {}
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(set(files)):
            if not path.is_file() or path.is_symlink():
                raise ValueError('Missing file or symbolic link in release allowlist: ' + str(path))
            name = path.relative_to(root).as_posix()
            data = path.read_bytes()
            archive.writestr(name, data)
            manifest[name] = hashlib.sha256(data).hexdigest()
        archive.writestr('MANIFEST.json', json.dumps({'format': 'source-only', 'sha256': manifest}, indent=2))
    return destination


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', default='release/agentra-interactions-source.zip')
    args = parser.parse_args()
    print(package(Path(__file__).resolve().parents[1], args.output).resolve())
