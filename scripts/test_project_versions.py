from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import check_skill_version as checker
from skill_store import read_lock


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts/verymath.py"
METHOD = "math-reference-manager"
BIB = "skills/math-reference-manager/examples/boyd.bib"
COMMAND = f"python skills/math-reference-manager/scripts/audit.py {BIB} --cite boyd2011admm"


class ProjectVersionTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / ".verification"
        scratch.mkdir(exist_ok=True)
        directory = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.project = self.root / "research"
        self.project.mkdir()
        self.cache = self.root / "cache"
        self.repo = self.root / "source"
        self.repo.mkdir()
        self.sha = checker.resolve_commit(ROOT, "HEAD")
        checker.git(self.repo, "init", "-q")
        checker.git(self.repo, "fetch", "--quiet", "--no-tags", str(ROOT), self.sha)
        checker.git(self.repo, "switch", "--detach", self.sha)

    def run_cli(self, action, *args, cache=None, project=None, check=True):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        result = subprocess.run([sys.executable, CLI, action, "--project", project or self.project,
                                 "--cache", cache or self.cache, *args], check=False,
                                capture_output=True, text=True, env=env)
        if not check:
            return result
        self.assertEqual(0, result.returncode, result.stderr)
        return json.loads(result.stdout)

    def stage(self, name=METHOD, project=None, ref="HEAD"):
        choice = self.run_cli("plan", "--repo", self.repo, "--ref", ref, "--allow-preview",
                              "--skill", name, project=project)
        path = choice["plan"]
        self.run_cli("stage", "--plan", path, "--repo", self.repo, project=project)
        return path

    def test_atomic_adoption_and_historical_task(self):
        path = self.stage()
        check = ("--plan", path, "--check", METHOD, COMMAND)
        self.run_cli("test", *check)
        applied = self.run_cli("apply", "--plan", path, "--approve")
        task = self.run_cli("start", "--task", "bibliography")
        self.assertEqual(applied["revision"], task["revision"])
        self.assertEqual(self.sha, read_lock(self.project)["packages"][METHOD]["commit"])
        saved = (self.project / "verymath.lock.json").read_text(encoding="utf-8")
        self.assertNotIn(str(self.root), saved)
        second = self.stage("math-glossary")
        self.run_cli("test", "--plan", second, "--check", "math-glossary",
                     "python scripts/check_skill_version.py --validate")
        updated = self.run_cli("apply", "--plan", second, "--approve")
        self.assertEqual(updated["parent"], task["revision"])
        own = self.run_cli("status", "--task", "bibliography")
        self.assertEqual(own["entries"], applied["entries"])
        self.assertNotIn("math-glossary", own["entries"])
        self.assertIn("math-glossary", updated["entries"])
        self.assertNotEqual(0, self.run_cli("apply", "--plan", path, "--approve", check=False).returncode)
        restored = self.run_cli("restore", "--task", "bibliography", "--repo", self.repo,
                                cache=self.root / "empty-cache")
        self.assertEqual(own["revision"], restored["revision"])
        self.assertEqual(Path(own["entries"][METHOD]).read_bytes(), Path(restored["entries"][METHOD]).read_bytes())
        self.assertFalse(Path(restored["entries"][METHOD]).stat().st_mode & 0o222)

    def test_failed_recheck_cannot_reuse_prior_pass(self):
        path = self.stage()
        self.run_cli("test", "--plan", path, "--check", METHOD, COMMAND)
        # 原始文献表重复输入时产生真实键冲突，检查必须失败。
        conflict = self.run_cli("test", "--plan", path, "--check", METHOD,
                                f"python skills/math-reference-manager/scripts/audit.py {BIB} {BIB}", check=False)
        self.assertNotEqual(0, conflict.returncode)
        self.assertIn("duplicate_keys", conflict.stderr)
        self.assertNotEqual(0, self.run_cli("apply", "--plan", path, "--approve", check=False).returncode)
        self.assertFalse((self.project / "verymath.lock.json").exists())

    def test_concurrent_writers_preserve_one_revision(self):
        first, second = self.stage(), self.stage("math-glossary")
        self.run_cli("test", "--plan", first, "--check", METHOD, COMMAND)
        self.run_cli("test", "--plan", second, "--check", "math-glossary",
                     "python scripts/check_skill_version.py --validate")
        with ThreadPoolExecutor(max_workers=2) as workers:
            calls = [workers.submit(self.run_cli, "apply", "--plan", path, "--approve", check=False)
                     for path in [first, second]]
            results = [future.result() for future in calls]
        self.assertEqual([0, 1], sorted(r.returncode for r in results))
        winner, = [json.loads(r.stdout) for r in results if r.returncode == 0]
        self.assertEqual(winner["revision"], read_lock(self.project)["revision"])
        self.assertIsNone(winner["parent"])

    def test_no_trial_does_not_change_selection(self):
        path = self.stage()
        self.assertNotEqual(0, self.run_cli("apply", "--plan", path, "--approve", check=False).returncode)
        self.assertFalse((self.project / "verymath.lock.json").exists())
        self.run_cli("test", "--plan", path)
        self.assertNotEqual(0, self.run_cli("apply", "--plan", path, "--approve", check=False).returncode)
        self.assertFalse((self.project / "verymath.lock.json").exists())


if __name__ == "__main__":
    unittest.main()
