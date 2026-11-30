#!/usr/bin/env python3
"""Run a bounded, file-backed modeling loop with Codex CLI."""

import argparse
from pathlib import Path
import re

from modeling_loop.contracts import LoopError
from modeling_loop.loop import Loop


def positive_integer(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("Expected a positive integer.")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    parser.add_argument("--name", default="default", help="Run name within the workspace.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--brief", type=Path, help="UTF-8 task brief for a new run.")
    mode.add_argument("--resume", action="store_true", help="Resume from the saved state.")
    mode.add_argument("--full", action="store_true", help="Run from project intake to delivery, or resume this full run.")
    parser.add_argument("--problem", help="Name, number or filename of the problem when the workspace has several.")
    parser.add_argument("--max-rounds", type=positive_integer, default=4, help="Total development review budget.")
    parser.add_argument("--timeout-seconds", type=positive_integer, default=1800, help="Timeout per Codex call.")
    parser.add_argument("--web-search", choices=("auto", "off"), help="Web research policy (default auto; saved on resume).")
    args = parser.parse_args()
    if args.problem is not None and (not args.full or not args.problem.strip()):
        parser.error("--problem needs a nonempty selection and --full.")
    try:
        workspace = args.workspace.resolve(strict=True)
        if not workspace.is_dir() or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,39}", args.name):
            raise LoopError("Provide an existing workspace and a 1–40 character ASCII run name.")
        return Loop(workspace, args.name, args.max_rounds, args.timeout_seconds, args.web_search).start(
            args.brief, args.resume, full=args.full, problem=args.problem,
        )
    except (LoopError, OSError, ValueError) as exc:
        print(f"error: {exc}")
        return 2
    except KeyboardInterrupt:
        print("interrupted: use --resume to continue from the last saved review.")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
