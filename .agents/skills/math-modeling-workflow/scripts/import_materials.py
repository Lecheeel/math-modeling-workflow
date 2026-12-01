#!/usr/bin/env python3
"""Check or apply explicit mappings of contest materials inside one workspace."""

import argparse
from dataclasses import dataclass
import filecmp
import json
import os
from pathlib import Path
import shutil
import stat
import sys


WORKSPACE_METADATA = {".git", ".agents", ".modeling-loop", "agents.md", "project_memory.md"}
KIT_PATHS = {".gitignore", "readme.md", "docs", "examples", "harness", "tests"}
KIT_ENTRY = Path(".agents/skills/math-modeling-workflow/SKILL.md")
KIT_RUNNER = Path("harness/codex/run_loop.py")


@dataclass(frozen=True)
class Mapping:
    source: Path
    target: Path
    action: str


def relative(raw, field):
    if not isinstance(raw, str) or not raw:
        raise ValueError(f"{field} must be a relative path.")
    parts = raw.replace("\\", "/").split("/")
    if any(part in {"", ".", ".."} or ":" in part or "\0" in part for part in parts):
        raise ValueError(f"{field} must stay inside its directory: {raw!r}")
    if os.name == "nt" and any(part.rstrip(" .") != part for part in parts):
        raise ValueError(f"{field} contains an ambiguous Windows path component: {raw!r}")
    return Path(*parts)


def is_toolkit_root(path):
    return (path / KIT_ENTRY).is_file() and (path / KIT_RUNNER).is_file()


def inspect_path(workspace, path, *, directory=False):
    """Check existing path components and return the leaf metadata, if present."""
    parts = path.relative_to(workspace).parts
    if any(name.casefold() in WORKSPACE_METADATA for name in parts):
        raise ValueError(f"Protected workflow or project path: {path}")
    parent = workspace
    for name in parts:
        if name.casefold() in KIT_PATHS and is_toolkit_root(parent):
            raise ValueError(f"Protected workflow or project path: {path}")
        entry = parent / name
        try:
            info = entry.lstat()
        except FileNotFoundError:
            return None
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f"Leave links and mounted paths at their original location: {entry}")
        parent = entry
        expected = stat.S_ISDIR if directory or entry != path else stat.S_ISREG
        if not expected(info.st_mode):
            raise ValueError(f"Expected a {'directory' if expected == stat.S_ISDIR else 'regular file'}: {entry}")
    return parent.lstat()


def read_mappings(entries, workspace, project):
    if not isinstance(entries, list) or not entries:
        raise ValueError("Provide a nonempty JSON list of file mappings.")
    mappings = []
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"source", "target", "action"}:
            raise ValueError("Each mapping needs source, target, and action.")
        if entry["action"] not in ("copy", "move"):
            raise ValueError("A mapping's action must be copy or move.")
        source = workspace / relative(entry["source"], "source")
        target = project / relative(entry["target"], "target")
        mappings.append(Mapping(source, target, entry["action"]))

    sources = {item.source for item in mappings}
    targets = {item.target for item in mappings}
    if len(sources) != len(mappings) or len(targets) != len(mappings):
        raise ValueError("Use distinct source and target paths in the plan.")
    for item in mappings:
        if item.target != item.source and item.target in sources:
            raise ValueError(f"A target is also another mapping's source: {item.target}")
        if targets.intersection(item.target.parents):
            raise ValueError(f"A target path would require another target to be a directory: {item.target}")
    return mappings


def check_mapping(workspace, item):
    source = inspect_path(workspace, item.source)
    target = inspect_path(workspace, item.target)
    if source is None:
        if target is not None:
            return "target_only"
        raise ValueError(f"Source is missing: {item.source}")
    if target is None:
        return item.action
    if filecmp.cmp(item.source, item.target, shallow=False):
        return "same_content"
    raise ValueError(f"Target already contains different content: {item.target}")


def copy_exclusive(source, target):
    created = False
    try:
        with source.open("rb") as input_file, target.open("xb") as output_file:
            created = True
            before = os.fstat(input_file.fileno())
            shutil.copyfileobj(input_file, output_file)
            after = os.fstat(input_file.fileno())
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise ValueError(f"Source changed while copying: {source}")
        shutil.copystat(source, target)
    except BaseException:
        if created:
            target.unlink(missing_ok=True)
        raise


def apply_mapping(item):
    item.target.parent.mkdir(parents=True, exist_ok=True)
    if item.action == "copy":
        copy_exclusive(item.source, item.target)
        return "copied"
    try:
        os.link(item.source, item.target)
    except FileExistsError:
        raise
    except OSError:
        copy_exclusive(item.source, item.target)
    item.source.unlink()
    return "moved"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=Path.cwd(), help="Directory containing the inputs.")
    parser.add_argument("--project", default=".", help="Project directory relative to the workspace.")
    parser.add_argument("--plan", type=Path, required=True, help="UTF-8 JSON file of explicit mappings.")
    parser.add_argument("--apply", action="store_true", help="Apply the checked plan. Default is a read-only check.")
    args = parser.parse_args()
    try:
        workspace = args.workspace.resolve(strict=True)
        if not workspace.is_dir():
            raise ValueError("The workspace must be a directory.")
        project = workspace if args.project == "." else workspace / relative(args.project, "project")
        inspect_path(workspace, project, directory=True)
        entries = json.loads(args.plan.read_text(encoding="utf-8-sig"))
        mappings = read_mappings(entries, workspace, project)
        statuses = [check_mapping(workspace, item) for item in mappings]
        for item, status in zip(mappings, statuses):
            if args.apply and status in ("copy", "move"):
                status = apply_mapping(item)
            print(json.dumps({
                "source": item.source.relative_to(workspace).as_posix(),
                "target": item.target.relative_to(workspace).as_posix(),
                "status": status,
            }), flush=True)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
