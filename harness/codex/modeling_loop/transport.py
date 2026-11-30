"""Call the Codex CLI and read a validated phase response."""

import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile

from .contracts import LoopError, validate_research, verify_shape
from .prompts import build_prompt
from .storage import load_json, save_json


def run_codex(command, workspace, prompt, log, timeout):
    with log.open("wb") as output, subprocess.Popen(
        command, cwd=workspace, stdin=subprocess.PIPE, stdout=output, stderr=subprocess.STDOUT,
        start_new_session=os.name != "nt",
    ) as process:
        try:
            process.communicate(input=prompt.encode("utf-8"), timeout=timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            if process.poll() is None:
                if os.name == "nt":
                    subprocess.run(
                        ["taskkill", "/pid", str(process.pid), "/t", "/f"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
                    )
                    if process.poll() is None:
                        process.kill()
                else:
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
            raise
        return process.returncode


def request(phase, schema, folder, workspace, brief, policy, timeout, context):
    executable = shutil.which("codex")
    if executable is None:
        raise LoopError("Codex CLI was not found on PATH.")
    call_dir = Path(tempfile.mkdtemp(prefix=f"{phase}-", dir=folder))
    schema_file = call_dir / "schema.json"
    response_file = call_dir / "response.json"
    log = call_dir / "codex.log"
    save_json(schema_file, schema)
    sandbox = "workspace-write" if phase in {"intake", "solve"} else "read-only"
    if policy == "off":
        search_flags = [
            "--config", "web_search=disabled",
            # Disabled MCP entries still need a valid transport.
            "--config", "mcp_servers.web_search={command='disabled',enabled=false}",
        ]
    else:
        search_flags = ["--search"]
    # Only fixed, ASCII flags and runner-generated relative paths reach Windows npm shims.
    command = [
        executable, "--ask-for-approval", "never", *search_flags, "exec", "--ephemeral", "--skip-git-repo-check",
        "--sandbox", sandbox, "--color", "never",
        "--output-schema", schema_file.relative_to(workspace).as_posix(),
        "--output-last-message", response_file.relative_to(workspace).as_posix(), "-",
    ]
    print(f"{phase} -> {call_dir.relative_to(workspace)}", flush=True)
    try:
        returncode = run_codex(command, workspace, build_prompt(phase, brief, policy, context), log, timeout)
        if returncode != 0:
            raise LoopError(f"Codex exited with code {returncode}.")
        result = load_json(response_file)
        verify_shape(result, schema)
        validate_research(result["research"], policy)
        return result
    except (OSError, ValueError, subprocess.TimeoutExpired, LoopError) as exc:
        raise LoopError(f"{phase}: {exc} See {log}") from exc
