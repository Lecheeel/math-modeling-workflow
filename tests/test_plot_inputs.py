import csv
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / ".agents" / "skills" / "math-modeling-figures" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from plot_inputs import decision, forecast, observations, paired, read_rows


class PlotInputTests(unittest.TestCase):
    def test_utf8_input_hash_and_matching(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.csv"
            contents = "id,baseline,candidate\n甲,1,2\n乙,5,4\n".encode("utf-8-sig")
            path.write_bytes(contents)
            rows, digest = read_rows(path, "id", ("baseline", "candidate"))
        self.assertEqual(digest, sha256(contents).hexdigest())
        self.assertEqual([row["id"] for row in rows], ["甲", "乙"])
        self.assertEqual(paired(rows)["mean_difference"], 0)
        self.assertEqual([row["difference"] for row in rows], [1, -1])
        with self.assertRaisesRegex(ValueError, "distinct id"):
            paired([rows[0], dict(rows[0])])

    def test_csv_rejects_incomplete_or_nonfinite_data(self):
        bad_rows = ("a,1\n", "a,1,2,3\n", "a,1,inf\n")
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.csv"
            for row in bad_rows:
                with self.subTest(row=row):
                    path.write_text(f"id,baseline,candidate\n{row}", encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, "line 2"):
                        read_rows(path, "id", ("baseline", "candidate"))
            path.write_text('id,baseline,candidate\na,1,"2\n', encoding="utf-8")
            with self.assertRaises(csv.Error):
                read_rows(path, "id", ("baseline", "candidate"))

    def test_observations_preserve_empty_groups_and_measured_zero(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "raw.csv"
            path.write_text("group,level\nA,NA\nA,\nB,0\nB,12.5\nB, NA \n", encoding="utf-8")
            rows, _ = read_rows(path, "group", ("level",), missing={"", "NA"})
        records, summary = observations(rows, "group", "level")
        self.assertEqual([row["source_record"] for row in records], [1, 2, 3, 4, 5])
        self.assertEqual([row["value"] for row in records], [None, None, 0, 12.5, None])
        self.assertEqual(summary["groups"], {
            "A": {"observed": 0, "missing": 2, "total": 2},
            "B": {"observed": 2, "missing": 1, "total": 3},
        })

    def test_observations_require_at_least_one_measurement(self):
        with self.assertRaisesRegex(ValueError, "no observed numerical values"):
            observations([{"group": "A", "level": None}], "group", "level")

    def test_forecast_equal_mae_and_inclusive_cutoff(self):
        rows = [
            {"id": "11", "observed": 60, "baseline": 56, "candidate": 60},
            {"id": "12", "observed": 44, "baseline": 58, "candidate": 62},
        ]
        result = forecast(rows, 60)
        self.assertEqual(result["baseline"], {"mae": 9, "misses": 1, "false_alarms": 0})
        self.assertEqual(result["candidate"], {"mae": 9, "misses": 0, "false_alarms": 1})
        self.assertEqual(result["observed_alerts"], 1)
        self.assertEqual([row["candidate_residual"] for row in rows], [0, 18])

    def test_decision_distinguishes_tie_from_switch_bracket(self):
        rows = [
            {"parameter": x, "option": option, "value": value}
            for x, values in enumerate(((1, 2), (2, 2), (2, 1), (1, 2)))
            for option, value in zip(("A", "B"), values)
        ]
        result = decision(rows, "min")
        self.assertEqual(result["ties_on_grid"], [1])
        self.assertEqual(result["disjoint_winner_brackets"], [[2, 3]])
        self.assertEqual([row["best_on_grid"] for row in rows], [True, False, True, True, False, True, True, False])
        with self.assertRaisesRegex(ValueError, "same two or more feasible options"):
            decision(rows[:-1], "min")


if __name__ == "__main__":
    unittest.main()
