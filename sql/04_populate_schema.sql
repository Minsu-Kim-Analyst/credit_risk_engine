-- Relational load from locally validated staging; no borrower rows leave PostgreSQL.
-- Only resolved P I F / CHGOFF loans enter the fact table.
-- Keep approval-year available for descriptive vintage reporting.
INSERT INTO dim_banks (bank_name, bank_state)
SELECT DISTINCT Bank, BankState FROM staging_credit_data
WHERE Bank IS NOT NULL
ON CONFLICT (bank_name, bank_state) DO NOTHING;

INSERT INTO fact_credit_portfolio (
 loan_nr_chk, borrower_name, borrower_state, bank_id, sector_id,
 approval_fy, term_months, rev_line_cr_flag, disbursement_gross,
 sba_appv_amount, loan_status
)
SELECT s.LoanNr_ChkDgt, s.Name, s.State, b.bank_id, ds.sector_id,
       CASE WHEN TRIM(s.ApprovalFY) ~ '^[12][0-9]{3}$'
            THEN TRIM(s.ApprovalFY)::integer ELSE NULL END,
       s.Term, s.RevLineCr, s.DisbursementGross, s.SBA_Appv, s.MIS_Status
FROM staging_credit_data s
LEFT JOIN dim_banks b
 ON s.Bank = b.bank_name AND s.BankState IS NOT DISTINCT FROM b.bank_state
LEFT JOIN dim_sectors ds
 ON s.macro_sector_code = ds.naics_sector_code
WHERE s.MIS_Status IN ('P I F','CHGOFF')
ON CONFLICT (loan_nr_chk) DO NOTHING;

-- For a previously loaded warehouse where these columns were left empty,
-- run sql/08_backfill_vintage_bank.sql (never drop/rebuild the fact table).
