# AI-assisted enhancement: quarantine reason audit

## Purpose
The existing `src/gatekeeper.py` routes records that fail validation into `data/quarantine/quarantined_records.csv`, tagging each with an `error_reason_code`. The new `src/quarantine_audit.py` creates **aggregate-only** summaries of those codes to help investigate which quality rules reject records. It does not include borrower identifiers or any individual loan rows in the generated reports.

## Integration
Running `python src/gatekeeper.py` from the repository root now generates:

- `reports/quarantine/quarantine_reason_summary.json` — total quarantined records, records with/missing reason codes, and counts for each reason.
- `reports/quarantine/quarantine_reason_counts.csv` — a two-column error reason frequency table.

Existing clean and quarantine CSV outputs are preserved. The gatekeeper reads the report from the actual exported quarantine CSV and the output directory is created automatically. Input/output paths resolve relative to the repository root rather than relying on the shell's working directory. Reports are ignored by Git.

The standalone CLI can also audit an existing quarantine export:
```bash
python src/quarantine_audit.py data/quarantine/quarantined_records.csv --output-dir reports/quarantine
```

## Validation
Run the regression suite:
```bash
python -m unittest discover -s tests -p 'test_*.py' -v
```

The suite tests single and multi-code parsing, duplicates, missing reasons and headers, output privacy, and an **end-to-end synthetic fixture** through the real `gatekeeper.py` business rules (one clean record, three rejected records). The original feature's synthetic tests passed during development. The user subsequently reran the **full 899,164-row SBA audit on December 14, 2026**, confirming 899,164 accepted and zero quarantined under the revised narrow policy. The full retrospective temporal model was also reproduced; current project test discovery includes additional dependency compatibility checks.

## AI-assistance and review trail
ChatGPT helped inspect the existing repository schema, generate the utility and tests, identify integration points, and run synthetic regression tests. The change was placed in a separate feature branch and pull request for review. Generated code and tests should be inspected and independently verified before merging or treating this as production-ready.

## Limitations and data integrity
- The existing gatekeeper assigns **one primary reason per rejected row** according to sequential rules; it does not calculate every possible reason a given row might fail. The audit counts therefore measure **primary rejection reasons**, not all rule violations.
- The audit utility can parse multiple reason codes in CSV files if provided, but the current gatekeeper exports one per record.
- The summary retains only counts; the quarantine CSV itself remains local and must not be committed.
- Rejection rules were **revised after an evidence review**; they deliberately treat unfamiliar code values as review-only. They have not been formally certified as lending/regulatory validation criteria.
