import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from repo_signal import analyze, read_history


class HistoryTest(unittest.TestCase):
    def test_real_repository_and_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)

            def git(*args):
                subprocess.run(["git", "-C", directory, *args], check=True, capture_output=True)

            git("init", "-q")
            git("config", "user.name", "Fixture")
            git("config", "user.email", "fixture@example.test")
            git("config", "commit.gpgsign", "false")
            for number in range(2):
                for name in ("app.py", "name with spaces.txt"):
                    (repo / name).write_text("hello\n" * (number + 1), encoding="utf-8")
                git("add", ".")
                git("commit", "-qm", f"Change {number}")

            commits = read_history(repo, "7 days ago")
            self.assertEqual(len(commits), 2)
            report = analyze(commits, 10, 50)
            self.assertEqual(report["hotspots"][0]["changed_lines"], 2)
            self.assertEqual(report["co_changes"], [{
                "files": ["app.py", "name with spaces.txt"], "commits": 2, "jaccard": 1.0,
            }])
            script = Path(__file__).resolve().parents[1] / "repo_signal.py"
            result = subprocess.check_output([sys.executable, script, directory, "--format", "json"])
            self.assertEqual(json.loads(result), report)

    def test_large_commits_still_count_toward_hotspots(self):
        changes = [("a", 1, 0), ("b", 0, 0)]
        report = analyze([("one", changes), ("two", changes)], 10, 1)
        self.assertEqual(report["commits_excluded_from_pairing"], 2)
        self.assertEqual(report["hotspots"][0]["commits"], 2)
        self.assertEqual(report["co_changes"], [])
