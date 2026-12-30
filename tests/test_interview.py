import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "synthetic-consumer-research" / "scripts" / "interview.py"


class InterviewMissingScoredTest(unittest.TestCase):
    def run_interview(self, results):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(results)],
            capture_output=True,
            text=True,
        )

    def test_missing_scored_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_interview(tmp)
        self.assertEqual(result.returncode, 1)
        self.assertIn("No scored.jsonl found", result.stderr)
        self.assertIn("Run ssr.py first", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_empty_scored_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "scored.jsonl").write_text("\n  \n")
            result = self.run_interview(tmp)
        self.assertEqual(result.returncode, 1)
        self.assertIn("scored.jsonl", result.stderr)
        self.assertIn("is empty", result.stderr)
        self.assertIn("Run ssr.py first", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_counts_below_one(self):
        for flag, value in (("--answers", "0"), ("--questions", "-2")):
            with self.subTest(flag=flag):
                result = subprocess.run(
                    [sys.executable, str(SCRIPT), "missing-folder", flag, value],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn(f"{flag} must be at least 1", result.stderr)
                self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
