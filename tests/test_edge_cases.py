import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import tokest
from cli import main


class EmptyInputTest(unittest.TestCase):
    def test_empty_file_contributes_zero_tokens(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "empty.md"
            path.write_text("", encoding="utf-8")
            report = tokest.build_report([path], "heuristic-v1")
        self.assertEqual(report.total_tokens, 0)
        self.assertEqual(report.files[0].chars, 0)

    def test_whitespace_file_contributes_zero_tokens(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "blank.txt"
            path.write_text("   \n\t\n", encoding="utf-8")
            report = tokest.build_report([path], "heuristic-v1")
        self.assertEqual(report.total_tokens, 0)

    def test_unknown_model_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(main([tmp, "--model", "not-a-model"]), 2)


if __name__ == "__main__":
    unittest.main()
