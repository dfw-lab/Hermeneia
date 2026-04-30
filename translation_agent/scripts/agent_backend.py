#!/usr/bin/env python3
from __future__ import annotations

import dataclasses
import shutil
import subprocess
from pathlib import Path


@dataclasses.dataclass
class BackendResult:
    backend: str
    command: list[str]
    returncode: int
    log_path: Path
    last_path: Path
    dry_run: bool = False
    error: str | None = None


def command_exists(name: str) -> bool:
    return shutil.which(name) is not None


def backend_available(backend: str) -> bool:
    backend = backend.lower()
    if backend == 'dry-run':
        return True
    if backend == 'hermes':
        return command_exists('hermes')
    if backend == 'codex':
        return command_exists('codex')
    return False


def build_command(
    *,
    backend: str,
    workdir: Path,
    prompt_path: Path,
    last_path: Path,
    model: str,
    hermes_toolsets: str = 'file,terminal',
    yolo: bool = False,
) -> list[str]:
    backend = backend.lower()
    if backend == 'codex':
        cmd = [
            'codex', 'exec',
            '--skip-git-repo-check',
            '-C', str(workdir),
            '--sandbox', 'workspace-write',
            '--model', model,
            '--output-last-message', str(last_path),
        ]
        if yolo:
            cmd.append('--yolo')
        cmd.append('-')
        return cmd

    if backend == 'hermes':
        # Hermes CLI currently accepts the prompt through -q/--query.  We pass the
        # full prompt as one argv item instead of shell interpolation so secrets and
        # quoting are not exposed to a shell.  Chunk sizes are intentionally kept
        # modest by this project to stay below OS argv limits.
        prompt = prompt_path.read_text()
        cmd = [
            'hermes', 'chat',
            '-q', prompt,
            '-m', model,
            '--toolsets', hermes_toolsets,
            '--source', 'pdftranslator-translation-agent',
            '-Q',
        ]
        if yolo:
            cmd.insert(1, '--yolo')
        return cmd

    raise ValueError(f'Unsupported backend: {backend}')


def run_backend(
    *,
    backend: str,
    workdir: Path,
    prompt_path: Path,
    log_path: Path,
    last_path: Path,
    model: str,
    hermes_toolsets: str = 'file,terminal',
    yolo: bool = False,
    dry_run: bool = False,
) -> BackendResult:
    backend = backend.lower()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    last_path.parent.mkdir(parents=True, exist_ok=True)

    if dry_run or backend == 'dry-run':
        cmd = build_command(
            backend='hermes',
            workdir=workdir,
            prompt_path=prompt_path,
            last_path=last_path,
            model=model,
            hermes_toolsets=hermes_toolsets,
            yolo=yolo,
        )
        preview = [cmd[0], cmd[1], '-q', f'@{prompt_path}', '-m', model]
        if backend == 'codex':
            preview = ['codex', 'exec', '-C', str(workdir), '--model', model, f'< {prompt_path}']
        message = (
            'DRY RUN ONLY\n'
            f'backend={backend}\n'
            f'workdir={workdir}\n'
            f'prompt_path={prompt_path}\n'
            f'command_preview={preview}\n'
        )
        log_path.write_text(message)
        last_path.write_text(message)
        return BackendResult(backend=backend, command=preview, returncode=0, log_path=log_path, last_path=last_path, dry_run=True)

    if not backend_available(backend):
        error = f'Required CLI not found for backend={backend}. Install/authenticate it first.'
        log_path.write_text(error + '\n')
        last_path.write_text(error + '\n')
        return BackendResult(backend=backend, command=[], returncode=127, log_path=log_path, last_path=last_path, error=error)

    cmd = build_command(
        backend=backend,
        workdir=workdir,
        prompt_path=prompt_path,
        last_path=last_path,
        model=model,
        hermes_toolsets=hermes_toolsets,
        yolo=yolo,
    )

    if backend == 'codex':
        with prompt_path.open('rb') as stdin, log_path.open('wb') as log:
            proc = subprocess.run(cmd, stdin=stdin, stdout=log, stderr=subprocess.STDOUT, cwd=workdir)
    else:
        with log_path.open('wb') as log:
            proc = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, cwd=workdir)
        # Hermes does not have Codex's --output-last-message equivalent here, so
        # keep the captured CLI output as the last-message artifact for auditing.
        try:
            last_path.write_text(log_path.read_text())
        except UnicodeDecodeError:
            last_path.write_bytes(log_path.read_bytes())

    return BackendResult(backend=backend, command=cmd, returncode=proc.returncode, log_path=log_path, last_path=last_path)
