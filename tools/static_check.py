#!/usr/bin/env python3
"""Limited syntax/hygiene checks; parse recovered source as data, never import it."""
from __future__ import annotations
import ast
import json
from pathlib import Path
import re
import sys

SECRET_PATTERNS = {
    'private-key header': re.compile(r'-{5}BEGIN (?:RSA |EC |OPENSSH )?' + r'PRIVATE KEY-{5}'),
    'AWS access-key pattern': re.compile(r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b'),
    'GitHub classic-token pattern': re.compile(r'\bgh[pousr]_[A-Za-z0-9]{36,}\b'),
    'Google API-key pattern': re.compile(r'\bAIza[0-9A-Za-z_-]{35}\b'),
}
FORBIDDEN_SUFFIXES = {'.rpm', '.iso', '.ova', '.ovf', '.vmdk', '.vhd', '.vhdx',
                      '.qcow2', '.db', '.sqlite', '.sqlite3', '.key', '.pem',
                      '.p12', '.pfx', '.bak', '.old'}


def parse_python(text: str, filename: str = '<source>') -> ast.Module:
    return ast.parse(text, filename=filename)


def secret_labels(text: str) -> list[str]:
    return [label for label, pattern in SECRET_PATTERNS.items() if pattern.search(text)]


def forbidden_path(relative: Path) -> bool:
    name = relative.name.lower()
    if name.endswith('.example'):
        return False
    return (relative.suffix.lower() in FORBIDDEN_SUFFIXES
            or name == '.env' or name.startswith('.env.') or name.endswith('.env')
            or name in {'id_rsa', 'id_ed25519'} or name.endswith('~')
            or bool(re.search(r'\.py\.\d+$|\.before-|\.backup-|\.html\.old', name)))


def inspect(root: Path) -> tuple[list[str], int]:
    errors: list[str] = []
    python_count = 0
    for path in sorted(root.rglob('*')):
        relative = path.relative_to(root)
        if any(p in {'.git', '__pycache__', '.venv', 'venv', '.pytest_cache'} for p in relative.parts):
            continue
        if path.is_symlink():
            errors.append(f'Symlink requires explicit review: {relative}')
            continue
        if not path.is_file():
            continue
        if forbidden_path(relative):
            errors.append(f'Forbidden source-tree artifact: {relative}')
        try:
            text = path.read_text(encoding='utf-8')
        except (OSError, UnicodeError) as exc:
            errors.append(f'Non-text/unreadable file requires review: {relative}: {exc}')
            continue
        if path.suffix == '.py':
            try:
                parse_python(text, str(relative))
                python_count += 1
            except SyntaxError as exc:
                errors.append(f'Python syntax error: {relative}:{exc.lineno}: {exc.msg}')
        if path.suffix == '.json':
            try:
                json.loads(text)
            except json.JSONDecodeError as exc:
                errors.append(f'Invalid JSON: {relative}:{exc.lineno}: {exc.msg}')
        for label in secret_labels(text):
            errors.append(f'Potential {label}: {relative}; inspect privately, do not print secret')
    for required in ['backend/main.py', 'backend/requirements.txt', 'backend/static/.gitkeep',
                     'readiness.json', 'provenance/import-manifest.json', 'docs/ATTRIBUTION.md']:
        if not (root / required).is_file():
            errors.append(f'Missing required recovery file: {required}')
    return errors, python_count


def main() -> int:
    if sys.version_info < (3, 10):
        print('Use Python 3.10+ for repository helpers.', file=sys.stderr)
        return 1
    root = Path(__file__).resolve().parents[1]
    errors, count = inspect(root)
    if errors:
        print('\n'.join(errors), file=sys.stderr)
        return 1
    try:
        readiness = json.loads((root / 'readiness.json').read_text())
        unresolved = sum(item.get('status') != 'closed' for item in readiness['blockers'])
        print(f'PASS: parsed {count} Python files; JSON/text/path checks passed.')
        print(f'Readiness: {readiness["state"]}; {unresolved} recorded unresolved blockers.')
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f'Invalid readiness register: {exc}', file=sys.stderr)
        return 1
    print('No application import, dependency install, service, scanner, SSH or cloud call occurred.')
    print('LIMIT: syntax/heuristic hygiene are not runtime, comprehensive secret-scan or security acceptance.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
