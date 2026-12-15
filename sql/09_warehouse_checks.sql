-- Read-only reconciliation after local rebuild/backfill.
-- Staging and fact denominators intentionally differ: unresolved statuses excluded.
SELECT (SELECT COUNT(*) FROM staging_credit_data) AS staging_rows,
       (SELECT COUNT(*) FROM fact_credit_portfolio) AS resolved_fact_rows,
       (SELECT COUNT(*) FROM staging_credit_data
        WHERE MIS_Status IS NULL OR MIS_Status NOT IN ('P I F','CHGOFF'))
          AS excluded_status_rows,
       (SELECT COUNT(*) FROM dim_banks) AS bank_dimension_rows,
       (SELECT COUNT(*) FROM dim_sectors) AS sector_dimension_rows;

SELECT COUNT(*) AS fact_rows,
       COUNT(*) FILTER (WHERE approval_fy IS NULL) AS missing_approval_year,
       COUNT(*) FILTER (WHERE bank_id IS NULL) AS unmatched_bank_key,
       COUNT(*) FILTER (WHERE sector_id IS NULL) AS unmatched_sector_key
FROM fact_credit_portfolio;

SELECT loan_status, COUNT(*) AS loans
FROM fact_credit_portfolio GROUP BY loan_status ORDER BY loans DESC;

SELECT CASE WHEN approval_fy IS NULL THEN 'Unknown'
            WHEN approval_fy BETWEEN 1989 AND 2006 THEN '1989–2006'
            WHEN approval_fy BETWEEN 2007 AND 2009 THEN '2007–2009'
            ELSE 'Other historical year' END AS cohort,
       COUNT(*) AS resolved_loans,
       COUNT(*) FILTER (WHERE loan_status='CHGOFF') AS charged_off
FROM fact_credit_portfolio GROUP BY 1 ORDER BY 1;

SELECT COALESCE(ds.sector_description,'Unknown / unmapped') AS sector,
       COUNT(*) AS resolved_loans,
       COUNT(*) FILTER (WHERE f.loan_status='CHGOFF') AS charged_off
FROM fact_credit_portfolio f LEFT JOIN dim_sectors ds ON f.sector_id=ds.sector_id
GROUP BY 1 ORDER BY resolved_loans DESC;


-- Detail the sources of bank mismatches and malformed approval-year values.
-- Interpret these separately from valid resolved loan status.
SELECT COUNT(*) FILTER (WHERE Bank IS NULL AND BankState IS NULL) AS missing_bank_name_and_state,
       COUNT(*) FILTER (WHERE Bank IS NOT NULL AND BankState IS NULL) AS missing_only_bank_state,
       COUNT(*) FILTER (WHERE Bank IS NULL AND BankState IS NOT NULL) AS missing_only_bank_name,
       COUNT(*) FILTER (WHERE ApprovalFY IS NULL
          OR TRIM(ApprovalFY) !~ '^[12][0-9]{3}$') AS invalid_or_missing_approval_year
FROM staging_credit_data
WHERE MIS_Status IN ('P I F','CHGOFF');
