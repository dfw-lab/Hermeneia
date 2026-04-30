#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from agent_backend import run_backend

DEFAULT_TEMPLATE = SCRIPT_DIR.parent / 'templates' / 'literary_revision_prompt_template.txt'


def now() -> str:
    return dt.datetime.now().isoformat(timespec='seconds')


def digits(text: str) -> list[str]:
    return re.findall(r'\d+', text)


def paragraph_count(text: str) -> int:
    return len([p for p in re.split(r'\n\s*\n', text.strip()) if p.strip()])


def load_progress(workdir: Path) -> dict:
    p = workdir / 'translation_progress.json'
    if p.exists():
        return json.loads(p.read_text())
    return {'created_at': now(), 'workdir': str(workdir), 'chunks': {}}


def save_progress(workdir: Path, progress: dict) -> None:
    progress['updated_at'] = now()
    (workdir / 'translation_progress.json').write_text(json.dumps(progress, ensure_ascii=False, indent=2))


def chunk_id(num: int) -> str:
    return f'chunk_{num:04d}'


def build_prompt(workdir: Path, num: int, template_path: Path) -> str:
    cid = chunk_id(num)
    source_path = workdir / 'source_chunks' / f'{cid}.txt'
    base_path = workdir / 'base_translation' / f'{cid}.ko.txt'
    style_path = workdir / 'style_bible.md'
    if not source_path.exists():
        raise FileNotFoundError(source_path)
    if not base_path.exists():
        raise FileNotFoundError(base_path)
    if not style_path.exists():
        raise FileNotFoundError(style_path)
    template = template_path.read_text()
    return template.format(
        chunk_id=cid,
        style_bible=style_path.read_text(),
        source_text=source_path.read_text(),
        base_translation=base_path.read_text(),
    )


def run_chunk(
    workdir: Path,
    num: int,
    *,
    backend: str,
    model: str,
    skip_existing: bool,
    template_path: Path,
    hermes_toolsets: str,
    yolo: bool,
    dry_run: bool,
) -> int:
    cid = chunk_id(num)
    revised = workdir / 'revised' / f'{cid}.ko.txt'
    qa = workdir / 'qa' / f'{cid}.qa.md'
    if skip_existing and revised.exists() and qa.exists():
        print(f'SKIP {cid}')
        return 0

    for d in ['revised', 'qa', 'logs']:
        (workdir / d).mkdir(exist_ok=True)

    prompt_path = workdir / 'logs' / f'{cid}.prompt.txt'
    log_path = workdir / 'logs' / f'{cid}.{backend}.log'
    last_path = workdir / 'logs' / f'{cid}.{backend}.last.txt'
    prompt_path.write_text(build_prompt(workdir, num, template_path))

    progress = load_progress(workdir)
    progress.setdefault('chunks', {})[cid] = {
        'status': 'dry_run' if dry_run else 'running',
        'started_at': now(),
        'backend': backend,
        'model': model,
        'prompt_path': str(prompt_path),
    }
    save_progress(workdir, progress)

    print('RUN', cid, 'backend', backend, 'model', model)
    result = run_backend(
        backend=backend,
        workdir=workdir,
        prompt_path=prompt_path,
        log_path=log_path,
        last_path=last_path,
        model=model,
        hermes_toolsets=hermes_toolsets,
        yolo=yolo,
        dry_run=dry_run,
    )

    progress = load_progress(workdir)
    entry = progress.setdefault('chunks', {}).setdefault(cid, {})
    entry['finished_at'] = now()
    entry['exit_code'] = result.returncode
    entry['log_path'] = str(log_path)
    entry['last_path'] = str(last_path)
    if result.error:
        entry['error'] = result.error

    if dry_run:
        entry['status'] = 'dry_run'
        save_progress(workdir, progress)
        print('dry_run', cid, 'exit', result.returncode)
        return result.returncode

    if result.returncode == 0 and revised.exists() and qa.exists():
        src = (workdir / 'source_chunks' / f'{cid}.txt').read_text()
        base = (workdir / 'base_translation' / f'{cid}.ko.txt').read_text()
        out = revised.read_text()
        missing = [d for d in digits(src) if d not in digits(out)]
        entry.update({
            'status': 'done' if not missing else 'needs_digit_review',
            'missing_source_digits': missing,
            'source_paragraphs': paragraph_count(src),
            'base_paragraphs': paragraph_count(base),
            'revision_paragraphs': paragraph_count(out),
        })
    else:
        entry['status'] = 'failed'
    save_progress(workdir, progress)
    print(entry['status'], cid, 'exit', result.returncode)
    return result.returncode


def main() -> int:
    ap = argparse.ArgumentParser(description='Run revision chunks with an embedded agent backend such as Hermes or Codex.')
    ap.add_argument('--workdir', default='.', help='Translation workdir. Default: current directory')
    ap.add_argument('--backend', default='hermes', choices=['hermes', 'codex', 'dry-run'])
    ap.add_argument('--model', default='gpt-5.5')
    ap.add_argument('--hermes-toolsets', default='file,terminal')
    ap.add_argument('--yolo', action='store_true', help='Pass --yolo to Hermes/Codex. Use only for trusted local workdirs.')
    ap.add_argument('--dry-run', action='store_true', help='Write prompts/logs/progress without calling an LLM backend.')
    ap.add_argument('--start', type=int, default=1)
    ap.add_argument('--end', type=int, default=1)
    ap.add_argument('--only', type=int, nargs='*')
    ap.add_argument('--skip-existing', action='store_true')
    ap.add_argument('--template', default=str(DEFAULT_TEMPLATE))
    args = ap.parse_args()

    workdir = Path(args.workdir).expanduser().resolve()
    template_path = Path(args.template).expanduser().resolve()
    nums = args.only if args.only else list(range(args.start, args.end + 1))
    failures = []
    for num in nums:
        rc = run_chunk(
            workdir,
            num,
            backend=args.backend,
            model=args.model,
            skip_existing=args.skip_existing,
            template_path=template_path,
            hermes_toolsets=args.hermes_toolsets,
            yolo=args.yolo,
            dry_run=args.dry_run,
        )
        if rc != 0:
            failures.append(num)
    if failures:
        print('FAILED', failures)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
