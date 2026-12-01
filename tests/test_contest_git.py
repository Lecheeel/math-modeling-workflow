import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SCRIPT = (
    Path(__file__).resolve().parents[1]
    / ".agents/skills/math-modeling-workflow/scripts/check_project_git.py"
)


@unittest.skipUnless(shutil.which("git"), "Git is required for repository checks")
class ContestGitTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.workspace = Path(temp.name)
        self.env = {
            key: value for key, value in os.environ.items()
            if not key.startswith("GIT_")
        }
        self.env.update(
            GIT_CONFIG_GLOBAL=str(self.workspace / "test.gitconfig"),
            GIT_CONFIG_NOSYSTEM="1",
        )
        self.toolkit = self.workspace / "工作流副本"
        self.toolkit.mkdir()
        for marker in (".agents/skills/math-modeling-workflow/SKILL.md", "harness/codex/run_loop.py"):
            path = self.toolkit / marker
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("Toolkit file.\n", encoding="utf-8")
        self.git(self.toolkit, "init", "--quiet")
        self.git(self.toolkit, "add", "--", ".agents", "harness")
        self.project = self.toolkit / "modeling-project-a"
        self.project.mkdir()

    def git(self, folder, *args):
        return subprocess.run(
            ["git", "-C", str(folder), *args],
            env=self.env, capture_output=True, encoding="utf-8", check=True,
        ).stdout.strip()

    def check(self, folder, *args):
        return subprocess.run(
            [sys.executable, "-X", "utf8", str(SCRIPT), str(folder), *args],
            env=self.env, capture_output=True, encoding="utf-8", check=False,
        )

    def test_nested_project_requires_its_own_git_root(self):
        parent_index = self.git(self.toolkit, "ls-files", "--stage")
        outcome = self.check(self.project)
        self.assertEqual(outcome.returncode, 1)
        self.assertIn("parent repository", outcome.stderr)

        self.git(self.project, "init", "--quiet")
        outcome = self.check(self.project)
        self.assertEqual(outcome.returncode, 0, outcome.stderr)
        (self.project / "answer.md").write_text("Contest result.\n", encoding="utf-8")
        self.git(self.project, "add", "--", "answer.md")
        self.git(self.project, "-c", "user.email=test@example.invalid", "-c", "user.name=Test",
                 "commit", "--quiet", "--no-gpg-sign", "-m", "Save the contest answer")
        self.assertEqual(self.git(self.project, "show", "HEAD:answer.md"), "Contest result.")
        self.assertEqual(self.git(self.toolkit, "ls-files", "--stage"), parent_index)

    def test_toolkit_root_is_rejected_even_with_a_fork_remote(self):
        self.git(self.toolkit, "remote", "add", "origin", "git@github.com:team/toolkit-fork.git")
        outcome = self.check(self.toolkit, "--remote", "origin", "--expected", "team/toolkit-fork")
        self.assertEqual(outcome.returncode, 1)
        self.assertIn("workflow toolkit", outcome.stderr)

    def test_all_push_urls_must_match_the_contest_repository(self):
        self.git(self.project, "init", "--quiet")
        self.git(self.project, "remote", "add", "origin", "https://github.com/team/fetch-only.git")
        self.git(self.project, "remote", "set-url", "--push", "origin", "git@github.com:Team/Problem-A.git")
        self.git(self.project, "remote", "set-url", "--add", "--push", "origin",
                 "ssh://git@ssh.github.com:443/team/problem-a.git")
        args = ("--remote", "origin", "--expected", "team/problem-a")
        outcome = self.check(self.project, *args)
        self.assertEqual(outcome.returncode, 0, outcome.stderr)
        self.assertIn("Verified GitHub push destination: team/problem-a", outcome.stdout)

        self.git(self.project, "remote", "set-url", "--add", "--push", "origin",
                 "https://dummy-marker@github.com/Lecheeel/math-modeling-workflow.git")
        outcome = self.check(self.project, *args)
        self.assertEqual(outcome.returncode, 1)
        self.assertIn("points to the workflow GitHub repository", outcome.stderr)
        self.assertNotIn("dummy-marker", outcome.stdout + outcome.stderr)

    def test_unrelated_push_destination_is_rejected(self):
        self.git(self.project, "init", "--quiet")
        self.git(self.project, "remote", "add", "origin", "https://github.com/team/another-contest.git")
        outcome = self.check(self.project, "--remote", "origin", "--expected", "team/problem-a")
        self.assertEqual(outcome.returncode, 1)
        self.assertIn("team/problem-a", outcome.stderr)


if __name__ == "__main__":
    unittest.main()
