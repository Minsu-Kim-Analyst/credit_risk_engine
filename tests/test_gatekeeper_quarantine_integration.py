"""Run the real gatekeeper and audit code together on small synthetic-only inputs."""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import gatekeeper


class GatekeeperQuarantineIntegrationTests(unittest.TestCase):
    def test_exported_reason_report_matches_actual_gatekeeper_rejections(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = root / 'data/raw/SBAnational.csv'
            raw.parent.mkdir(parents=True)
            records = [
                dict(LoanNr_ChkDgt='SYN-OK', BankState='ON', NAICS=541511, RevLineCr='Y', SBA_Appv='$80', DisbursementGross='$100'),
                dict(LoanNr_ChkDgt='SYN-MISSING', BankState='', NAICS=541511, RevLineCr='Y', SBA_Appv='$80', DisbursementGross='$100'),
                dict(LoanNr_ChkDgt='SYN-REV', BankState='ON', NAICS=541511, RevLineCr='Z', SBA_Appv='$80', DisbursementGross='$100'),
                dict(LoanNr_ChkDgt='SYN-LOGIC', BankState='ON', NAICS=541511, RevLineCr='N', SBA_Appv='$120', DisbursementGross='$100'),
            ]
            with raw.open('w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=list(records[0]))
                writer.writeheader()
                writer.writerows(records)
            with patch.object(gatekeeper, 'RAW_DATA_PATH', raw), \
                 patch.object(gatekeeper, 'QUARANTINE_PATH', root / 'data/quarantine/quarantined_records.csv'), \
                 patch.object(gatekeeper, 'CLEAN_DATA_PATH', root / 'data/clean_credit_portfolio.csv'), \
                 patch.object(gatekeeper, 'QUARANTINE_REPORT_DIR', root / 'reports/quarantine'):
                gatekeeper.run_gatekeeper()
            summary_path = root / 'reports/quarantine/quarantine_reason_summary.json'
            counts_path = root / 'reports/quarantine/quarantine_reason_counts.csv'
            self.assertTrue(counts_path.is_file())
            summary = json.loads(summary_path.read_text(encoding='utf-8'))
            self.assertEqual(summary['quarantine_records_reviewed'], 3)
            self.assertEqual(summary['records_with_reason'], 3)
            self.assertEqual(summary['reason_counts'], {
                'ERR_APPV_EXCEEDS_GROSS': 1,
                'ERR_CORRUPT_REVFLAG': 1,
                'ERR_MISSING_CRITICAL_MARKERS': 1,
            })
            self.assertNotIn('SYN-', summary_path.read_text()+counts_path.read_text())
            with (root / 'data/clean_credit_portfolio.csv').open(newline='', encoding='utf-8') as f:
                self.assertEqual(sum(1 for _ in csv.DictReader(f)), 1)

if __name__ == '__main__':
    unittest.main()
