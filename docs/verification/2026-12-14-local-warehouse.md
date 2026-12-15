# Credit Risk local warehouse verification — December 14, 2026

The author ran the revised public SBA source through the gateway, chronological model and isolated PostgreSQL 18 warehouse on macOS. Counts below are **reported from their Terminal outputs**, not from independent live access to their computer.

| Stage | Reproduced result |
|---|---:|
| Full SBA source | 899,164 |
| Accepted by narrow audit rules | 899,164 |
| Automatically quarantined | 0 |
| Staging records after CSV import | 899,164 |
| Fact records with resolved status | 897,167 |
| Excluded other/missing outcomes | 1,997 |
| Paid in full (`P I F`) | 739,609 |
| Charged off (`CHGOFF`) | 157,558 |
| Bank dimension rows | 7,210 |
| Sector dimension rows | 25 |
| Null fact-bank foreign keys | 1,513 |
| Null fact-sector foreign keys | 0 |

The exact 1,997 staging/fact difference was reconciled by a count of missing/non-`P I F`/`CHGOFF` statuses. **Null bank foreign keys are quality exceptions**, not 1,513 automatically invalid loans. Missing bank state is a likely join issue because the original join used regular SQL equality; a revised null-safe join and conservative bank backfill are included in `sql/04_populate_schema.sql` and `sql/08_backfill_vintage_bank.sql`.

**Important time boundary:** The original local load did not populate `fact_credit_portfolio.approval_fy`. The new migration is source-controlled but has **not yet been reported as executed on the local warehouse**. Verify new count of null approval-year and bank keys using `sql/09_warehouse_checks.sql` before claiming backfill results or SQL vintage visualizations.

The separate source-only historical model run reproduced 714,187 training and 130,210 test loans, ROC-AUC **0.757067**, average precision **0.598210**, recall at 0.5 **0.823857** and test prevalence **0.390746**. These are resolved-loan retrospective metrics, **not** probabilities calibrated for new underwriting.

No database credentials, borrower names, loan IDs or record-level exports appear in this verification note.


## Additional source-level exception check

An independent, read-only inspection of the same archived public `SBAnational.csv` (not a live database connection) found among the **897,167 resolved-status rows**:

- **1,506** with both `Bank` and `BankState` missing.
- **7** with a present `Bank` but missing `BankState`.
- **0** with missing `Bank` and present `BankState`.
- **18** with the nonnumeric `ApprovalFY` value `1976A`; these should remain an explicit unknown/needs-review approval year, not automatically converted to `1976`.
- **0** duplicate loan identifiers within the resolved-status subset in that archive.

These values independently explain the **1,513** pre-migration unmatched bank keys reported by the local SQL check. A null-safe match may recover the 7 rows with a known bank name and missing bank state, while the 1,506 rows with no bank identity should remain unmatched. **Expected counts are not confirmed post-migration results.** Re-run `sql/09_warehouse_checks.sql` after the migration and compare.

The source-only model's numeric approval-year conversion already excludes the `1976A` cases from its year-based training/test cohorts. SQL uses the same conservative nonnumeric-year policy rather than inventing corrected years.
