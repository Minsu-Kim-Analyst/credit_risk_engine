-- Non-destructive backfill on the verified, already-loaded revised local warehouse.
-- First connect explicitly to credit_risk_db_revised, never to the original DB.
-- No source/fact rows are deleted or reclassified.
BEGIN;
DO $$
BEGIN
 IF to_regclass('public.staging_credit_data') IS NULL
 OR to_regclass('public.fact_credit_portfolio') IS NULL
 OR to_regclass('public.dim_banks') IS NULL THEN
  RAISE EXCEPTION 'Missing staging, fact or bank table; aborting without changes';
 END IF;
END $$;

-- If an ID has contradictory approval-year source values, leave it null for review
-- instead of silently selecting an arbitrary year.
WITH years AS (
 SELECT LoanNr_ChkDgt,
        MIN(CASE WHEN TRIM(ApprovalFY) ~ '^[12][0-9]{3}$'
                 THEN TRIM(ApprovalFY)::integer END) AS minimum_year,
        MAX(CASE WHEN TRIM(ApprovalFY) ~ '^[12][0-9]{3}$'
                 THEN TRIM(ApprovalFY)::integer END) AS maximum_year
 FROM staging_credit_data
 WHERE MIS_Status IN ('P I F','CHGOFF')
 GROUP BY LoanNr_ChkDgt
)
UPDATE fact_credit_portfolio f
SET approval_fy = y.minimum_year
FROM years y
WHERE f.loan_nr_chk = y.LoanNr_ChkDgt
  AND y.minimum_year = y.maximum_year
  AND f.approval_fy IS DISTINCT FROM y.minimum_year;

-- An unknown bank state must not make an otherwise identifiable dimension
-- row unjoinable: NULL bank-state matches NULL bank-state, but only when there
-- is exactly one candidate bank_id. Ambiguous/missing banks remain NULL.
WITH bank_matches AS (
 SELECT s.LoanNr_ChkDgt,
        MIN(b.bank_id) AS matched_bank_id,
        COUNT(DISTINCT b.bank_id) AS n_candidates
 FROM staging_credit_data s
 LEFT JOIN dim_banks b ON s.Bank = b.bank_name
                      AND s.BankState IS NOT DISTINCT FROM b.bank_state
 WHERE s.MIS_Status IN ('P I F','CHGOFF')
 GROUP BY s.LoanNr_ChkDgt
)
UPDATE fact_credit_portfolio f
SET bank_id = m.matched_bank_id
FROM bank_matches m
WHERE f.loan_nr_chk = m.LoanNr_ChkDgt
  AND f.bank_id IS NULL
  AND m.n_candidates = 1;

COMMIT;
-- Run sql/09_warehouse_checks.sql afterward; do not infer exact counts.
