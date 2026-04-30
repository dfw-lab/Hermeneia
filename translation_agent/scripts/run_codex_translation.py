#!/usr/bin/env python3
from __future__ import annotations

# Backward-compatible wrapper.  Prefer run_translation.py for new work.
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from run_translation import main


if __name__ == '__main__':
    if '--backend' not in sys.argv:
        sys.argv.extend(['--backend', 'codex'])
    raise SystemExit(main())
