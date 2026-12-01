#!/usr/bin/env python3
"""Check the independent contest Git root and, optionally, its GitHub push destination."""

import argparse
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit

from import_materials import is_toolkit_root


WORKFLOW_GITHUB = "lecheeel/math-modeling-workflow"
GITHUB_SLUG = re.compile(r"[a-zA-Z0-9-]+/[a-zA-Z0-9_.-]+")


def git_read(project, *arguments):
    return subprocess.run(
        ["git", "-C", str(project), *arguments], capture_output=True, encoding="utf-8",
        errors="replace", check=False,
    )


def github_slug(url):
    scp_style = re.fullmatch(r"git@github\.com:(.+)", url, flags=re.IGNORECASE)
    if scp_style:
        path = scp_style[1]
    else:
        parts = urlsplit(url)
        if parts.scheme not in {"https", "http", "ssh", "git"} or parts.hostname not in {"github.com", "ssh.github.com"}:
            return None
        path = parts.path.removeprefix("/")
    path = path.removesuffix("/").casefold().removesuffix(".git")
    return path if GITHUB_SLUG.fullmatch(path) else None


def check(project, remote=None, expected=None):
    project = project.resolve(strict=True)
    if not project.is_dir():
        raise ValueError("Choose the contest project directory.")
    if is_toolkit_root(project):
        raise ValueError("This directory contains the workflow toolkit. Choose the separate contest project directory.")
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE"):
        if key in os.environ:
            raise ValueError(f"Clear the {key} override before checking and using the contest repository.")
    outcome = git_read(project, "rev-parse", "--show-toplevel")
    if outcome.returncode:
        raise ValueError("Git could not find a working tree for this project. Check or initialize its repository.")
    root = Path(outcome.stdout.rstrip("\r\n")).resolve()
    if root != project:
        raise ValueError(f"Git resolves to a parent repository: {root}. Use a repository rooted at {project}.")

    if remote is not None:
        if expected.casefold() == WORKFLOW_GITHUB:
            raise ValueError("The workflow GitHub repository is reserved for the toolkit.")
        outcome = git_read(project, "remote", "get-url", "--push", "--all", "--", remote)
        if outcome.returncode or not outcome.stdout.strip():
            raise ValueError("Git could not find push URLs for the selected remote.")
        destinations = {github_slug(url) for url in outcome.stdout.splitlines()}
        if WORKFLOW_GITHUB in destinations:
            raise ValueError("A selected push URL points to the workflow GitHub repository.")
        if destinations != {expected.casefold()}:
            raise ValueError(f"The selected remote does not push exclusively to GitHub repository {expected}.")
    return project


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="Actual contest project root.")
    parser.add_argument("--remote", help="Remote to verify before pushing.")
    parser.add_argument("--expected", help="Independently confirmed GitHub OWNER/REPO.")
    args = parser.parse_args()
    if (args.remote is None) != (args.expected is None):
        parser.error("Use --remote and --expected together.")
    if args.expected is not None and not GITHUB_SLUG.fullmatch(args.expected):
        parser.error("--expected must be a GitHub OWNER/REPO.")
    try:
        project = check(args.project, args.remote, args.expected)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"error: {exc}\n")
    print(f"Contest Git root: {project}")
    if args.remote is not None:
        print(f"Verified GitHub push destination: {args.expected}")


if __name__ == "__main__":
    main()
