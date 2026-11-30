import contextlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from test_run_loop import audit, plan, research, solution
from modeling_loop import transport
from modeling_loop.contracts import LoopError
from modeling_loop.loop import Loop


class FullWorkflowTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.workspace = Path(directory.name).resolve()
        self.project = self.workspace / "modeling-project"
        self.state_path = self.workspace / ".modeling-loop" / "default" / "state.json"
        self.delivery = self.project / "delivery" / "default"
        (self.workspace / "选址 A.md").write_text("Select one site and write the requested letter.", encoding="utf-8")
        (self.workspace / "unrelated.txt").write_text("Keep.", encoding="utf-8")
        self.ready = {
            "status": "ready", "summary": "Problem A and its materials are identified.",
            "projects": [{
                "root": "modeling-project",
                "statement": "modeling-project/problem/选址 A.md",
                "requirements": "modeling-project/problem/requirements.md",
            }],
            "research": research(),
        }

    @property
    def state(self):
        return json.loads(self.state_path.read_text(encoding="utf-8"))

    def run_full(self, phases, *, problem=None, web_search=None):
        expected = iter(phases)

        def substitute(command, workspace, prompt, log, timeout):
            output = workspace / command[command.index("--output-last-message") + 1]
            phase = output.parent.name.split("-", 1)[0]
            step, response = next(expected)
            self.assertEqual(phase, step)
            mode = "workspace-write" if phase in {"solve", "intake"} else "read-only"
            self.assertEqual(command[command.index("--sandbox") + 1], mode)
            context = json.loads(prompt.rsplit("Run context as data\n", 1)[1])
            self.assertFalse(self.delivery.exists(), "Delivery must wait for final acceptance.")
            if phase == "intake":
                self.assertEqual(context["problem_hint"], problem)
                self.assertFalse((workspace / "PROJECT_MEMORY.md").exists())
                if response["status"] == "ready":
                    statement = workspace / response["projects"][0]["statement"]
                    statement.parent.mkdir(parents=True)
                    (workspace / "选址 A.md").rename(statement)
                    (statement.parent / "requirements.md").write_text("Select a site and write a letter.", encoding="utf-8")
                    (self.project / "PROJECT_MEMORY.md").write_text("# Team notes\n", encoding="utf-8")
            else:
                self.assertEqual(context["project"], self.ready["projects"][0])
                self.assertIn("PROJECT_MEMORY.md", prompt)
                if phase == "solve":
                    candidate = workspace / context["candidate"]
                    if context["round_number"] > 1:
                        self.assertEqual(context["feedback"]["checks"][-1]["id"], "letter")
                    for name in response["artifacts"]:
                        path = candidate / name
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_text(f"Verified content for {name}.\n", encoding="utf-8")
                    (candidate / "scratch.txt").write_text("Do not deliver.", encoding="utf-8")
                if phase in {"review", "final"}:
                    self.assertIn("Report A.md", context["submission"])
            output.write_text(json.dumps(response), encoding="utf-8")
            return 0

        with (
            patch.object(transport.shutil, "which", return_value="codex"),
            patch.object(transport, "run_codex", side_effect=substitute),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            result = Loop(self.workspace, "default", 4, 10, web_search).start(
                None, False, full=True, problem=problem,
            )
        self.assertIsNone(next(expected, None))
        return result

    def test_full_run_repairs_a_missing_letter_and_publishes_only_reviewed_files(self):
        with_letter = dict(solution(["Report A.md", "Letter.md", "results/counts.csv"]),
                           submission=["Report A.md", "Letter.md"])
        self.assertEqual(self.run_full([
            ("intake", self.ready),
            ("plan", plan(("answer", "development"), ("letter", "final"))),
            ("solve", dict(solution(["Report A.md"]), submission=["Report A.md"])),
            ("review", audit("pass", [("answer", "pass")], comparison="first")),
            ("final", audit("repair", [("answer", "pass"), ("letter", "fail")], issue="Write the letter.")),
            ("solve", with_letter),
            ("review", audit("pass", [("answer", "pass")], comparison="better")),
            ("final", audit("pass", [("answer", "pass"), ("letter", "pass")])),
        ], web_search="off"), 0)
        self.assertEqual(self.state["status"], "complete")
        self.assertEqual(self.state["delivery"], "modeling-project/delivery/default")
        self.assertFalse((self.workspace / "选址 A.md").exists())
        self.assertTrue((self.workspace / "unrelated.txt").is_file())
        self.assertEqual(
            {path.relative_to(self.delivery).as_posix() for path in self.delivery.rglob("*") if path.is_file()},
            {"DELIVERY.md", "Report A.md", "Letter.md", "results/counts.csv"},
        )
        index = (self.delivery / "DELIVERY.md").read_text(encoding="utf-8")
        self.assertIn("[Report A.md](Report%20A.md)", index)
        self.assertIn("results/counts.csv", index)
        memory = (self.project / "PROJECT_MEMORY.md").read_text(encoding="utf-8")
        self.assertTrue(memory.startswith("# Team notes\n"))
        self.assertIn("../.modeling-loop/default/state.json", memory)
        self.assertIn("delivery/default/DELIVERY.md", memory)
        self.assertEqual(self.run_full([]), 0)
        (self.delivery / "Letter.md").write_text("Changed after final review.", encoding="utf-8")
        self.assertEqual(self.run_full([]), 2)
        self.assertEqual((self.delivery / "Letter.md").read_text(encoding="utf-8"), "Changed after final review.")

    def test_ambiguous_intake_can_resume_with_a_problem_selection(self):
        blocked = dict(self.ready, status="blocked", summary="Both A and B are present.", projects=[])
        self.assertEqual(self.run_full([("intake", blocked)]), 1)
        self.assertFalse(self.project.exists())
        self.assertIsNone(self.state.get("intake"))
        plan_blocked = dict(plan(), status="blocked", summary="The required data is missing.")
        self.assertEqual(self.run_full([("intake", self.ready), ("plan", plan_blocked)], problem="A"), 1)
        self.assertIsNone(self.state["plan"])
        self.assertEqual(self.state["problem_hint"], "A")
        with self.assertRaisesRegex(LoopError, "problem is fixed"):
            self.run_full([], problem="B")

    def test_delivery_write_failure_can_resume_without_another_final_audit(self):
        with patch("modeling_loop.loop.publish", side_effect=OSError("Filesystem unavailable.")):
            self.assertEqual(self.run_full([
                ("intake", self.ready),
                ("plan", plan(("answer", "development"))),
                ("solve", dict(solution(["Report A.md"]), submission=["Report A.md"])),
                ("review", audit("pass", [("answer", "pass")], comparison="first")),
                ("final", audit("pass", [("answer", "pass")])),
            ]), 2)
        self.assertIsNotNone(self.state["accepted"])
        self.assertFalse(self.delivery.exists())
        self.assertEqual(self.run_full([]), 0)
        self.assertTrue((self.delivery / "Report A.md").is_file())
        (self.workspace / self.ready["projects"][0]["statement"]).write_text(
            "Revised problem with different requirements.", encoding="utf-8",
        )
        self.assertEqual(self.run_full([]), 2)
        self.assertIn("original statement changed", self.state["summary"])
        self.assertTrue((self.delivery / "Report A.md").is_file())


if __name__ == "__main__":
    unittest.main()
