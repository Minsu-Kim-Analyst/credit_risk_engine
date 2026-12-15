"""Export only aggregate, descriptive warehouse tables for Power BI Service.

No borrower names, bank names, loan identifiers, or row-level data leave PostgreSQL.
The source-level quality audit and model report are separately reproduced JSON.
A 100%-null approval-year dimension fails explicitly until migration is applied.

Run: python scripts/export_powerbi_warehouse.py
"""
from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
DEFAULT_DIR = ROOT / "data/processed/powerbi"

QUERIES = {
    "Status": """
        SELECT loan_status AS status, COUNT(*) AS resolved_loans
        FROM fact_credit_portfolio GROUP BY 1 ORDER BY 1
    """,
    "Sector": """
        SELECT COALESCE(ds.sector_description,'Unknown / unmapped') AS sector,
               COUNT(*) AS resolved_loans,
               COUNT(*) FILTER (WHERE f.loan_status='CHGOFF') AS charged_off
        FROM fact_credit_portfolio f
        LEFT JOIN dim_sectors ds ON f.sector_id=ds.sector_id
        GROUP BY 1 ORDER BY resolved_loans DESC
    """,
    "State": """
        SELECT COALESCE(NULLIF(TRIM(borrower_state),''),'Unknown') AS state,
               COUNT(*) AS resolved_loans,
               COUNT(*) FILTER (WHERE loan_status='CHGOFF') AS charged_off
        FROM fact_credit_portfolio GROUP BY 1 ORDER BY resolved_loans DESC
    """,
    "ApprovalYear": """
        SELECT COALESCE(approval_fy::text, 'Unknown') AS approval_year,
               COUNT(*) AS resolved_loans,
               COUNT(*) FILTER (WHERE loan_status='CHGOFF') AS charged_off
        FROM fact_credit_portfolio GROUP BY 1 ORDER BY approval_year
    """,
    "TermBand": """
        SELECT CASE WHEN term_months IS NULL THEN 'Unknown'
                    WHEN term_months <= 60 THEN '0–60 months'
                    WHEN term_months <= 120 THEN '61–120 months'
                    WHEN term_months <= 240 THEN '121–240 months'
                    ELSE '241+ months' END AS term_band,
               COUNT(*) AS resolved_loans,
               COUNT(*) FILTER (WHERE loan_status='CHGOFF') AS charged_off
        FROM fact_credit_portfolio GROUP BY 1 ORDER BY 1
    """,
    "Summary": """
        SELECT (SELECT COUNT(*) FROM staging_credit_data) AS source_rows,
               (SELECT COUNT(*) FROM fact_credit_portfolio) AS resolved_loans,
               (SELECT COUNT(*) FROM staging_credit_data
                 WHERE MIS_Status IS NULL OR MIS_Status NOT IN ('P I F','CHGOFF'))
                   AS status_exclusions,
               (SELECT COUNT(*) FROM fact_credit_portfolio
                 WHERE bank_id IS NULL) AS unmatched_bank_keys,
               (SELECT COUNT(*) FROM fact_credit_portfolio
                 WHERE sector_id IS NULL) AS unmatched_sector_keys,
               (SELECT COUNT(*) FROM fact_credit_portfolio
                 WHERE approval_fy IS NULL) AS missing_approval_year
    """,
}


def save_query(connection, query: str, path: Path) -> tuple[list[str], list[tuple]]:
    with connection.cursor() as cur:
        cur.execute(query)
        names = [d.name for d in cur.description]
        rows = cur.fetchall()
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(names)
        writer.writerows(rows)
    return names, rows


def csv_records(path: Path, rows: list[dict], columns: list[str]) -> int:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def run(directory: Path) -> dict:
    directory.mkdir(parents=True, exist_ok=True)
    params = {
        "dbname": os.getenv("DB_NAME", ""),
        "user": os.getenv("DB_USER", ""),
        "password": os.getenv("DB_PASSWORD", os.getenv("DB_PASS", "")),
        "host": os.getenv("DB_HOST", "localhost"),
        "port": os.getenv("DB_PORT", "5432"),
        "connect_timeout": 10,
    }
    if params["dbname"] != "credit_risk_db_revised":
        raise ValueError("Refusing non-revised database: set DB_NAME=credit_risk_db_revised")
    outputs = {}
    with psycopg2.connect(**params) as conn:
        for title, query in QUERIES.items():
            columns, rows = save_query(conn, query, directory / f"{title}.csv")
            outputs[title] = len(rows)
            if title == "Summary":
                summary = dict(zip(columns, rows[0]))
                if int(summary["source_rows"]) != int(summary["resolved_loans"]) + int(summary["status_exclusions"]):
                    raise ValueError("Staging / fact / excluded status totals do not reconcile")
                if int(summary["missing_approval_year"]) == int(summary["resolved_loans"]):
                    raise ValueError("Approval years are all null: apply sql/08_backfill_vintage_bank.sql first")

    audit_path = ROOT / "reports/quarantine/source_quality_review_summary.json"
    model_path = ROOT / "reports/credit_temporal_validation.json"
    for p in (audit_path, model_path):
        if not p.exists():
            raise FileNotFoundError(f"Reproduce local audit/model JSON before exporting: {p}")
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    model = json.loads(model_path.read_text(encoding="utf-8"))
    if audit["accepted_records"] != int(summary["source_rows"]):
        raise ValueError("Reproduced audit count differs from SQL source count")
    outputs["ReviewFlags"] = csv_records(directory / "ReviewFlags.csv",
                [{"flag": k, "review_records": v} for k, v in audit["review_flags_nonexclusive"].items()],
                ["flag", "review_records"])
    fields = [
        "roc_auc", "average_precision", "no_skill_average_precision",
        "precision_at_0_5", "recall_at_0_5", "balanced_accuracy_at_0_5",
        "brier_score", "train_n", "test_n", "test_chargeoff_prevalence",
    ]
    outputs["ModelMetrics"] = csv_records(directory / "ModelMetrics.csv",
                [{"metric": k, "value": model[k]} for k in fields],
                ["metric", "value"])
    manifest = {
        "purpose": "Historical resolved-loan descriptive reporting only; not calibrated underwriting",
        "database": params["dbname"],
        "audit_source_rows": int(audit["raw_records"]),
        "resolved_fact_rows": int(summary["resolved_loans"]),
        "status_exclusions": int(summary["status_exclusions"]),
        "unmatched_bank_keys": int(summary["unmatched_bank_keys"]),
        "unmatched_sector_keys": int(summary["unmatched_sector_keys"]),
        "missing_approval_year": int(summary["missing_approval_year"]),
        "tables_exported": outputs,
        "data_privacy": "No names, loan IDs or record-level rows exported",
    }
    (directory / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_DIR)
    args = parser.parse_args()
    run(args.output_dir)


if __name__ == "__main__":
    main()
