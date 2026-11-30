"""Check the project handoff produced during the writable intake session."""

from .contracts import LoopError
from .storage import hash_artifacts, workspace_path


def check_project(workspace, record):
    project = workspace_path(workspace, record["root"])
    statement = workspace_path(workspace, record["statement"])
    requirements = workspace_path(workspace, record["requirements"])
    memory = workspace_path(workspace, str(project.relative_to(workspace) / "PROJECT_MEMORY.md"))
    if not project.is_dir() or not requirements.is_relative_to(project):
        raise LoopError("Intake must point to an existing project and its requirements file.")
    paths = (statement, requirements, memory)
    if len(set(paths)) != len(paths) or any(not path.is_file() or not path.stat().st_size for path in paths):
        raise LoopError("Intake needs distinct, readable paths for the original statement, requirements and memory.")
    digest = hash_artifacts(workspace, [record["statement"]])[record["statement"]]
    return project, digest
