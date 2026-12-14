# Credit Portfolio Data Quality & Historical Risk Analytics

**Portfolio project — Python · PostgreSQL · SQL · Streamlit · scikit-learn.** This is a learning and analytics demonstration using a public historical SBA loan dataset, **not** an enterprise underwriting application or deployed lending service.

## What it does

- Processes roughly **899K** source loan records, converts monetary fields, and separates a **narrow set of demonstrable structural errors** from ambiguous values that require domain review.
- Produces aggregate-only quarantine reason and data-quality summaries; loan-level records and credentials remain excluded from GitHub.
- Models a relational historical portfolio with bank and sector dimensions and SQL-based charge-off comparisons.
- Provides a Streamlit scorecard and historical sector breakdown.
- Evaluates a simple retrospective loan-outcome baseline using **non-overlapping approval-year cohorts**, reporting a no-skill comparator rather than only accuracy.

## Source-verified audit and validation

A fresh local audit of the uploaded public source found **899,164 rows**. The new conservative rules identified **0 automatically quarantinable rows**, but **277,479 revolving-credit codes** and **201,948 unknown NAICS values** require interpretation. The counts are non-exclusive, do not establish data accuracy, and should never be described as all valid or all corrupted. See [the documented policy revision](docs/methodology_revision.md).

The updated retrospective model analysis trained on **1989–2006 approvals**, tested on **2007–2009 approvals**, and reported ROC-AUC **0.7571**, average precision **0.5982** vs a 0.3907 prevalence baseline. These are historical, cohort-dependent results—**not** deployable credit decisions or a guarantee of future performance.

**Legacy disclaimer:** Earlier documentation and screenshots reported *442,466 quarantined “corrupt” records* and a *0.8193 random-split ROC-AUC*. These are retained only as **legacy outputs from the superseded validation policy and exploratory notebook**, not the results of the current evidence review.

## Main components

| Path | Purpose |
|---|---|
| `src/data_quality_rules.py` | Conservative business-rule checks and review-only counts |
| `src/gatekeeper.py` | CSV routing and aggregate audit report generation |
| `src/quarantine_audit.py` | Aggregate error reason summaries, no borrower fields |
| `src/evaluate_credit_temporal.py` | Retrospective temporal cohort model and baseline |
| `sql/` | Schema, staged loads, sector mapping and reporting queries |
| `dashboards/portfolio_risk.py` | Streamlit historical portfolio views |
| `tests/` | Synthetic unit and integration tests |
| `docs/` | Audit definitions, caveats and legacy analyses |

## How to reproduce (local only)

1. Create a Python environment: `pip install -r requirements.txt`.
2. Download the public *SBAnational.csv* source referenced in [the public dataset documentation](https://www.kaggle.com/mirbektoktogaraev/should-this-loan-be-approved-or-denied); put it at `data/raw/SBAnational.csv`. No raw data is committed.
3. Run `python -m unittest discover -s tests -p 'test_*.py' -v`.
4. Run `python src/gatekeeper.py` to create local clean/quarantine CSV and aggregate JSON/CSV audit reports under `reports/quarantine/`.
5. Run `python src/evaluate_credit_temporal.py` to reproduce the retrospective model-validation report locally.
6. Optional PostgreSQL dashboard: create local database tables using `sql/01_ddl_schema.sql`, map sectors with `sql/02_naics_mapping.sql`, create staging with `sql/03_staging_and_mapping.sql`, load the **updated** clean CSV, then execute `sql/04_populate_schema.sql`; run `streamlit run dashboards/portfolio_risk.py` after configuring a Git-ignored `.env`.

**Data discipline:** Do not publish customer rows, raw archival files, credentials, or inferred borrower risk decisions. Metrics are research estimates and must be interpreted with vintage and selection limitations.
