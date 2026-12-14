"""Aggregate quarantine error reasons without exporting any underlying loan records.

Designed as an additive, standard-library-only utility for the public
credit_risk_engine portfolio project.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Iterable, Mapping


REASON_COLUMNS = (
    "error_reason_codes",
    "error_reason_code",
    "error_reason",
    "rejection_reason",
)


def parse_reason_codes(value: object) -> list[str]:
    """Parse error reason(s), including JSON lists and delimited strings.

    Duplicate codes within one row are counted only once. String values
    such as 'MISSING_ID;AMOUNT_INVALID' and '["MISSING_ID", ...]' are supported.
    """
    if value is None:
        return []

    if isinstance(value, (list, tuple, set)):
        pieces = [str(item) for item in value if item is not None]
    else:
        raw = str(value).strip()
        if not raw or raw.lower() in {"nan", "none", "null", "[]"}:
            return []
        if raw.startswith("["):
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                parsed = None
            if isinstance(parsed, list):
                pieces = [str(item) for item in parsed if item is not None]
            else:
                pieces = [raw]
        else:
            # Semicolon and pipe are common machine-readable separators.
            # Commas are deliberately left intact (they can occur in prose).
            pieces = raw.replace("|", ";").split(";")

    cleaned = []
    seen = set()
    for piece in pieces:
        code = piece.strip()
        if code and code.lower() not in {"none", "null", "nan"} and code not in seen:
            cleaned.append(code)
            seen.add(code)
    return cleaned


def summarize_rows(rows: Iterable[Mapping[str, object]], reason_column: str) -> dict:
    """Return aggregate-only counts; no names, IDs or source records retained."""
    counts: Counter[str] = Counter()
    records = 0
    with_reason = 0
    without_reason = 0

    for row in rows:
        records += 1
        if reason_column not in row:
            raise ValueError(f"Required reason column missing: {reason_column}")
        reasons = parse_reason_codes(row[reason_column])
        if reasons:
            with_reason += 1
            counts.update(reasons)
        else:
            without_reason += 1

    return {
        "quarantine_records_reviewed": records,
        "records_with_reason": with_reason,
        "records_missing_reason": without_reason,
        "distinct_reason_codes": len(counts),
        "reason_counts": dict(sorted(counts.items(), key=lambda item: (-item[1], item[0]))),
        "note": "Each reason is counted once per quarantined record; multi-reason records count in multiple categories.",
    }


def audit_csv(input_path: Path, *, reason_column: str | None = None) -> dict:
    """Read a CSV export using its header and summarize quarantine reasons."""
    with input_path.open("r", newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames:
            raise ValueError("Input must be a CSV with a header row")
        available = set(reader.fieldnames)
        chosen = reason_column or next((c for c in REASON_COLUMNS if c in available), None)
        if chosen not in available:
            options = ", ".join(REASON_COLUMNS)
            raise ValueError(f"No supported reason column found; expected one of: {options}")
        result = summarize_rows(reader, chosen)
        result["reason_column"] = chosen
        return result


def export_report(summary: Mapping[str, object], output_dir: Path) -> tuple[Path, Path]:
    """Write aggregate JSON and CSV reports, never source record-level data."""
    output_dir.mkdir(parents=True, exist_ok=True)
    json_file = output_dir / "quarantine_reason_summary.json"
    csv_file = output_dir / "quarantine_reason_counts.csv"
    with json_file.open("w", encoding="utf-8") as stream:
        json.dump(dict(summary), stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    with csv_file.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["reason_code", "quarantined_records"])
        for reason, count in summary["reason_counts"].items():
            writer.writerow([reason, count])
    return json_file, csv_file


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Summarize reasons for quarantined credit-risk records")
    parser.add_argument("input_csv", type=Path, help="Path to a quarantine CSV export")
    parser.add_argument("--reason-column", default=None, help="Override auto-detected error reason column")
    parser.add_argument("--output-dir", type=Path, default=Path("reports/quarantine"))
    args = parser.parse_args(argv)
    try:
        summary = audit_csv(args.input_csv, reason_column=args.reason_column)
        paths = export_report(summary, args.output_dir)
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(status=2, message=f"quarantine audit error: {exc}\n")
    print(f"Reviewed {summary['quarantine_records_reviewed']} quarantined records")
    print(f"Generated aggregate reports: {paths[0]}, {paths[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
