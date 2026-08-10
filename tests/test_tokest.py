import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import tokest
from cli import main


class HeuristicTest(unittest.TestCase):
    def test_empty_text_returns_zero(self):
        self.assertEqual(tokest.HEURISTICS["heuristic-v1"].estimate(""), 0)

    def test_whitespace_only_returns_zero(self):
        self.assertEqual(tokest.HEURISTICS["heuristic-v1"].estimate("   \n\t"), 0)

    def test_short_text_returns_at_least_one(self):
        self.assertGreaterEqual(tokest.HEURISTICS["heuristic-v1"].estimate("hi"), 1)

    def test_longer_text_estimates_more(self):
        heuristic = tokest.HEURISTICS["heuristic-v1"]
        short = heuristic.estimate("one two")
        long = heuristic.estimate("one two three four five six seven eight")
        self.assertLess(short, long)

    def test_code_heuristic_differs_from_default(self):
        text = "def add(a, b):\n    return a + b\n"
        tight = tokest.HEURISTICS["code-tight"].estimate(text)
        default = tokest.HEURISTICS["heuristic-v1"].estimate(text)
        self.assertNotEqual(tight, default)


class RegistryTest(unittest.TestCase):
    def test_resolve_known_model(self):
        self.assertEqual(tokest.resolve_heuristic("heuristic-v0").name, "heuristic-v0")

    def test_resolve_unknown_model_lists_choices(self):
        with self.assertRaises(KeyError) as ctx:
            tokest.resolve_heuristic("nope")
        self.assertIn("heuristic-v1", str(ctx.exception))


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "a.md").write_text("alpha beta gamma\n", encoding="utf-8")
        (self.root / "b.py").write_text("print('hi')\n", encoding="utf-8")
        (self.root / "skip.bin").write_text("binary-ish\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_suffix_filter_skips_other_files(self):
        report = tokest.build_report([self.root], "heuristic-v1")
        names = {Path(item.path).name for item in report.files}
        self.assertEqual(names, {"a.md", "b.py"})

    def test_totals_match_file_rows(self):
        report = tokest.build_report([self.root], "heuristic-v1")
        self.assertEqual(report.total_tokens, sum(item.tokens for item in report.files))

    def test_table_has_total_row(self):
        report = tokest.build_report([self.root], "heuristic-v1")
        self.assertIn("total", tokest.format_table(report))

    def test_json_payload_keeps_model_and_rows(self):
        report = tokest.build_report([self.root], "heuristic-v1")
        payload = json.loads(json.dumps(report.as_dict()))
        self.assertEqual(payload["model"], "heuristic-v1")
        self.assertEqual(len(payload["files"]), 2)

    def test_sqlite_rows_are_stored(self):
        report = tokest.build_report([self.root], "heuristic-v1")
        database = self.root / "run.db"
        tokest.write_sqlite(report, database)
        with sqlite3.connect(database) as connection:
            count = connection.execute("SELECT COUNT(*) FROM estimates").fetchone()[0]
        self.assertEqual(count, 2)


class CliTest(unittest.TestCase):
    def test_unknown_model_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(main([tmp, "--model", "missing"]), 2)

    def test_list_models_prints_names(self):
        self.assertEqual(main(["--list-models"]), 0)


if __name__ == "__main__":
    unittest.main()
