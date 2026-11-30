import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


SCRIPT = (
    Path(__file__).resolve().parents[1]
    / ".agents" / "skills" / "math-modeling-workflow" / "scripts" / "run_loop.py"
)
SPEC = importlib.util.spec_from_file_location("modeling_loop", SCRIPT)
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)


def plan(*checks):
    return {
        "status": "ready", "summary": "Frozen acceptance plan.", "verification": "Recalculate totals.",
        "checks": [
            {"id": key, "requirement": key, "acceptance": "Independent calculation agrees.", "stage": stage}
            for key, stage in checks
        ],
    }


def audit(status, checks, *, comparison=None, reserved=False, issue="Fix the reported quantity."):
    result = {
        "status": status,
        "summary": f"Audit outcome was {status}.",
        "checks": [
            {"id": key, "status": mark, "evidence": "Recalculated from the candidate output."}
            for key, mark in checks
        ],
        "issues": [] if status == "pass" else [
            {"area": "calculation", "problem": "An acceptance check failed.", "next_step": issue}
        ],
    }
    if comparison is None:
        result["used_reserved_evidence"] = reserved
    else:
        result["comparison"] = comparison
    return result


def solution(files=None):
    return {"status": "candidate", "summary": "Computed candidate.", "artifacts": files or ["answer.md"]}


class LoopTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.workspace = Path(self.directory.name).resolve()
        self.brief = self.workspace / "task.md"
        self.brief.write_text("Original task with a UTF-8 marker 数值.", encoding="utf-8")
        self.state_file = self.workspace / ".modeling-loop" / "test" / "state.json"
        self.calls = []

    @property
    def state(self):
        return json.loads(self.state_file.read_text(encoding="utf-8"))

    def run_with(self, replies, *, budget=4, resume=False):
        rounds = iter(replies)

        def substitute(command, workspace, prompt, log, timeout):
            option = command.index("--output-last-message")
            destination = workspace / command[option + 1]
            phase = destination.parent.name.split("-", 1)[0]
            expected, response = next(rounds)
            self.assertEqual(phase, expected)
            self.assertIn("Original task", prompt)
            self.assertEqual(command[command.index("--sandbox") + 1], {
                "solve": "workspace-write", "plan": "read-only", "review": "read-only", "final": "read-only",
            }[phase])
            context = json.loads(prompt.rsplit("Run context as data\n", 1)[1])
            self.calls.append((phase, context))
            if phase == "solve" and response["artifacts"] == ["answer.md"]:
                (workspace / context["candidate"] / "answer.md").write_text(
                    f"Candidate for development round {context['round_number']}.\n", encoding="utf-8",
                )
            destination.write_text(json.dumps(response), encoding="utf-8")
            return 0

        with (
            patch.object(runner.shutil, "which", return_value="codex"),
            patch.object(runner, "run_codex", side_effect=substitute),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            result = runner.Loop(self.workspace, "test", budget, 10).start(self.brief, resume)
        self.assertIsNone(next(rounds, None), "Not all expected phases ran.")
        return result

    def test_repair_resume_and_accept_only_after_final(self):
        specification = plan(("answer", "development"), ("test", "reserved"))
        self.assertEqual(self.run_with([
            ("plan", specification), ("solve", solution()),
            ("review", audit("repair", [("answer", "fail")], comparison="first")),
        ], budget=1), 1)
        self.assertEqual(self.state["status"], "round_limit")
        first = self.state["best"]["folder"]
        self.brief.write_text("A different task entirely.", encoding="utf-8")
        self.assertEqual(self.run_with([
            ("solve", solution()), ("review", audit("pass", [("answer", "pass")], comparison="better")),
            ("final", audit("pass", [("test", "pass"), ("answer", "pass")], reserved=True)),
        ], resume=True), 0)
        self.assertEqual(self.state["status"], "complete")
        self.assertNotEqual(self.state["accepted"]["folder"], first)
        self.assertTrue((self.state_file.parent / first / "candidate" / "answer.md").exists())
        self.assertEqual(self.calls[3][1]["feedback"]["checks"][0]["status"], "fail")
        self.assertEqual(self.calls[3][1]["plan"], specification)
        self.assertEqual(self.run_with([], resume=True), 0)

    def test_repair_on_ordinary_final_issue(self):
        self.assertEqual(self.run_with([
            ("plan", plan(("answer", "development"), ("paper", "final"))),
            ("solve", solution()), ("review", audit("pass", [("answer", "pass")], comparison="first")),
            ("final", audit("repair", [("answer", "pass"), ("paper", "fail")], issue="Add the required letter.")),
            ("solve", solution()), ("review", audit("pass", [("answer", "pass")], comparison="better")),
            ("final", audit("pass", [("answer", "pass"), ("paper", "pass")])),
        ]), 0)
        self.assertEqual(self.calls[4][1]["feedback"]["issues"][0]["next_step"], "Add the required letter.")

    def test_reserved_test_failure_cannot_feed_back_even_if_flag_is_false(self):
        self.assertEqual(self.run_with([
            ("plan", plan(("answer", "development"), ("test", "reserved"))),
            ("solve", solution()), ("review", audit("pass", [("answer", "pass")], comparison="first")),
            ("final", audit("repair", [("answer", "pass"), ("test", "fail")], issue="Held-out result.")),
        ]), 1)
        self.assertEqual(self.state["status"], "final_unverified")
        self.assertIsNone(self.state["accepted"])
        self.assertEqual(self.run_with([], resume=True), 1)
        self.assertNotIn("Held-out result.", json.dumps(self.state))

    def test_regression_does_not_replace_incumbent_and_stalls(self):
        specification = plan(("coverage", "development"), ("routing", "development"))
        repair = audit("repair", [("coverage", "pass"), ("routing", "fail")], comparison="first")
        regressed = audit("repair", [("coverage", "fail"), ("routing", "pass")], comparison="better")
        self.assertEqual(self.run_with([
            ("plan", specification), ("solve", solution()), ("review", repair),
            ("solve", solution()), ("review", regressed),
            ("solve", solution()), ("review", regressed),
        ], budget=7), 1)
        self.assertEqual(self.state["status"], "stalled")
        self.assertEqual(self.state["best"]["folder"], self.state["rounds"][0]["folder"])

    def test_rejects_incomplete_audit_and_changed_candidates(self):
        self.assertEqual(self.run_with([
            ("plan", plan(("answer", "development"))), ("solve", solution()),
            ("review", audit("pass", [("different", "pass")], comparison="first")),
        ]), 2)
        self.assertFalse(self.state["rounds"])
        self.assertEqual(self.run_with([
            ("review", audit("pass", [("answer", "pass")], comparison="first")),
            ("final", audit("pass", [("answer", "pass")])),
        ], resume=True), 0)
        accepted = self.state_file.parent / self.state["accepted"]["folder"] / "candidate" / "answer.md"
        accepted.write_text("An unreviewed change.", encoding="utf-8")
        self.assertEqual(self.run_with([], resume=True), 2)

    def test_rejects_artifact_paths_outside_candidate(self):
        self.assertEqual(self.run_with([
            ("plan", plan(("answer", "development"))), ("solve", solution(["../other.md"])),
        ]), 2)
        self.assertEqual(self.state["status"], "error")
        self.assertFalse(self.state["rounds"])

    def test_process_receives_utf8_stdin_and_times_out(self):
        log = self.workspace / "process.log"
        python = [sys.executable, "-c"]
        self.assertEqual(runner.run_codex(
            [*python, "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())"],
            self.workspace, "可复算", log, 5,
        ), 0)
        self.assertEqual(log.read_text(encoding="utf-8"), "可复算")
        with self.assertRaises(subprocess.TimeoutExpired):
            runner.run_codex([*python, "import time; time.sleep(30)"], self.workspace, "", log, 0.1)


if __name__ == "__main__":
    unittest.main()
