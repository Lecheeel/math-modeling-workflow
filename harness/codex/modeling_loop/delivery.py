"""Package only the files that passed final verification."""

from pathlib import Path
from shutil import copy2
from tempfile import TemporaryDirectory
from urllib.parse import quote

from .contracts import LoopError
from .storage import hash_artifacts, workspace_path


INDEX = "DELIVERY.md"


def check_submission(artifacts, submission):
    paths = {Path(name) for name in artifacts}
    if len(paths) != len(artifacts) or any(path.parts[0].casefold() == INDEX.casefold() for path in paths):
        raise LoopError(f"Use distinct artifact paths. The runner creates {INDEX}.")
    if not submission or len(set(submission)) != len(submission) or not set(submission) <= set(artifacts):
        raise LoopError("The submission list must name distinct files from the candidate artifacts.")


def file_link(name):
    path = Path(name).as_posix()
    label = path.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")
    return f"- [{label}]({quote(path)})"


def index_text(entry):
    lines = ["# 交付清单", "", "## 提交文件", ""]
    lines.extend(file_link(name) for name in entry["submission"])
    support = entry["artifacts"].keys() - set(entry["submission"])
    if support:
        lines.extend(["", "## 支撑材料", ""])
        lines.extend(file_link(name) for name in sorted(support))
    return "\n".join(lines) + "\n"


def verify_package(folder, hashes, index):
    if not folder.is_dir() or folder.is_symlink():
        raise LoopError(f"Delivery location is not a project directory: {folder}")
    files = {path.relative_to(folder) for path in folder.rglob("*") if not path.is_dir() or path.is_symlink()}
    expected = {Path(name) for name in hashes} | {Path(INDEX)}
    if files != expected or (folder / INDEX).is_symlink() or not (folder / INDEX).is_file():
        raise LoopError(f"Delivery files differ from the verified candidate: {folder}")
    for path in files:
        workspace_path(folder, str(path))
    if hash_artifacts(folder, hashes) != hashes or (folder / INDEX).read_text(encoding="utf-8") != index:
        raise LoopError(f"Delivery contents differ from the verified candidate: {folder}")


def publish(project, name, candidate, entry):
    target = workspace_path(project, f"delivery/{name}")
    hashes = entry["artifacts"]
    index = index_text(entry)
    if target.exists():
        verify_package(target, hashes, index)
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=f".{name}-", dir=target.parent) as temporary:
        staged = Path(temporary) / "package"
        staged.mkdir()
        for filename in hashes:
            destination = staged / filename
            destination.parent.mkdir(parents=True, exist_ok=True)
            copy2(candidate / filename, destination)
        (staged / INDEX).write_text(index, encoding="utf-8")
        verify_package(staged, hashes, index)
        staged.rename(target)
    return target
