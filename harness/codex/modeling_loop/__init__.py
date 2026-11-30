"""Optional Codex adapter for the mathematical modeling workflow."""

from pathlib import Path


SKILLS = Path(__file__).resolve().parents[3] / ".agents" / "skills"
WORKFLOW = SKILLS / "math-modeling-workflow"
