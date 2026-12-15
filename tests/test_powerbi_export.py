"""Static controls for privacy-safe Power BI SQL exports."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PowerBIExporterTests(unittest.TestCase):
    def test_queries_are_grouped_and_not_row_level(self):
        source = (ROOT / "scripts/export_powerbi_warehouse.py").read_text()
        self.assertIn("GROUP BY", source)
        self.assertIn("approval_fy IS NULL", source)
        self.assertIn("status_exclusions", source)
        self.assertIn("Refusing non-revised database", source)
        self.assertIn('loan IDs or record-level', source)

    def test_live_export_requires_warehouse_backfill(self):
        source = (ROOT / "scripts/export_powerbi_warehouse.py").read_text()
        self.assertIn('Approval years are all null', source)
        self.assertIn('Staging / fact / excluded status totals do not reconcile', source)

if __name__ == "__main__":
    unittest.main()
