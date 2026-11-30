#!/usr/bin/env python3
"""Forward the original repository command to the optional Codex adapter."""

from pathlib import Path
import runpy
import sys


def main():
    parents = Path(__file__).resolve().parents
    if len(parents) > 4:
        adapter = parents[4] / "harness" / "codex" / "run_loop.py"
        if adapter.is_file():
            sys.path.insert(0, str(adapter.parent))
            runpy.run_path(str(adapter), run_name="__main__")
            return
    raise SystemExit("The Codex adapter is separate. Run harness/codex/run_loop.py from the full repository.")


if __name__ == "__main__":
    main()
