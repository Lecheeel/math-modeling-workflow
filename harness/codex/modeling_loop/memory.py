"""Project-wide memory keeps one managed summary per named run."""

import os
from pathlib import Path
import re

from . import WORKFLOW
from .contracts import LoopError


def brief_line(value):
    return " ".join(value.split())[:260].replace("<", "&lt;").replace(">", "&gt;")


def update_project_memory(workspace, root, state):
    path = workspace / "PROJECT_MEMORY.md"
    if path.is_symlink():
        raise LoopError("PROJECT_MEMORY.md must be an ordinary project file.")
    if path.exists():
        content = path.read_text(encoding="utf-8-sig")
    else:
        content = (WORKFLOW / "assets" / "project-memory.md").read_text(encoding="utf-8")
    start = f"<!-- modeling-loop:{root.name}:begin -->"
    end = f"<!-- modeling-loop:{root.name}:end -->"
    status = state["status"]
    phase = state.get("phase")
    relative = Path(os.path.relpath(root, workspace)).as_posix()
    lines = [
        start, f"### {root.name}", "",
        f"- 进展 `{status}`" + (f" · `{phase}`" if phase else "") + f" · 已复验 {len(state['rounds'])} 轮",
        f"- [运行状态](<{relative}/state.json>)",
    ]
    picked = state["accepted"] or state["best"]
    if picked:
        label = "已验收交付" if status == "complete" else "保留候选"
        if status == "complete" and state.get("delivery"):
            lines.append(f"- [{label}](<delivery/{root.name}/DELIVERY.md>)")
        else:
            lines.append(f"- [{label}](<{relative}/{picked['folder']}/candidate>)")
        lines.append(f"- 开发复验依据 {brief_line(picked['review']['summary'])}")
    if status == "final_unverified":
        lines.append("- 待办 重新设计独立终验。")
    elif status != "complete":
        issues = (state.get("feedback") or {}).get("issues", [])
        for issue in issues[:4]:
            lines.append(f"- 待办 {brief_line(issue['next_step'])}")
        if not issues and status in {"blocked", "error", "interrupted"}:
            next_check = "终验所需证据或工具待核对。" if phase == "final" else brief_line(state["summary"])
            lines.append(f"- 跟踪 {next_check}")
        if not state["rounds"] and state["plan"]:
            for check in state["plan"]["checks"][:3]:
                lines.append(f"- 待核 {brief_line(check['requirement'])}")
    research = state.get("research")
    if research and research.get("phase") == phase:
        lines.append(f"- 检索 `{research['status']}` · {brief_line(research['note'])}")
    for source in list(state.get("sources", {}).values())[-4:]:
        lines.append(f"  - `{source['use']}` {brief_line(source['finding'])} [来源](<{source['url']}>)")
    block = "\n".join([*lines, end])
    managed = re.compile(f"^{re.escape(start)}$.*?^{re.escape(end)}$", re.MULTILINE | re.DOTALL)
    if managed.search(content):
        updated = managed.sub(lambda _: block, content, count=1)
    elif start in content or end in content:
        raise LoopError(f"The project memory block for {root.name} has an incomplete marker.")
    else:
        spacing = "\n" if content.endswith("\n") else "\n\n"
        updated = content + spacing + block + "\n"
    if updated != content:
        temporary = root.parent / "project-memory.tmp"
        temporary.write_text(updated, encoding="utf-8")
        temporary.replace(path)
