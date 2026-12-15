# Case study | SBA loan data quality and historical risk analytics

## One-minute executive briefing

**Problem.** Historical lending data contain missing codes, ambiguous product indicators, incomplete metadata and resolved-loan outcomes. Blanket rejection rules can silently remove real observations and distort downstream analysis.

**Question.** Which source records violate defensible structural constraints, which values need a domain-owner review, and how well does a simple historical model distinguish resolved charge-offs in later loan-approval cohorts?

**Approach.** Separate *auto-rejection* from *review-only flags*, retain aggregate audit summaries, build a basic relational loan portfolio model, and train a retrospective logistic classifier on older approval years while evaluating later years with approval-era predictors.

**Findings.** Of **899,164** source rows, narrow structural rules automatically excluded **0**. This does **not** prove all records are accurate. **277,479** rows contained unrecognized/missing revolving-credit codes and **201,948** had unknown/missing NAICS values; these review flags overlap. The later-cohort resolved-loan model produced **ROC-AUC 0.7571**, **average precision 0.5982**, versus **0.3907** test positive-class prevalence.

**Decision.** Treat ambiguous fields as *data governance tasks*, not proven corruption. Present historical model results as exploratory ranking performance, **not** lending or default-decision deployment.

## Source audit and methodological correction

The previous policy rejected 442,466 records, including non-`Y`/`N` revolving-credit values and cases where guaranteed approval exceeded disbursement. The latter can reflect different stages of the lending lifecycle; unfamiliar values require a data dictionary. The revised policy targets missing loan IDs, negative monetary amounts and guaranteed SBA amount exceeding gross approval. On the supplied file, none of those narrow rules triggered.

| Source-derived diagnostic | Observed rows | Handling |
|---|---:|---|
| All input loans | 899,164 | Audit source |
| Missing/ambiguous revolving-credit code | 277,479 | Review, retain |
| Unknown/unclassified NAICS | 201,948 | Review, retain |
| SBA guarantee > disbursement | 20,772 | Review, not auto-reject |
| Missing bank state | 1,566 | Review, not auto-reject |
| Demonstrable violations of the narrow current rules | 0 | Quarantine, if present |

Flags may overlap. See `src/data_quality_rules.py` and `docs/methodology_revision.md` for detailed definitions; the latter documents the legacy policy's limitations.

## Retrospective model protocol

- **Outcome:** resolved `P I F`/`CHGOFF` status. Unresolved loans are excluded and therefore the sample is not representative of all issued loans at any single decision point.
- **Training:** 714,187 resolved loans approved in 1989–2006.
- **Testing:** 130,210 resolved loans approved in 2007–2009.
- **Inputs:** approval-era fields (`Term`, `NoEmp`, `GrAppv`, `SBA_Appv`, `RevLineCr`, 2-digit NAICS group); no realized disbursement or charge-off dates as predictors.
- **Results:** ROC-AUC 0.7571, average precision 0.5982 vs test prevalence 0.3907; recall 0.8239 and precision 0.5711 at an exploratory 0.5 threshold; probabilities are not calibrated.
- **Limitations:** train/test periods have different macroeconomic conditions and follow-up maturity; resolved-only selection and approval-year composition bias the evaluation. Historical correlations do not justify causal policy recommendations.

## Key implementation files

`src/data_quality_rules.py` → domain-sensitive review and rejection. `src/gatekeeper.py` → local CSV exports and aggregate audits. `src/evaluate_credit_temporal.py` → reproducible temporal comparison. `sql/` → relational sector mapping. `dashboards/portfolio_risk.py` → historical reporting (local PostgreSQL required for live sector views). GitHub CI exercises synthetic tests only.

## What it demonstrates to employers

- **Data Analyst / Reporting:** reconciling source definitions, managing caveats and presenting descriptive results.
- **Data Quality / Governance:** separating invalid entries from ambiguous codes, building traceable review processes, preserving raw records.
- **BI / SQL Analyst:** fact/dimension design, sector mappings and aggregated reporting.
- **Software / QA Analyst:** documented Python modules, unit/integration tests, GitHub review and AI-assisted enhancement.

## Verified local SQL warehouse and pending visualization

The source and outcome counts above are recorded in [the local warehouse verification note](verification/2026-12-14-local-warehouse.md). A privacy-minimized Power BI Excel pack and interactive HTML mockup were prepared separately. **A native PBIX, published Power BI Service report and final screenshot are not yet verified.** [BI authoring guide](POWER_BI_REPORT.md) specifies the reporting tables and DAX definitions; the original Streamlit app remains optional for local reproducibility.

## Remaining limitations and next work

The local PostgreSQL 18 warehouse was rebuilt in isolated database `credit_risk_db_revised` on December 14, 2026: **899,164** staged loans, **897,167** resolved-status fact rows, **7,210** bank rows, and **25** NAICS codes. The source-to-fact gap of **1,997** was reconciled to excluded/missing statuses; 1,513 fact rows had null bank foreign keys and zero had null sector foreign keys. The [non-destructive backfill migration](../sql/08_backfill_vintage_bank.sql) subsequently populated 897,149 approval years and recovered seven bank keys, leaving 18 unknown years, 1,506 unmatched bank keys and zero unmatched sector keys. Staging, fact and outcome totals were unchanged. The post-migration checks confirm historical vintage reporting is now available; see the verification note. The SQL-derived BI export ran successfully; all eight exported CSVs were inspected and their totals reconciled; native report creation remains pending. These are verified author-provided SQL results, not an independently accessed live database. There is no live model endpoint, no production inference monitoring, no verified financial gain and no calibrated real-time underwriting risk score. A stronger follow-up would test vintage and maturity sensitivity, probability calibration, and external validation, using only data that are legitimately available at the prediction time.

See [local dashboard setup](LOCAL_RUN_AND_DASHBOARD.md) and [aggregate validation report](verification/credit_temporal_validation.json).
