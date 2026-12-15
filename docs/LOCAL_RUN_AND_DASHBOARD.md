# Local verification and optional PostgreSQL dashboard — Credit Portfolio

**Status (December 14, 2026):** Source audit and chronological retrospective model were reproduced from `SBAnational.csv`; the **PostgreSQL 18 warehouse was loaded successfully** in isolated database `credit_risk_db_revised`, with staged 899,164 and resolved 897,167 fact rows. The backfill subsequently committed 897,149 approval-year updates and seven bank-key updates; 18 unknown years and 1,506 unmatched bank keys remain. All row and status counts reconcile. The Streamlit app has not yet been visually checked; SQL-derived BI export execution succeeded; file-level reconciliation passed and the corrected exporter passed CI. Native Power BI publication remains pending. See [warehouse evidence](verification/2026-12-14-local-warehouse.md).

## A. Source-only reproduction (recommended first)

```bash
cd credit_risk_engine
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# Put the public historical SBAnational.csv at data/raw/SBAnational.csv
python -m unittest discover -s tests -p 'test_*.py' -v
python src/gatekeeper.py
python src/evaluate_credit_temporal.py
cat reports/quarantine/source_quality_review_summary.json
cat reports/credit_temporal_validation.json
```

The current rules intentionally preserve rows with unfamiliar revolving-credit codes or NAICS values as *review cases*, not automatically corrupt.

**Dependency compatibility (December 2026):** This repository pins `numpy==1.26.4` and `pyarrow==20.0.0`. An unconstrained Streamlit installation can pull `pyarrow==26.0.1`, which requires NumPy 2 and prevents scikit-learn's import on Python 3.12. If you already installed dependencies before this fix, run `python -m pip install -r requirements.txt`, then `python -m pip check` and `python -c "import numpy, pyarrow, sklearn; print(numpy.__version__, pyarrow.__version__, sklearn.__version__)"`. Do not delete/rebuild the source dataset or local audit exports. The CSVs and personal/financial record-level contents must **never** be committed; the aggregate JSON reports are suitable for the private local review.

## B. Optional PostgreSQL rebuild on macOS

```bash
brew install postgresql@18
brew services start postgresql@18
export PATH="/opt/homebrew/opt/postgresql@18/bin:$PATH"  # Intel Homebrew: /usr/local
psql --version
```

Use `psql -d postgres` to create an analysis role and new database:

```sql
CREATE ROLE credit_app LOGIN PASSWORD 'CHOOSE_A_LOCAL_PASSWORD';
CREATE DATABASE credit_risk_db_revised OWNER credit_app;
```

Create a Git-ignored `.env` file in the **project root**:

```dotenv
DB_USER=credit_app
DB_PASSWORD='CHOOSE_A_LOCAL_PASSWORD'
DB_HOST=localhost
DB_PORT=5432
DB_NAME=credit_risk_db_revised
```

In a **new, empty** database, load the schema and sector mapping:

```bash
psql -h localhost -U credit_app -d credit_risk_db_revised -v ON_ERROR_STOP=1 -f sql/01_ddl_schema.sql
psql -h localhost -U credit_app -d credit_risk_db_revised -v ON_ERROR_STOP=1 -f sql/02_naics_mapping.sql
psql -h localhost -U credit_app -d credit_risk_db_revised -v ON_ERROR_STOP=1 -f sql/03_staging_and_mapping.sql
```

The clean CSV has one appended `macro_sector_code` column and a column order matching the staged structure. Use `\copy` with the absolute CSV filename shown by `pwd`, for example:

```bash
psql -h localhost -U credit_app -d credit_risk_db_revised -v ON_ERROR_STOP=1 \
  -c "\copy staging_credit_data FROM '$(pwd)/data/clean_credit_portfolio.csv' WITH (FORMAT csv, HEADER true)"
psql -h localhost -U credit_app -d credit_risk_db_revised -v ON_ERROR_STOP=1 -f sql/04_populate_schema.sql
```

If type conversion fails, inspect the offending source representation rather than dropping rows without documentation. The fact table intentionally includes only resolved loan statuses, which is **not** the same denominator as the raw 899,164 source records.

Check basic counts (they will not equal full source rows):

```bash
psql -h localhost -U credit_app -d credit_risk_db_revised -c 'SELECT COUNT(*) FROM staging_credit_data;'
psql -h localhost -U credit_app -d credit_risk_db_revised -c 'SELECT COUNT(*) FROM fact_credit_portfolio;'
psql -h localhost -U credit_app -d credit_risk_db_revised -c 'SELECT COUNT(*) FROM dim_sectors;'
```

## C. Update an already loaded warehouse without deleting it

The original `sql/04_populate_schema.sql` did not populate `approval_fy` or match null bank states; the new script handles both on a **fresh** load. For the already-loaded `credit_risk_db_revised`, run this non-destructive migration after confirming the correct database:

```bash
psql -h localhost -U credit_app -d credit_risk_db_revised -v ON_ERROR_STOP=1 -f sql/08_backfill_vintage_bank.sql
psql -h localhost -U credit_app -d credit_risk_db_revised -v ON_ERROR_STOP=1 -f sql/09_warehouse_checks.sql
```

Do **not** rerun `sql/03_staging_and_mapping.sql` on the already loaded database; it drops the staging table. The migration only updates previously omitted attributes and does not replace the original source or fact records. For the author's revised local database these steps have already succeeded; see the verification note for confirmed counts. Run the migration only on a warehouse needing the backfill. Afterwards, generate privacy-safe Power BI exports with `python scripts/export_powerbi_warehouse.py`.

## D. Streamlit

From the repo root, with environment active:

```bash
streamlit run dashboards/portfolio_risk.py
```

The **Overview**, **Data-quality review** and **Temporal model** tabs use aggregate, source-verified JSON from `docs/verification/` and work **without** a database. The optional **Warehouse** tab needs PostgreSQL and contains **descriptive** historic resolved-loan rates; they are not current default forecasts or causal evidence. Old `scorecard.png` / `risk_map.png` images were removed from the active tree because they corresponded to superseded rules. The GitHub case-study graphic should be used for public portfolio presentation unless you regenerate and validate the live dashboard.

## E. Notes on reproducibility

- SQL definitions are in `sql/`; the original source CSV and local credentials are excluded from Git.
- The refined temporal logistic model is reproducible directly from the raw source without any database.
- This demo does not generate production lending decisions, calibrated probabilities, or measured financial savings.
- If updating README figures, rerun and compare `reports/` to `docs/verification/` before publishing.
