#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from agent_backend import backend_available


def run_version(cmd: list[str]) -> dict:
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=20)
        return {'ok': proc.returncode == 0, 'exit_code': proc.returncode, 'output': proc.stdout.strip()[:2000]}
    except Exception as exc:  # noqa: BLE001
        return {'ok': False, 'exit_code': None, 'output': repr(exc)}


def main() -> int:
    ap = argparse.ArgumentParser(description='Check local translation_agent backend readiness.')
    ap.add_argument('--backend', default='hermes', choices=['hermes', 'codex', 'all'])
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args()

    repo = SCRIPT_DIR.parent.parent.resolve()
    checks: dict[str, object] = {
        'repo': str(repo),
        'translation_agent': str(SCRIPT_DIR.parent.resolve()),
        'python': sys.version.split()[0],
        'workdirs_ignored_by_git': (repo / '.gitignore').exists() and 'translation_work/' in (repo / '.gitignore').read_text(),
    }

    backends = ['hermes', 'codex'] if args.backend == 'all' else [args.backend]
    backend_checks = {}
    for backend in backends:
        exe = shutil.which(backend)
        item = {
            'available': backend_available(backend),
            'path': exe,
            'version': run_version([backend, '--version']) if exe else {'ok': False, 'exit_code': None, 'output': 'not found'},
        }
        if backend == 'hermes' and exe:
            item['hint'] = 'Run `hermes doctor` for full provider/tool authentication checks.'
        if backend == 'codex' and exe:
            item['hint'] = 'Run `codex --help` or a small `codex exec` smoke test to verify local CLI auth.'
        backend_checks[backend] = item
    checks['backends'] = backend_checks

    ok = all(item['available'] for item in backend_checks.values())
    checks['ok'] = ok

    if args.json:
        print(json.dumps(checks, ensure_ascii=False, indent=2))
    else:
        print(f"translation_agent: {checks['translation_agent']}")
        print(f"python: {checks['python']}")
        print(f"translation_work gitignored: {checks['workdirs_ignored_by_git']}")
        for name, item in backend_checks.items():
            print(f"\n[{name}]")
            print(f"available: {item['available']}")
            print(f"path: {item['path']}")
            print(f"version_ok: {item['version']['ok']}")
            if item['version']['output']:
                print(item['version']['output'])
            if item.get('hint'):
                print(item['hint'])
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
