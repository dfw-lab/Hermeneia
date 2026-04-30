#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path


def digits(text: str) -> list[str]:
    return re.findall(r'\d+', text)


def paras(text: str) -> list[str]:
    return [p for p in re.split(r'\n\s*\n', text.strip()) if p.strip()]


def detect_output_dir(workdir: Path) -> tuple[Path, str]:
    if (workdir / 'translated').exists():
        return workdir / 'translated', 'translated'
    return workdir / 'revised', 'revised'


def main() -> int:
    ap = argparse.ArgumentParser(description='Audit translated/revised chunks against source chunks.')
    ap.add_argument('--workdir', default='.')
    ap.add_argument('--english-threshold', type=int, default=120, help='Long ASCII run threshold for possible untranslated source')
    args = ap.parse_args()
    workdir = Path(args.workdir).expanduser().resolve()
    source_dir = workdir / 'source_chunks'
    base_dir = workdir / 'base_translation'
    output_dir, output_kind = detect_output_dir(workdir)
    qa_dir = workdir / 'qa'
    reports = workdir / 'reports'
    reports.mkdir(exist_ok=True)

    source_chunks = sorted(source_dir.glob('chunk_*.txt'))
    issues = []
    rows = []
    suffix = '.ko.txt'
    for src in source_chunks:
        cid = src.stem
        out_path = output_dir / f'{cid}{suffix}'
        base = base_dir / f'{cid}.ko.txt'
        qa = qa_dir / f'{cid}.qa.md'
        row = {'chunk': cid, 'source': str(src), output_kind: str(out_path), 'qa': str(qa)}
        if not out_path.exists():
            row['status'] = f'missing_{output_kind}'
            issues.append(row.copy())
            rows.append(row)
            continue
        out = out_path.read_text()
        src_text = src.read_text()
        src_digits = digits(src_text)
        out_digits = digits(out)
        missing_digits = [d for d in src_digits if d not in out_digits]
        long_ascii = re.findall(r'[A-Za-z][A-Za-z0-9 ,.;:\'"!?()\[\]{}\-—]{%d,}' % args.english_threshold, out)
        row.update({
            'status': 'ok',
            'source_digits': src_digits,
            'output_digits': out_digits,
            'missing_digits': missing_digits,
            'source_paragraphs': len(paras(src_text)),
            'base_paragraphs': len(paras(base.read_text())) if base.exists() else None,
            'output_paragraphs': len(paras(out)),
            'qa_exists': qa.exists(),
            'long_ascii_runs': long_ascii[:3],
        })
        if missing_digits or not qa.exists() or long_ascii:
            row['status'] = 'review'
            issues.append(row.copy())
        rows.append(row)

    report = {
        'audited_at': dt.datetime.now().isoformat(timespec='seconds'),
        'workdir': str(workdir),
        'output_kind': output_kind,
        'total_source_chunks': len(source_chunks),
        'output_chunks': len([r for r in rows if Path(r[output_kind]).exists()]),
        'issues_count': len(issues),
        'issues': issues,
        'rows': rows,
    }
    out = reports / 'audit_report.json'
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps({k: report[k] for k in ['audited_at','output_kind','total_source_chunks','output_chunks','issues_count']}, ensure_ascii=False, indent=2))
    print('report:', out)
    return 1 if issues else 0


if __name__ == '__main__':
    raise SystemExit(main())
