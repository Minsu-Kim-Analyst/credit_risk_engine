# Credit Risk Analytics & Governance — report companion

![Verified aggregate report summary](../assets/credit_powerbi_summary.svg)

*Independent public-data portfolio project. This GitHub-rendered figure is a companion graphic, not a Power BI screenshot. The native three-page Power BI report was successfully published to a private workspace and visually checked on December 14, 2026. The private report link is not a public recruiter link.*

## 01 | Historical portfolio

The SQL warehouse retains **897,167 resolved loans**, including **739,609 paid in full** and **157,558 charged off (17.56%)**.

| Loan term | Resolved | Charged off | Observed share |
|---|---:|---:|---:|
| 0–60 months | 265,618 | 101,983 | 38.39% |
| 61–120 months | 416,681 | 46,011 | 11.04% |
| 121–240 months | 148,729 | 7,279 | 4.89% |
| 241+ months | 66,139 | 2,285 | 3.45% |

These are descriptive associations among resolved loans, not causal effects of loan term or prospective default estimates. Approval-year results are also sensitive to cohort size and maturity: for example, 1971 has 18 resolved observations; 2007 has 71,649. The report excludes unknown years and groups below 10 from the vintage chart, but even groups above that threshold may be unstable.

## 02 | Data quality and governance

| Metric | Count |
|---|---:|
| Source rows | 899,164 |
| Resolved fact rows | 897,167 |
| Other/missing outcome statuses | 1,997 |
| Automatic narrow-rule quarantines | 0 |
| Unmatched bank keys after backfill | 1,506 |
| Unknown approval years | 18 |
| Unmatched sector keys | 0 |

| Source review flag (nonexclusive) | Records |
|---|---:|
| Unknown revolving-credit code | 277,479 |
| Unknown / missing NAICS | 201,948 |
| Guarantee exceeds disbursement | 20,772 |
| Missing bank state | 1,566 |

Flags overlap; they are not a count of unique corrupted loans. Zero automatic quarantines does not certify field validity. Seven bank keys were recovered during the verified non-destructive migration.

## 03 | Retrospective model evidence

| Cohort | Resolved | Charged off | Observed share |
|---|---:|---:|---:|
| Train · 1989–2006 | 714,187 | 96,032 | 13.45% |
| Test · 2007–2009 | 130,210 | 50,879 | 39.07% |
| Other / unknown | 52,770 | 10,647 | 20.18% |

| Metric | Chronological test (2007–2009) |
|---|---:|
| ROC-AUC | 0.7571 |
| Average precision | 0.5982 |
| No-skill AP / test prevalence | 0.3907 |
| Recall at 0.5 | 82.39% |
| Precision at 0.5 | 57.11% |
| Balanced accuracy at 0.5 | 71.35% |
| Brier score | 0.21646 |

Approval-era inputs, chronological holdout, resolved outcomes only. AP is 0.2075 above the test-prevalence baseline; this does not establish operational utility or calibrated default probabilities. The substantially higher test-cohort charge-off share is important context. Do not use these results to make lending decisions.

## Native Power BI implementation and verification

The report has three pages using nine independent aggregate calculated tables (146 rows, 38 measures). Eight tables derive from the verified SQL export (143 rows); the ninth is the three-row cohort reconciliation. Data was embedded using DAX DATATABLE definitions after an initial Power Query-based PBIP rendered empty despite successful refresh. The recovery version rendered populated cards, charts and tables in Power BI Service; the headline values above were checked against the published canvas. This is a screenshot-level functional check, not exhaustive DAX or interaction testing.

A native `CreditRisk_Recovery.pbix` backup was subsequently obtained from Power BI Service and inspected: ZIP integrity passed, the file contains an embedded DataModel stream, three page definitions and 36 visual definitions (11 historical, 12 governance, 13 model evidence). All 36 visual identifiers and visual types match the recovery project. The binary model has not been independently executed or decoded in this inspection; offline reopening remains unverified. The original PBIX contains private workspace/artifact identifiers in its connection metadata and is intentionally not committed to this public repository. A separate report-only polish candidate is not yet runtime-verified. No private school workspace URL or credentials are published here.

**Evidence:** [Warehouse checks](verification/2026-12-14-local-warehouse.md) · [Temporal validation JSON](verification/credit_temporal_validation.json) · [SQL export script](../scripts/export_powerbi_warehouse.py) · [Power BI authoring notes](POWER_BI_REPORT.md).
