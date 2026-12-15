import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import gatekeeper

class IntegrationTests(unittest.TestCase):
 def test_real_gatekeeper_rules_and_report(self):
  with tempfile.TemporaryDirectory() as tmp:
   base=Path(tmp)
   raw=base/'data/raw/SBAnational.csv'
   raw.parent.mkdir(parents=True)
   rows=[
      dict(LoanNr_ChkDgt='GOOD',BankState='ON',NAICS=0,RevLineCr='0',SBA_Appv='$80',GrAppv='$100',DisbursementGross='$50'),
      dict(LoanNr_ChkDgt='',BankState='ON',NAICS=54,RevLineCr='N',SBA_Appv='$80',GrAppv='$100',DisbursementGross='$100'),
      dict(LoanNr_ChkDgt='BAD2',BankState='ON',NAICS=54,RevLineCr='Y',SBA_Appv='$120',GrAppv='$100',DisbursementGross='$100'),
      dict(LoanNr_ChkDgt='BAD3',BankState='ON',NAICS=54,RevLineCr='Y',SBA_Appv='$40',GrAppv='$100',DisbursementGross='-$20')]
   with raw.open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
   with patch.object(gatekeeper,'RAW_DATA_PATH',raw),patch.object(gatekeeper,'CLEAN_DATA_PATH',base/'clean.csv'),patch.object(gatekeeper,'QUARANTINE_PATH',base/'quarantine.csv'),patch.object(gatekeeper,'QUARANTINE_REPORT_DIR',base/'reports'):
    summary=gatekeeper.run_gatekeeper()
   self.assertEqual(summary['accepted_records'],1)
   self.assertEqual(summary['quarantined_records'],3)
   out=json.loads((base/'reports/quarantine_reason_summary.json').read_text())
   self.assertEqual(out['quarantine_records_reviewed'],3)
   with (base/'clean.csv').open(newline='', encoding='utf-8') as handle:
    self.assertEqual(len(list(csv.DictReader(handle))),1)
   self.assertNotIn('GOOD',(base/'reports/source_quality_review_summary.json').read_text())

if __name__=='__main__':unittest.main()
