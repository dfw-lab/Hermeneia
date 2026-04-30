#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_STYLE = SCRIPT_DIR.parent / 'templates' / 'public_domain_literary_style_bible.md'


def main() -> int:
    ap = argparse.ArgumentParser(description='Create a source-only translation project from a public-domain TXT file.')
    ap.add_argument('--name', required=True, help='Project name under translation_work/')
    ap.add_argument('--txt', required=True, help='Source TXT path')
    ap.add_argument('--style', default=str(DEFAULT_STYLE), help='Style bible markdown file')
    ap.add_argument('--root', default=str(Path.cwd() / 'translation_work'))
    ap.add_argument('--max-chars', type=int, default=7000)
    args = ap.parse_args()
    txt = Path(args.txt).expanduser().resolve()
    style = Path(args.style).expanduser().resolve()
    root = Path(args.root).expanduser().resolve()
    workdir = root / args.name
    if not txt.exists():
        raise SystemExit(f'TXT not found: {txt}')
    if not style.exists():
        raise SystemExit(f'Style bible not found: {style}')
    for d in ['translated', 'qa', 'logs', 'reports', 'prompts']:
        (workdir / d).mkdir(parents=True, exist_ok=True)
    shutil.copy2(style, workdir / 'style_bible.md')
    chunk_script = SCRIPT_DIR / 'chunk_text.py'
    subprocess.check_call(['python3', str(chunk_script), '--txt', str(txt), '--workdir', str(workdir), '--max-chars', str(args.max_chars)])
    progress = {
        'created_at': dt.datetime.now().isoformat(timespec='seconds'),
        'project_name': args.name,
        'workdir': str(workdir),
        'source_txt': str(txt),
        'style_bible': str(workdir / 'style_bible.md'),
        'chunks': {},
        'status': 'initialized',
    }
    (workdir / 'translation_progress.json').write_text(json.dumps(progress, ensure_ascii=False, indent=2))
    print(json.dumps(progress, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
