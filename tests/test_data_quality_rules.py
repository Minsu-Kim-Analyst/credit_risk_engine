import sys
import unittest
from pathlib import Path
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from data_quality_rules import classify_portfolio
class RulesTests(unittest.TestCase):
 def _frame(self):
  return pd.DataFrame([
    dict(LoanNr_ChkDgt='A',BankState='ON',NAICS=0,RevLineCr='0',SBA_Appv='$80',GrAppv='$100',DisbursementGross='$50'),
    dict(LoanNr_ChkDgt=None,BankState='ON',NAICS=541511,RevLineCr='N',SBA_Appv='$80',GrAppv='$100',DisbursementGross='$100'),
    dict(LoanNr_ChkDgt='C',BankState='ON',NAICS=541511,RevLineCr='Y',SBA_Appv='$120',GrAppv='$100',DisbursementGross='$100'),
    dict(LoanNr_ChkDgt='D',BankState='ON',NAICS=541511,RevLineCr='Y',SBA_Appv='$60',GrAppv='$100',DisbursementGross='-$100'),
  ])
 def test_review_only_vs_quarantine(self):
  clean,bad,stats=classify_portfolio(self._frame())
  self.assertEqual(len(clean),1)
  self.assertEqual(len(bad),3)
  self.assertEqual(stats['review_flags_nonexclusive']['unrecognized_or_missing_revolving_credit_code'],1)
  self.assertEqual(stats['review_flags_nonexclusive']['sba_guarantee_exceeds_amount_disbursed_review_only'],3)
  self.assertEqual(clean.iloc[0]['macro_sector_code'],'00')
  self.assertEqual(set(bad['error_reason_code']),{'ERR_MISSING_LOAN_ID','ERR_GUARANTEE_EXCEEDS_APPROVAL','ERR_NEGATIVE_AMOUNT'})
 def test_no_raw_identifiers_in_aggregate(self):
  _,_,stats=classify_portfolio(self._frame())
  self.assertNotIn('LoanNr_ChkDgt',str(stats))
 def test_requires_columns(self):
  with self.assertRaisesRegex(ValueError,'required source columns'):
   classify_portfolio(pd.DataFrame({'x':[1]}))
if __name__=='__main__':unittest.main()
