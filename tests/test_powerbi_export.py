"""Static controls for privacy-safe Power BI SQL exports."""
import unittest
import csv
import importlib.util
import tempfile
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

    def test_csv_records_returns_actual_data_row_count(self):
        spec = importlib.util.spec_from_file_location(
            "export_powerbi_warehouse", ROOT / "scripts/export_powerbi_warehouse.py"
        )
        exporter = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(exporter)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "metrics.csv"
            rows = [{"metric": "one", "value": 1}, {"metric": "two", "value": 2}]
            self.assertEqual(exporter.csv_records(path, rows, ["metric", "value"]), 2)
            with path.open(newline="", encoding="utf-8") as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 2)
        source = (ROOT / "scripts/export_powerbi_warehouse.py").read_text()
        self.assertIn('outputs["ReviewFlags"] = csv_records', source)
        self.assertIn('outputs["ModelMetrics"] = csv_records', source)

if __name__ == "__main__":
    unittest.main()
