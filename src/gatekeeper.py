"""Local credit-data integrity gateway with conservative rejection policies."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from data_quality_rules import classify_portfolio
from quarantine_audit import audit_csv, export_report, summarize_rows

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_PATH = PROJECT_ROOT / 'data/raw/SBAnational.csv'
CLEAN_DATA_PATH = PROJECT_ROOT / 'data/clean_credit_portfolio.csv'
QUARANTINE_PATH = PROJECT_ROOT / 'data/quarantine/quarantined_records.csv'
QUARANTINE_REPORT_DIR = PROJECT_ROOT / 'reports/quarantine'


def run_gatekeeper() -> dict:
    """Run the offline gateway. Local records are never uploaded to GitHub."""
    raw = pd.read_csv(RAW_DATA_PATH, low_memory=False)
    clean, quarantine, audit = classify_portfolio(raw)
    CLEAN_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    QUARANTINE_PATH.parent.mkdir(parents=True, exist_ok=True)
    clean.to_csv(CLEAN_DATA_PATH, index=False)
    # Always overwrite to avoid stale quarantined rows after a zero-error run.
    quarantine.to_csv(QUARANTINE_PATH, index=False)
    if len(quarantine):
        summary = audit_csv(QUARANTINE_PATH)
    else:
        summary = summarize_rows([], 'error_reason_code')
        summary['reason_column'] = 'error_reason_code'
    export_report(summary, QUARANTINE_REPORT_DIR)
    path = QUARANTINE_REPORT_DIR / 'source_quality_review_summary.json'
    with path.open('w', encoding='utf-8') as f:
        json.dump(audit, f, indent=2)
        f.write('\n')
    print(f"Loaded {audit['raw_records']:,} records; accepted {audit['accepted_records']:,}; quarantined {audit['quarantined_records']:,}.")
    print(f'Aggregate source quality report: {path}')
    return audit


if __name__ == '__main__':
    run_gatekeeper()
