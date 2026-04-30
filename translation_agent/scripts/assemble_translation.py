#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path


def detect_output_dir(workdir: Path) -> tuple[Path, str]:
    if (workdir / 'translated').exists():
        return workdir / 'translated', 'translated'
    return workdir / 'revised', 'revised'


def main() -> int:
    ap = argparse.ArgumentParser(description='Assemble translated/revised chunks into a TXT.')
    ap.add_argument('--workdir', default='.')
    ap.add_argument('--output', required=True, help='Output txt path, relative to workdir if not absolute')
    ap.add_argument('--allow-base-fallback', action='store_true', help='Use base_translation chunk when output chunk is missing; for revision preview only')
    args = ap.parse_args()
    workdir = Path(args.workdir).expanduser().resolve()
    output_dir, output_kind = detect_output_dir(workdir)
    base_dir = workdir / 'base_translation'
    source_dir = workdir / 'source_chunks'
    reports = workdir / 'reports'
    reports.mkdir(exist_ok=True)

    out = Path(args.output).expanduser()
    if not out.is_absolute():
        out = workdir / out

    chunks = sorted(source_dir.glob('chunk_*.txt'))
    parts = []
    used_output = []
    used_base = []
    missing = []
    for src in chunks:
        cid = src.stem
        candidate = output_dir / f'{cid}.ko.txt'
        base = base_dir / f'{cid}.ko.txt'
        if candidate.exists():
            parts.append(candidate.read_text().rstrip())
            used_output.append(cid)
        elif args.allow_base_fallback and base.exists():
            parts.append(base.read_text().rstrip())
            used_base.append(cid)
        else:
            missing.append(cid)
    if missing:
        raise SystemExit(f'Missing {output_kind} chunks: {missing[:20]} count={len(missing)}. Use --allow-base-fallback for revision preview assembly.')

    out.write_text('\n\n'.join(parts) + '\n')
    report = {
        'assembled_at': dt.datetime.now().isoformat(timespec='seconds'),
        'workdir': str(workdir),
        'output': str(out),
        'output_kind': output_kind,
        'total_chunks': len(chunks),
        'output_chunks_used': len(used_output),
        'base_fallback_chunks_used': len(used_base),
        'missing': missing,
        'preview_mixed': bool(used_base),
    }
    report_path = reports / 'assembly_report.json'
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
