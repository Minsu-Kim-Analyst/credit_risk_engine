"""Static regressions for warehouse sources and controlled migration semantics."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class WarehouseSqlTests(unittest.TestCase):
    def test_new_fact_load_includes_approval_year(self):
        script = (ROOT / "sql/04_populate_schema.sql").read_text()
        self.assertIn("approval_fy, term_months", script)
        self.assertIn("IS NOT DISTINCT FROM", script)
        self.assertIn("WHERE s.MIS_Status IN ('P I F','CHGOFF')", script)

    def test_backfill_preserves_existing_rows(self):
        script = (ROOT / "sql/08_backfill_vintage_bank.sql").read_text().upper()
        self.assertIn("UPDATE FACT_CREDIT_PORTFOLIO", script)
        self.assertIn("COMMIT;", script)
        self.assertNotIn("TRUNCATE ", script)
        self.assertNotIn("DROP TABLE", script)
        self.assertNotIn("DELETE FROM", script)

    def test_reconciliation_keeps_missing_keys_visible(self):
        script = (ROOT / "sql/09_warehouse_checks.sql").read_text()
        self.assertIn("unmatched_bank_key", script)
        self.assertIn("missing_approval_year", script)
        self.assertIn("excluded_status_rows", script)


if __name__ == "__main__":
    unittest.main()
