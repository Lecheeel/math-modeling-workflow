import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / ".agents/skills/math-modeling-paper/scripts"
sys.path.insert(0, str(SCRIPTS))
from audit_numbers import audit, observed_value


class AuditNumbersTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.manifest = self.root / "audit.json"
        self.document = self.root / "paper.txt"
        self.source = self.root / "results.csv"
        self.check = {
            "id": "relative-change", "source": "results.csv",
            "where": {"trial": "holdout"}, "column": "estimate", "document": "paper.txt",
            "excerpt": "Relative change was {value}%.", "decimals": 1, "scale": 100,
        }
        self.source.write_text("trial,estimate\ndevelopment,0.80\nholdout,-0.1254\n", encoding="utf-8")

    def run_audit(self):
        self.manifest.write_text(json.dumps({"checks": [self.check]}), encoding="utf-8")
        return audit(self.manifest)[0]

    def test_detects_and_repairs_claim_with_percentage_scale(self):
        self.document.write_text("Relative change was −11.5%.", encoding="utf-8")
        result = self.run_audit()
        self.assertEqual((result["status"], result["expected"], result["observed"]), ("mismatch", "-12.5", "-11.5"))
        self.document.write_text("Relative change was\n−12.5%.", encoding="utf-8")
        self.assertEqual(self.run_audit()["status"], "pass")
        self.source.write_text("trial,estimate\nholdout,-0.1195\n", encoding="utf-8")
        result = self.run_audit()
        self.assertEqual((result["status"], result["expected"]), ("mismatch", "-12.0"))

    def test_ambiguous_source_and_document_are_unverified(self):
        fragment = "Relative change was −12.5%."
        self.document.write_text(f"{fragment}\n{fragment}", encoding="utf-8")
        self.assertIn("manuscript excerpt, found 2", self.run_audit()["reason"])
        self.document.write_text(fragment, encoding="utf-8")
        self.source.write_text("trial,estimate\nholdout,-0.125\nholdout,-0.126\n", encoding="utf-8")
        result = self.run_audit()
        self.assertEqual(result["status"], "unverified")
        self.assertIn("source row, found 2", result["reason"])

    def test_excerpt_cannot_match_the_integer_prefix_of_a_decimal(self):
        with self.assertRaisesRegex(ValueError, "found 0"):
            observed_value("The coverage is 75.6", "The coverage is {value}.")
        self.assertEqual(str(observed_value("The coverage is 75.6.", "The coverage is {value}.")), "75.6")


if __name__ == "__main__":
    unittest.main()
