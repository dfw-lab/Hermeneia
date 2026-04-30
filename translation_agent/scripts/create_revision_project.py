#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
from pathlib import Path


def copy_or_link(src: Path, dst: Path, copy: bool) -> None:
    if dst.exists() or dst.is_symlink():
        return
    if copy:
        if src.is_dir():
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)
    else:
        dst.symlink_to(src, target_is_directory=src.is_dir())


def main() -> int:
    ap = argparse.ArgumentParser(description='Create a Hermes translation/revision workdir.')
    ap.add_argument('--name', required=True, help='Project name under translation_work/')
    ap.add_argument('--source', required=True, help='Directory containing source chunk_XXXX.txt files')
    ap.add_argument('--base-translation', required=True, help='Directory containing base chunk_XXXX.ko.txt files')
    ap.add_argument('--style', required=True, help='Style bible markdown file')
    ap.add_argument('--root', default=str(Path.cwd() / 'translation_work'), help='Work root directory')
    ap.add_argument('--copy', action='store_true', help='Copy files instead of symlinking source/base dirs')
    args = ap.parse_args()

    source = Path(args.source).expanduser().resolve()
    base_translation = Path(args.base_translation).expanduser().resolve()
    style = Path(args.style).expanduser().resolve()
    work_root = Path(args.root).expanduser().resolve()
    workdir = work_root / args.name

    if not source.exists():
        raise SystemExit(f'Source directory not found: {source}')
    if not base_translation.exists():
        raise SystemExit(f'Base translation directory not found: {base_translation}')
    if not style.exists():
        raise SystemExit(f'Style bible not found: {style}')

    workdir.mkdir(parents=True, exist_ok=True)
    for d in ['revised', 'qa', 'logs', 'reports', 'prompts']:
        (workdir / d).mkdir(exist_ok=True)

    copy_or_link(source, workdir / 'source_chunks', args.copy)
    copy_or_link(base_translation, workdir / 'base_translation', args.copy)
    shutil.copy2(style, workdir / 'style_bible.md')

    source_chunks = sorted((workdir / 'source_chunks').glob('chunk_*.txt'))
    base_chunks = sorted((workdir / 'base_translation').glob('chunk_*.ko.txt'))
    progress = {
        'created_at': dt.datetime.now().isoformat(timespec='seconds'),
        'project_name': args.name,
        'workdir': str(workdir),
        'source_dir': str(source),
        'base_translation_dir': str(base_translation),
        'style_bible': str(workdir / 'style_bible.md'),
        'total_source_chunks': len(source_chunks),
        'total_base_chunks': len(base_chunks),
        'chunks': {},
        'status': 'initialized',
    }
    (workdir / 'translation_progress.json').write_text(json.dumps(progress, ensure_ascii=False, indent=2))
    print(json.dumps(progress, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
