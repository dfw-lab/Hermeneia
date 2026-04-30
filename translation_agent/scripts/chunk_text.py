#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path


def normalize_text(text: str) -> str:
    text = text.replace('\r\n', '\n').replace('\r', '\n').replace('\ufeff', '')
    text = re.sub(r'[ \t]+\n', '\n', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip() + '\n'


def chunk_by_paragraph(text: str, max_chars: int) -> list[str]:
    paragraphs = [p.strip() for p in re.split(r'\n\s*\n', text) if p.strip()]
    chunks = []
    current = []
    size = 0
    for p in paragraphs:
        add = len(p) + (2 if current else 0)
        if current and size + add > max_chars:
            chunks.append('\n\n'.join(current))
            current = [p]
            size = len(p)
        else:
            current.append(p)
            size += add
    if current:
        chunks.append('\n\n'.join(current))
    return chunks


def main() -> int:
    ap = argparse.ArgumentParser(description='Chunk a TXT file for translation_agent.')
    ap.add_argument('--txt', required=True)
    ap.add_argument('--workdir', required=True)
    ap.add_argument('--max-chars', type=int, default=7000)
    args = ap.parse_args()
    txt = Path(args.txt).expanduser().resolve()
    workdir = Path(args.workdir).expanduser().resolve()
    chunks_dir = workdir / 'source_chunks'
    chunks_dir.mkdir(parents=True, exist_ok=True)
    text = normalize_text(txt.read_text(encoding='utf-8', errors='replace'))
    source_copy = workdir / 'source_original.txt'
    source_copy.write_text(text)
    chunks = chunk_by_paragraph(text, args.max_chars)
    manifest_chunks = []
    for i, chunk in enumerate(chunks, start=1):
        cid = f'chunk_{i:04d}'
        path = chunks_dir / f'{cid}.txt'
        path.write_text(chunk.rstrip() + '\n')
        manifest_chunks.append({'id': cid, 'path': str(path), 'chars': len(chunk)})
    manifest = {
        'created_at': dt.datetime.now().isoformat(timespec='seconds'),
        'source_txt': str(txt),
        'workdir': str(workdir),
        'max_chars': args.max_chars,
        'chunk_count': len(chunks),
        'chunks': manifest_chunks,
    }
    (workdir / 'translation_manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(json.dumps({'source_txt': str(txt), 'workdir': str(workdir), 'chunk_count': len(chunks)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
