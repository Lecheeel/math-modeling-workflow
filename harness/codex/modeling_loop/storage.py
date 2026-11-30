"""Local checkpoints, process locks and candidate integrity."""

from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path

from .contracts import LoopError


def save_json(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


@contextmanager
def run_lock(path, *, wait=False, busy="This run is already in use."):
    with path.open("a+b") as handle:
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                mode = msvcrt.LK_LOCK if wait else msvcrt.LK_NBLCK
                msvcrt.locking(handle.fileno(), mode, 1)
            else:
                import fcntl

                mode = fcntl.LOCK_EX if wait else fcntl.LOCK_EX | fcntl.LOCK_NB
                fcntl.flock(handle, mode)
        except OSError as exc:
            raise LoopError(busy) from exc
        yield


def workspace_path(workspace, name):
    relative = Path(name)
    if relative.anchor or ".." in relative.parts or ":" in name:
        raise LoopError(f"Path must stay inside the workspace: {name}")
    path = workspace / relative
    if path.resolve() != path:
        raise LoopError(f"Use the actual path within the workspace: {name}")
    return path


def hash_artifacts(candidate, files):
    if not files or len(set(files)) != len(files):
        raise LoopError("A candidate needs a nonempty list of distinct artifact files.")
    hashes = {}
    for name in files:
        relative = Path(name)
        if relative.is_absolute() or relative.anchor or ".." in relative.parts or ":" in name:
            raise LoopError(f"Artifact path must be relative to the candidate directory: {name}")
        path = (candidate / relative).resolve()
        if not path.is_relative_to(candidate) or not path.is_file() or path.stat().st_size == 0:
            raise LoopError(f"Artifact is missing, empty, or outside the candidate directory: {name}")
        digest = sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        hashes[name] = digest.hexdigest()
    return hashes


def new_state(brief):
    brief = brief.strip()
    if not brief:
        raise LoopError("The brief is empty.")
    return {
        "status": "running", "summary": "Run started.", "rounds": [],
        "best": None, "pending_review": None, "pending_final": None, "accepted": None,
        "feedback": None, "stale_rounds": 0, "brief": brief, "plan": None,
    }
