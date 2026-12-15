# Credit Portfolio — Data Quality & Historical Risk Analytics

<p align="center">
  <img src="assets/credit_case_study.svg" alt="Credit portfolio case study: audited historical loan records, review flags, approval-year holdout performance" width="100%" />
</p>

<p align="center"><strong>Python · PostgreSQL · SQL · scikit-learn · Power BI · Streamlit · Data Quality & Governance</strong></p>

> **The analytical question:** What information is reliably usable in a historical SBA loan portfolio, which ambiguous fields require review, and how well can a simple classifier distinguish resolved outcomes across *later* loan-approval cohorts?

**Independent portfolio analysis** on a public historical SBA dataset. This is **not** an operational underwriting service, calibrated default-probability model or current lending recommendation. The original 442,466-row “corrupt loan” figure and randomized 0.8193 ROC-AUC are **legacy figures** from a superseded policy/model; they must not be presented as the validated conclusions.

## Power BI reporting — verified December 14, 2026

[**View the public report companion**](docs/powerbi_report_companion.md) — historical portfolio, quality/governance reconciliation and chronological model evidence. The native Power BI report rendered successfully in a private workspace; the companion is an accessible aggregate-only summary, not a public Power BI embed.

## Verified results from the supplied source

| Question | Result | What it means |
|---|---:|---|
| Rows examined | **899,164** | Historical public source file audited locally |
| Rows automatically quarantined by *narrow, supported* rules | **0** | Does **not** certify that all data are valid |
| Revolving-credit codes needing interpretation | **277,479** | Review flags, **not** automatically corrupt |
| Unknown or unclassified NAICS entries | **201,948** | Review flags; may overlap the above |
| Later-cohort ROC-AUC | **0.7571** | Retrospective ranking ability on resolved outcomes |
| Later-cohort average precision | **0.5982** | Compared with **0.3907** positive-class prevalence |
| Later-cohort evaluation records | **130,210** | Test approval years 2007–2009; train 1989–2006 |

Model results use approval-era inputs only and evaluate different approval years without random-row leakage. The model is **not calibrated**, and the analysis is affected by resolved-only selection, variable follow-up, economic-vintage shifts and historical source limitations. See the [methodology](docs/methodology_revision.md) and [model verification JSON](docs/verification/credit_temporal_validation.json).

## The problem and the solution

```text
Historical SBA source file (899,164 rows; local only)
    |
    +--> Narrow structural exclusions --> Local quarantine + aggregate audit
    |
    +--> Review flags (unknown codes / NAICS / inconsistencies)
    |           (do NOT assume corrupted)
    v
Reference-quality tables / dimensional SQL model
    |
    +--> Historical sector & loan cohort comparisons (descriptive)
    |
    +--> Approval-era features; resolved outcome classes only
                |
                v
        Train: 1989–2006  /  Test: 2007–2009
                |
                v
          Retrospective model metrics
```

## Key components

| Function | Where to inspect it |
|---|---|
| Reviewable quality rules | [`src/data_quality_rules.py`](src/data_quality_rules.py) |
| Source-to-output routing | [`src/gatekeeper.py`](src/gatekeeper.py) and [`src/quarantine_audit.py`](src/quarantine_audit.py) |
| Temporal model validation | [`src/evaluate_credit_temporal.py`](src/evaluate_credit_temporal.py) |
| Relational design and sector mapping | [`sql/`](sql) |
| Historical BI interface | [`dashboards/portfolio_risk.py`](dashboards/portfolio_risk.py), source-verified offline tabs and optional local PostgreSQL sector tab |
| Regression tests | [`tests/`](tests) with CI workflow |

## Reproduce the measured results

```bash
python -m venv .venv
source .venv/bin/activate           # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Obtain the public SBAnational.csv (see link below) and put it under data/raw/
python src/gatekeeper.py
python src/evaluate_credit_temporal.py
python -m unittest discover -s tests -p 'test_*.py' -v
```

Source: [Historical SBA loan CSV dataset](https://www.kaggle.com/datasets/mirbektoktogaraev/should-this-loan-be-approved-or-denied). **Never commit the original loan-level data or `.env` credentials.** Open the Streamlit dashboard using `streamlit run dashboards/portfolio_risk.py` to view the committed *aggregate* audit and model-validation reports without a database; its optional sector view requires [rebuilding PostgreSQL locally](docs/LOCAL_RUN_AND_DASHBOARD.md). A PNG copy of the case-study image is generated at [`assets/credit_preview.png`](assets/credit_preview.png). Old screenshots were removed from the active tree because they used superseded policies; the case-study image above is an infographic, **not** a screenshot of the current database or Power BI report. The old random-split model is labelled and preserved in [archive/legacy-exploration/](archive/legacy-exploration/).

## Rebuilt SQL warehouse and Power BI reporting

On December 14, 2026 the original source was loaded into a separate PostgreSQL 18 database `credit_risk_db_revised`. Verified: **899,164** staged rows, **897,167** resolved loans (739,609 `P I F` and 157,558 `CHGOFF`), 1,997 status exclusions, 7,210 bank dimension records, 25 sector codes, 1,513 unresolved bank foreign keys and zero unresolved sector keys. See [warehouse verification](docs/verification/2026-12-14-local-warehouse.md). For existing warehouses run the [approval-year/bank non-destructive backfill](sql/08_backfill_vintage_bank.sql) then the [integrity checks](sql/09_warehouse_checks.sql); **Post-migration checks were confirmed locally:** 897,149 approval years populated, seven bank keys recovered, 18 unknown approval years and 1,506 unmatched bank keys retained; all staging, fact, and outcome totals remained unchanged. See the post-migration section of the verification note. The author also successfully generated eight aggregate Power BI CSVs; all eight CSVs have passed file-level reconciliation. The native three-page Power BI report was subsequently published and all headline metrics were visually checked against the warehouse and model evidence.

A separate, aggregate-only [Power BI authoring guide](docs/POWER_BI_REPORT.md) and [reproducible PostgreSQL export script](scripts/export_powerbi_warehouse.py) are available. A self-contained native Power BI project uses nine independent aggregate DAX calculated tables (146 rows) and 38 measures. The recovery version has been visually verified in Power BI Service. The [public report companion](docs/powerbi_report_companion.md) presents the verified results without requiring a school account. The native project and PBIX backup have not yet been committed; a separate visual-polish candidate still requires native runtime verification. Streamlit remains an optional local demonstration. The obsolete random-split notebook, unsupported deep dive and legacy static screenshots are archived/removed from active paths; never cite their old 0.8193 AUC or 442,466 exclusion count as current results.

## Further reading

- [Full case study and limitations](docs/case_study.md)
- [Evidence review and revised rule policy](docs/methodology_revision.md)
- [Saved aggregate validation metrics](docs/verification/credit_temporal_validation.json)
- [AI-assisted quarantine audit feature](docs/ai_assisted_quarantine_audit.md)

**Scope statement:** Reports support analytical QA and *historical* classification research. They are not validated business decisions, dollar savings, borrower-level predictions, or proof of operational impact.
