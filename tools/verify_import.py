#!/usr/bin/env python3
"""Verify original recovered bytes. Never import or execute the application."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys


def safe_path(root: Path, relative: str) -> Path:
    pure = PurePosixPath(relative)
    if (not relative or pure.is_absolute() or '..' in pure.parts
            or '\\' in relative or ':' in relative):
        raise ValueError(f'Unsafe manifest path: {relative!r}')
    root = root.resolve()
    candidate = root.joinpath(*pure.parts)
    current = root
    for part in pure.parts:
        current /= part
        if current.is_symlink():
            raise ValueError(f'Symlink forbidden: {relative}')
    if not candidate.resolve().is_relative_to(root):
        raise ValueError(f'Path escaped component root: {relative}')
    return candidate


def verify_entries(root: Path, entries: list[dict]) -> list[str]:
    errors: list[str] = []
    seen: set[str] = set()
    for entry in entries:
        try:
            relative = entry['repository_path']
            if relative in seen:
                raise ValueError(f'Duplicate manifest path: {relative}')
            seen.add(relative)
            path = safe_path(root, relative)
            if not path.is_file():
                errors.append(f'MISSING: {relative}')
                continue
            content = path.read_bytes()
            if len(content) != entry['size_bytes']:
                errors.append(f'SIZE CHANGED: {relative}')
            if hashlib.sha256(content).hexdigest() != entry['sha256']:
                errors.append(f'CONTENT CHANGED: {relative}')
        except (OSError, ValueError, KeyError, TypeError) as exc:
            errors.append(str(exc))
    return errors


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    try:
        manifest = json.loads((root / 'provenance/import-manifest.json').read_text())
        entries = manifest['files']
        if len(entries) != manifest['files_recovered']:
            raise ValueError('Manifest file-count disagreement')
        errors = verify_entries(root, entries)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f'Import verification failed: {exc}', file=sys.stderr)
        return 1
    if errors:
        print('\n'.join(errors), file=sys.stderr)
        print('Manifest describes the original import. Trace later reviewed source changes '
              'through Git; do not rewrite historical hashes.', file=sys.stderr)
        return 1
    print(f'PASS: {len(entries)} recovered file contents match the original RPM snapshot.')
    print('No application code imported or executed. Not runtime validation.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
