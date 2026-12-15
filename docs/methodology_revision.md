# Evidence review, revised quality policy and temporal validation (December 2026)

## Inputs and original-data safety
The local archive contained the public historical `SBAnational.csv` (899,164 source rows). Raw borrowers/records and `.env` credentials must remain local. Generated reports contain only aggregated counts. No external banking system, production service, or confidential client data was connected.

## Why the original 442,466 “corrupt records” figure is *legacy only*
The previous gateway treated every `RevLineCr` value other than `Y`/`N` as corrupted, removed `NAICS=0`, and asserted that an SBA-guaranteed approval greater than the disbursed amount was logically impossible. Those assumptions are not established by the source definitions: disbursement and approval represent different stages.

Audit of the **uploaded raw source**:

| Measure | Source rows |
|---|---:|
| Total records | 899,164 |
| Unrecognized/missing revolving-credit code (review only) | 277,479 |
| Unknown/unclassified NAICS (review only) | 201,948 |
| SBA guarantee greater than disbursement (review only) | 20,772 |
| Missing bank state (review only) | 1,566 |

Review flags overlap. None of these is **automatically** a demonstrably corrupted record. The new conservative rejection rules check missing loan IDs, negative amounts, and guarantee values exceeding the **gross approved** loan. On the supplied file these narrow rules quarantined **0 rows**. This does **not** certify the other 899,164 rows as valid; it reflects a cautious policy that avoids unverifiable exclusions. The previous stored 455,689/442,466 dataset split must not be used as the corrected audit result. Rerun `python src/gatekeeper.py` to regenerate local clean/quarantine CSV and aggregate reports.

## Historical model assessment
`src/evaluate_credit_temporal.py` uses only origination-era features (`Term`, `NoEmp`, `GrAppv`, `SBA_Appv`, loan category code and NAICS grouping), deliberately excluding future disbursement information. It evaluates resolved outcomes on later approval-year cohorts rather than a randomized split.

On the supplied source: train approvals 1989–2006 (714,187 loans); held-out approvals 2007–2009 (130,210 loans). Observed test charge-off prevalence 39.07%; ROC-AUC **0.7571**, average precision **0.5982** versus no-skill precision baseline 0.3907; precision **0.5711**, recall **0.8239** at threshold 0.50. These are **retrospective, exploratory** numbers, not calibrated forward-looking default probabilities.

**Important limitations:** Only resolved `P I F`/`CHGOFF` outcomes are included. Different vintages have different follow-up windows and macroeconomic conditions; a class-weighted model is not calibrated. Performance can change with model scope and loan-approval availability. Do not use this as an automated credit decision tool.

## Reproducibility
```
python -m unittest discover -s tests -p 'test_*.py' -v
python src/gatekeeper.py
python src/evaluate_credit_temporal.py
```
Run from the repository root after installing requirements and obtaining the public raw source. The original notebook is now in [archive/legacy-exploration](../archive/legacy-exploration/credit_scoring_train.ipynb) with its old execution outputs cleared and an explicit superseded warning; its randomized ROC-AUC 0.8193 is **not** the revised temporal result.

## SQL sector mapping
`sql/02_naics_mapping.sql` maps additional prefixes 32/33, 45 and 49 to their grouped sector descriptions, plus an explicit `00` Unknown category. This avoids dropping those rows solely because of a sector-dimension mismatch. The isolated PostgreSQL warehouse **was rebuilt locally on December 14, 2026** from revised accepted rows. Its 899,164 staged records and 897,167 resolved-status fact records reconcile (1,997 excluded statuses). The original fact load omitted approval-year fields; new SQL migration `08_backfill_vintage_bank.sql` needs to be run and verified locally before using SQL-based vintage charts. Historical screenshots remain invalid. The BI-ready aggregate package is not the same as a published native Power BI report.
