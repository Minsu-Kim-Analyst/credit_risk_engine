# Power BI authoring, data lineage and publication boundary

## Why Power BI for this project

Power BI complements Bike Share's published Tableau dashboard and shows DAX, data-model interpretation and finance/data-governance presentation. **Power BI Desktop is Windows-only; Power BI Service (web) is accessible on a Mac with a supported Microsoft work/school account.** Account licensing and publishing permissions vary.

## What is already available

- The historical SBA source audit, 899,164 records; 897,167 status-resolved fact records, of which 157,558 were charged off and 739,609 paid in full.
- Chronological resolved-loan retrospective model: ROC-AUC 0.757067, average precision 0.598210, test prevalence 0.390746. Not calibrated.
- An aggregate-only, **11-Excel-table import workbook** and a three-page interactive HTML preview were prepared in the associated December 2026 authoring package and provided separately. These are real data aggregates, **not a native PBIX**.
- A **source-controlled** live-warehouse exporter is now available at `scripts/export_powerbi_warehouse.py`. It emits SQL-derived CSV aggregates and a manifest; run it *after* `sql/08_backfill_vintage_bank.sql` and `sql/09_warehouse_checks.sql` on the local revised database. The author has now confirmed the backfill: 18 unknown approval years, 1,506 unmatched banks, unchanged source/fact/outcome totals. The author has successfully generated all eight CSV exports and a manifest; file-level validation now passed (143 data rows across eight tables); the resulting eight-table SQL-derived Excel workbook was supplied separately. The native report subsequently rendered in Power BI Service after switching to embedded DAX calculated tables; see the verified publication section below. The exporter now reports actual metric-table row counts instead of hardcoded counts.

## Regenerate SQL-derived feeds on macOS

```bash
cd ~/credit_risk_engine
source .venv/bin/activate
# Confirm .env DB_NAME=credit_risk_db_revised
psql -h localhost -U credit_app -d credit_risk_db_revised -v ON_ERROR_STOP=1 -f sql/08_backfill_vintage_bank.sql
psql -h localhost -U credit_app -d credit_risk_db_revised -v ON_ERROR_STOP=1 -f sql/09_warehouse_checks.sql
python scripts/export_powerbi_warehouse.py
```

Exports in Git-ignored `data/processed/powerbi/`: `Status.csv`, `Sector.csv`, `State.csv`, `ApprovalYear.csv`, `TermBand.csv`, `Summary.csv`, `ReviewFlags.csv`, `ModelMetrics.csv`, and `manifest.json`. No names, bank identities, or loan IDs are exported.

**Different packages:** The separately supplied 11-table Excel workbook was generated from the cleaned source data and locally reproduced model/audit reports. The verified 8-table SQL-derived workbook supersedes the earlier 11-table workbook for the current report. Their overall denominators should agree, but sheet/column names and granular sector-year views differ; do not blindly replace the Excel workbook tables with warehouse CSVs.

## Recommended three report pages

1. **Historical Portfolio** — KPI cards: 897,167 resolved loans, 739,609 paid in full, 157,558 charged off, 17.56% historical resolved charge-off share. Show sector and state descriptive shares with volume labels. Include term-band and approval-year descriptive views where useful; omit or aggregate year groups with fewer than ten observations. Do not imply that loan term causes charge-offs. Keep Unknown NAICS visible.
2. **Data Quality & Governance** — 899,164 source rows, 1,997 nonresolved status exclusions, 0 narrow-rule quarantines, 277,479 revolving-code flags, 201,948 missing/unknown NAICS; counts overlap. Show unmatched bank-key and unknown-year exceptions separately.
3. **Retrospective Model Evidence** — train approvals 1989–2006, test 2007–2009, test n=130,210, ROC-AUC 0.7571, AP 0.5982 vs test prevalence 0.3907, recall at 0.5=0.8239. State class-weighted scores are not calibrated default probabilities.

Each exported table is an independent aggregate: leave the eight tables disconnected, do not create automatic relationships, and do not imply that a slicer on one table filters another. Metrics and counts in different tables must not be added together. Review flags overlap. Display model metrics individually, not as a summed value. Measures for the SQL-derived tables are defined in [PowerBI_Measures.dax](../bi/PowerBI_Measures.dax). If importing the earlier Excel workbook instead, use its *different* companion DAX definitions.

## Verified native implementation — December 14, 2026

The original Power Query-based project loaded its query preview but displayed blank visuals even after refresh and private publication. The recovery project replaced its Power Query partitions with native DAX `DATATABLE` calculated tables. The nine independent tables contain 146 rows: the eight warehouse exports (143 rows) plus a three-row derived cohort table. The project contains 38 measures and 36 visual/text elements. All three report pages rendered populated cards, charts and tables in Power BI Service, and the headline totals, governance exceptions and model metrics matched the locally verified evidence.

This is screenshot-level verification, not exhaustive native interaction or measure testing. The separately generated report-only polish candidate preserves the working semantic model and remains untested in Power BI Desktop. Keep the working recovery version as a backup.

## Publication and portfolio packaging

- The native report is published to a private school workspace; access for recruiters is not verified. Do not treat its private URL as public.
- The [public report companion](powerbi_report_companion.md) uses aggregate-only figures and can be read without Power BI credentials. Its SVG is an illustrative summary, not a screenshot.
- Preserve a working PBIX and source-controlled PBIP/TMDL project after native validation. They have not yet been committed. Do not commit cache files, credentials or loan-level data.
- Validate all interactions and revised visual formatting before replacing the working published report.
