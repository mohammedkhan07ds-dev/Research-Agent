"""Build a source-only release without Git mutation or publication.

Only known source roots are included. High-confidence secret findings stop the
archive; diagnostics contain paths and line numbers, never matched values.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ROOT_FILES = {'AGENTS.md', 'LICENSE', 'README.md', 'SECURITY.md', 'run.py',
              'main.py', 'cli.py', 'pyproject.toml', 'render.yaml',
              'requirements.txt', 'requirements-orbit.txt', 'requirements-production.txt', 'requirements-production-lock.txt',
              '.python-version', '.env.example', '.gitignore', '.dockerignore', '.gitattributes'}
SOURCE_DIRS = {'.github', 'backend', 'frontend', 'gpt_researcher', 'multi_agents',
               'supabase', 'tests', 'scripts', 'docs', 'evals'}
EXCLUDED = {'.git', '.venv', 'venv', 'node_modules', '__pycache__', '.pytest_cache',
            '.mypy_cache', '.ruff_cache', '.idea', '.vscode', '.terraform', '.tox', '.nox',
            'dist', 'build', 'htmlcov', 'data', 'logs', 'outputs', 'output', 'uploads',
            'exports', 'my-docs', 'test-results', '.migration', '.next', 'refrence',
            'secrets', 'credentials', 'backup', 'backups'}
LOCAL_FILES = {'.coverage', '.envrc', '.mcp.json', 'orbit_mcp.json', 'nexus_mcp.json',
               'id_rsa', 'id_ed25519', 'id_ecdsa', 'id_dsa'}
LOCAL_SUFFIXES = {'.pem', '.key', '.p12', '.pfx', '.log', '.pyc', '.bak', '.zip',
                  '.db', '.sqlite', '.sqlite3'}
RULES = {
    'private_key': re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
    'google_key': re.compile(rb'AIza[0-9A-Za-z_-]{35}'),
    'groq_key': re.compile(rb'gsk_[A-Za-z0-9]{40,}'),
    'tavily_key': re.compile(rb'tvly-(?:dev-|prod-)?[A-Za-z0-9_-]{20,}'),
    'github_token': re.compile(rb'gh[pousr]_[A-Za-z0-9]{36,}'),
    'supabase_secret': re.compile(rb'sb_secret_[A-Za-z0-9_-]{20,}'),
    'aws_access_key': re.compile(rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b'),
    'jwt': re.compile(rb'eyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}'),
}


def linked(path):
    return path.is_symlink() or path.is_junction()


def candidates():
    paths = [ROOT / name for name in ROOT_FILES]
    for name in sorted(SOURCE_DIRS):
        source = ROOT / name
        if linked(source):
            raise SystemExit(f'Release source directory is a link: {name}')
        for directory, children, filenames in os.walk(source):
            parent = Path(directory)
            children[:] = [child for child in children
                           if child.casefold() not in EXCLUDED
                           and not child.casefold().endswith('.egg-info')
                           and not linked(parent / child)]
            paths.extend(parent / filename for filename in filenames)
    for path in sorted(paths):
        rel = path.relative_to(ROOT)
        name = path.name.casefold()
        if linked(path) or not path.is_file() or not path.resolve().is_relative_to(ROOT):
            continue
        if name.startswith('.env') and rel.as_posix() != '.env.example':
            continue
        if path.suffix.casefold() in LOCAL_SUFFIXES or name in LOCAL_FILES:
            continue
        if name.endswith('.json') and name.startswith(('credentials', 'service-account')):
            continue
        yield path, rel.as_posix()


def main():
    out = ROOT / 'test-results/release'
    if linked(out) or not out.resolve().is_relative_to(ROOT):
        raise SystemExit('Release output must be inside the workspace.')
    out.mkdir(parents=True, exist_ok=True)
    files = list(candidates())
    from dotenv import dotenv_values
    effective = {**dotenv_values(ROOT / '.env'), **os.environ}
    secret_names = ('KEY', 'SECRET', 'PASSWORD', 'TOKEN', 'DATABASE_URL')
    private_values = [value.encode() for name, value in effective.items()
                      if value and len(value) >= 16 and any(marker in name.upper() for marker in secret_names)]
    findings = []
    manifest = {}
    archive_path = out / 'TZ-Orbit-source.zip'
    with tempfile.TemporaryDirectory(dir=out, prefix='candidate-') as stage:
        stage = Path(stage)
        staged_archive = stage / archive_path.name
        with zipfile.ZipFile(staged_archive, 'x', zipfile.ZIP_DEFLATED) as archive:
            for path, name in files:
                data = path.read_bytes()
                manifest[name] = hashlib.sha256(data).hexdigest()
                if any(value in data for value in private_values):
                    findings.append({'path': name, 'category': 'configured_secret'})
                for label, pattern in RULES.items():
                    for match in pattern.finditer(data):
                        findings.append({'path': name, 'line': data[:match.start()].count(b'\n') + 1, 'category': label})
                archive.writestr(name, data)
        (out / 'scan.json').write_text(json.dumps({'files': len(files), 'findings': findings}, indent=2), encoding='utf-8')
        if findings:
            print(json.dumps({'blocked': True, 'findings': findings}, indent=2))
            raise SystemExit(1)
        with zipfile.ZipFile(staged_archive) as archive:
            if archive.testzip() is not None:
                raise SystemExit('Release archive failed its integrity check.')
        with staged_archive.open('rb') as content:
            digest = hashlib.file_digest(content, 'sha256').hexdigest()
        (stage / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
        (stage / 'TZ-Orbit-source.zip.sha256').write_text(f'{digest}  {archive_path.name}\n', encoding='utf-8')
        for path in sorted(stage.iterdir()):
            path.replace(out / path.name)
    print(f'Release: test-results/release/TZ-Orbit-source.zip; {len(files)} files; no high-confidence secret patterns found. Manual review still required.')


if __name__ == '__main__':
    main()
