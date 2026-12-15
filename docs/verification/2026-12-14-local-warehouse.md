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

**Pre-migration boundary:** The original local load did not populate `fact_credit_portfolio.approval_fy`. The author subsequently applied the source-controlled migration and ran the warehouse checks; the confirmed results appear below.

The separate source-only historical model run reproduced 714,187 training and 130,210 test loans, ROC-AUC **0.757067**, average precision **0.598210**, recall at 0.5 **0.823857** and test prevalence **0.390746**. These are resolved-loan retrospective metrics, **not** probabilities calibrated for new underwriting.

No database credentials, borrower names, loan IDs or record-level exports appear in this verification note.


## Additional source-level exception check

An independent, read-only inspection of the same archived public `SBAnational.csv` (not a live database connection) found among the **897,167 resolved-status rows**:

- **1,506** with both `Bank` and `BankState` missing.
- **7** with a present `Bank` but missing `BankState`.
- **0** with missing `Bank` and present `BankState`.
- **18** with the nonnumeric `ApprovalFY` value `1976A`; these should remain an explicit unknown/needs-review approval year, not automatically converted to `1976`.
- **0** duplicate loan identifiers within the resolved-status subset in that archive.

These values independently explain the **1,513** pre-migration unmatched bank keys reported by the local SQL check. A null-safe match may recover the 7 rows with a known bank name and missing bank state, while the 1,506 rows with no bank identity should remain unmatched. These source-derived expectations were subsequently confirmed by the local migration and warehouse checks below.

The source-only model's numeric approval-year conversion already excludes the `1976A` cases from its year-based training/test cohorts. SQL uses the same conservative nonnumeric-year policy rather than inventing corrected years.

## Confirmed post-migration warehouse checks — December 14, 2026

The author fast-forwarded the local repository to `e6b4e32`, ran `sql/08_backfill_vintage_bank.sql` against `credit_risk_db_revised`, and supplied Terminal output showing `UPDATE 897149`, `UPDATE 7`, and `COMMIT`. The following read-only checks from `sql/09_warehouse_checks.sql` reconcile with the source audit:

| Metric | Before | After |
|---|---:|---:|
| Staging records | 899,164 | 899,164 |
| Resolved fact records | 897,167 | 897,167 |
| Excluded statuses | 1,997 | 1,997 |
| Paid in full | 739,609 | 739,609 |
| Charged off | 157,558 | 157,558 |
| Missing approval year | 897,167 (original load omitted field) | 18 |
| Unmatched bank keys | 1,513 | 1,506 |
| Unmatched sector keys | 0 | 0 |
| Bank dimension | 7,210 | 7,210 |
| Sector dimension | 25 | 25 |

| Approval-year cohort | Resolved loans | Charged off |
|---|---:|---:|
| 1989–2006 | 714,187 | 96,032 |
| 2007–2009 | 130,210 | 50,879 |
| Other historical years | 52,752 | 10,631 |
| Unknown | 18 | 16 |
| Total | 897,167 | 157,558 |

The 18 unknown approval years match the independently identified malformed `1976A` source values; the 1,506 unmatched banks match missing bank identity. No imputation or record deletion was required. The historical charge-off shares differ substantially by cohort; this is descriptive of resolved outcomes, not a causal or prospective risk estimate. These are author-provided local SQL outputs, not an independent database connection. A subsequent unpaginated local check confirmed the source exception breakdown and all 21 populated sector groups. Their counts sum to 897,167 resolved loans and 157,558 charge-offs. Native Power BI report publication has not yet been confirmed.

## Confirmed local reporting export — December 14, 2026

The author successfully ran `python scripts/export_powerbi_warehouse.py` and read the generated manifest. It reported 899,164 source rows, 897,167 fact rows, 1,997 status exclusions, 1,506 unmatched bank keys, zero unmatched sector keys, and 18 unknown approval years. Six SQL-exported CSV row counts were Status 2, Sector 21, State 52, ApprovalYear 49, TermBand 4, Summary 1. ReviewFlags and ModelMetrics were also generated, but the original exporter hardcoded their manifest counts to one. The corrected exporter records actual row counts. The original eight CSVs were subsequently inspected directly. Actual data rows: Status 2, Sector 21, State 52, ApprovalYear 49, TermBand 4, Summary 1, ReviewFlags 4, ModelMetrics 10 (143 total). Each of Sector, State, ApprovalYear and TermBand independently sums to 897,167 resolved loans and 157,558 charge-offs; no negative counts or charge-offs exceeding resolved counts were found. The approval-year cohorts also reconcile to the SQL checks. The manifest correction passed CI and was merged; the original CSV contents do not require regeneration for reporting. A new manifest run itself has not been observed. An eight-named-table Excel import workbook was generated from these validated CSVs and supplied separately. Four historical year groups have fewer than ten resolved loans; avoid interpreting their rates as stable or presenting them in public report visuals without aggregation/suppression. The full source-exception query confirmed 1,506 missing bank name and state, seven missing state only, zero missing name only, and 18 invalid/missing approval years. The unpaginated sector output sums exactly to the fact and charge-off totals. No native Power BI report is verified yet.
