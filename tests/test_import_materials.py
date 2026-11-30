import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SCRIPT = (
    Path(__file__).resolve().parents[1]
    / ".agents/skills/math-modeling-workflow/scripts/import_materials.py"
)


class ImportMaterialsTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.workspace = Path(temp.name)
        self.project = self.workspace / "modeling-project"
        self.plan = self.workspace / "import-plan.json"

    def material(self, name, content):
        path = self.workspace / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def run_import(self, mappings, *, apply=False):
        self.plan.write_text(json.dumps(mappings), encoding="utf-8")
        args = [
            sys.executable, "-X", "utf8", str(SCRIPT),
            "--workspace", str(self.workspace), "--project", self.project.name, "--plan", str(self.plan),
        ]
        if apply:
            args.append("--apply")
        return subprocess.run(args, capture_output=True, encoding="utf-8", check=False)

    def statuses(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        return [json.loads(line)["status"] for line in result.stdout.splitlines()]

    def test_preview_apply_and_repeat_with_copied_toolkit(self):
        original = self.material("题名 A.md", "# 优化题 A\r\n".encode("utf-8"))
        input_file = self.material("原始附件/需求.csv", b"id,demand\r\n1,30\r\n")
        example = self.material("toolkit/examples/sample.pdf", b"unrelated")
        uncertain = self.material("extra.csv", b"identity unknown")
        layout = [
            {"source": "题名 A.md", "target": "problem/题名 A.md", "action": "move"},
            {"source": "原始附件/需求.csv", "target": "data/raw/原始附件/需求.csv", "action": "copy"},
        ]

        self.assertEqual(self.statuses(self.run_import(layout)), ["move", "copy"])
        self.assertFalse(self.project.exists())
        self.assertEqual(self.statuses(self.run_import(layout, apply=True)), ["moved", "copied"])
        self.assertFalse(original.exists())
        self.assertEqual((self.project / "problem/题名 A.md").read_bytes(), "# 优化题 A\r\n".encode("utf-8"))
        self.assertEqual((self.project / "data/raw/原始附件/需求.csv").read_bytes(), input_file.read_bytes())
        self.assertEqual(self.statuses(self.run_import(layout, apply=True)), ["target_only", "same_content"])
        self.assertEqual(example.read_bytes(), b"unrelated")
        self.assertEqual(uncertain.read_bytes(), b"identity unknown")

    def test_different_content_collision_stops_before_any_move(self):
        good = self.material("statement.md", b"Problem A")
        incoming = self.material("new/data.csv", b"new input")
        existing = self.material("modeling-project/data/raw/data.csv", b"previous input")
        layout = [
            {"source": "statement.md", "target": "problem/statement.md", "action": "move"},
            {"source": "new/data.csv", "target": "data/raw/data.csv", "action": "move"},
        ]
        result = self.run_import(layout, apply=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("different content", result.stderr)
        self.assertTrue(good.exists())
        self.assertFalse((self.project / "problem/statement.md").exists())
        self.assertEqual(incoming.read_bytes(), b"new input")
        self.assertEqual(existing.read_bytes(), b"previous input")

    def test_paths_cannot_escape_or_move_workflow_metadata(self):
        self.material(".agents/skills/math-modeling-workflow/SKILL.md", b"entry")
        self.material("harness/codex/run_loop.py", b"runner")
        self.material("docs/first-use.md", b"tutorial")
        self.material("PROJECT_MEMORY.md", b"manual memory")
        self.material("statement.md", b"Problem A")
        sources_and_targets = (
            ("../outside.md", "problem/outside.md"),
            ("statement.md", r"..\outside.md"),
            ("docs/first-use.md", "problem/first-use.md"),
            ("PROJECT_MEMORY.md", "problem/memory.md"),
            ("statement.md", ".agents/skills/statement.md"),
        )
        for source, target in sources_and_targets:
            with self.subTest(source=source, target=target):
                result = self.run_import([{"source": source, "target": target, "action": "move"}], apply=True)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(self.project.exists())

    def test_identical_target_keeps_an_existing_source(self):
        source = self.material("original.csv", b"id,score\n1,2\n")
        self.material("modeling-project/data/raw/original.csv", source.read_bytes())
        layout = [{"source": "original.csv", "target": "data/raw/original.csv", "action": "move"}]
        self.assertEqual(self.statuses(self.run_import(layout, apply=True)), ["same_content"])
        self.assertTrue(source.exists())


if __name__ == "__main__":
    unittest.main()
