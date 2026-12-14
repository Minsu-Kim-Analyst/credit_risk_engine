"""Synthetic-only regression tests for quarantine reporting."""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from quarantine_audit import audit_csv, export_report, parse_reason_codes, summarize_rows


class ParseReasonsTests(unittest.TestCase):
    def test_multiple_formats(self):
        self.assertEqual(parse_reason_codes('["MISSING_ID", "BAD_AMOUNT"]'), ["MISSING_ID", "BAD_AMOUNT"])
        self.assertEqual(parse_reason_codes('MISSING_ID;BAD_AMOUNT'), ["MISSING_ID", "BAD_AMOUNT"])
        self.assertEqual(parse_reason_codes('MISSING_ID|BAD_AMOUNT'), ["MISSING_ID", "BAD_AMOUNT"])

    def test_no_reason_and_duplicate_code(self):
        self.assertEqual(parse_reason_codes(None), [])
        self.assertEqual(parse_reason_codes('  '), [])
        self.assertEqual(parse_reason_codes('MISSING_ID;MISSING_ID'), ["MISSING_ID"])


class SummaryTests(unittest.TestCase):
    def test_aggregate_counts_without_record_level_data(self):
        rows = [
            {"loan_id": "TEST-001", "error_reason_codes": '["BAD_AMOUNT", "MISSING_ID"]'},
            {"loan_id": "TEST-002", "error_reason_codes": "BAD_AMOUNT"},
            {"loan_id": "TEST-003", "error_reason_codes": ""},
        ]
        result = summarize_rows(rows, "error_reason_codes")
        self.assertEqual(result["quarantine_records_reviewed"], 3)
        self.assertEqual(result["records_with_reason"], 2)
        self.assertEqual(result["records_missing_reason"], 1)
        self.assertEqual(result["reason_counts"], {"BAD_AMOUNT": 2, "MISSING_ID": 1})
        self.assertNotIn("TEST-001", json.dumps(result))

    def test_auto_detect_csv_and_export(self):
        with tempfile.TemporaryDirectory() as dirname:
            directory = Path(dirname)
            input_file = directory / "synthetic_quarantine.csv"
            with input_file.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=["loan_id", "error_reason_code"])
                writer.writeheader()
                writer.writerow({"loan_id": "SYNTHETIC-1", "error_reason_code": "MISSING_ID"})
                writer.writerow({"loan_id": "SYNTHETIC-2", "error_reason_code": "BAD_AMOUNT"})
            result = audit_csv(input_file)
            self.assertEqual(result["reason_column"], "error_reason_code")
            json_file, csv_file = export_report(result, directory / "reports")
            self.assertTrue(json_file.is_file())
            self.assertTrue(csv_file.is_file())
            self.assertNotIn("SYNTHETIC-1", json_file.read_text() + csv_file.read_text())

    def test_missing_reason_column_is_explicit_error(self):
        with tempfile.TemporaryDirectory() as dirname:
            input_file = Path(dirname) / "bad.csv"
            input_file.write_text("loan_id,amount\nX,50\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "No supported reason column"):
                audit_csv(input_file)

    def test_empty_csv_fails_cleanly(self):
        with tempfile.TemporaryDirectory() as dirname:
            input_file = Path(dirname) / "empty.csv"
            input_file.write_text("", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "header row"):
                audit_csv(input_file)


if __name__ == "__main__":
    unittest.main()
