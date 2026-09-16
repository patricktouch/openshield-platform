#!/usr/bin/env python3
"""Check declared release evidence; do not execute or test the application."""
from __future__ import annotations
import json
from pathlib import Path
import sys


def evaluate(state: dict) -> list[str]:
    problems: list[str] = []
    if state.get('state') != 'validated':
        problems.append('State is not validated.')
    for field in ['runtime_validated', 'deployment_approved', 'author_review_complete']:
        if state.get(field) is not True:
            problems.append(f'{field} is not true.')
    blockers = state.get('blockers')
    if not isinstance(blockers, list) or not blockers:
        problems.append('Required blocker register missing or empty.')
        return problems
    for issue in blockers:
        if issue.get('status') != 'closed':
            problems.append(f'{issue.get("id", "unknown")}: unresolved.')
        elif not issue.get('verification_evidence') or not issue.get('reviewer'):
            problems.append(f'{issue.get("id", "unknown")}: closure lacks evidence/reviewer.')
    return problems


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    try:
        problems = evaluate(json.loads((root / 'readiness.json').read_text()))
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        print(f'Readiness register invalid: {exc}', file=sys.stderr)
        return 2
    if problems:
        print('HOLD: not eligible for deployment approval.\n' + '\n'.join(' - '+p for p in problems))
        return 2
    print('Declared evidence gate passed; a reviewer must verify all referenced evidence.')
    print('This checks recorded declarations, not actual runtime behavior.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
