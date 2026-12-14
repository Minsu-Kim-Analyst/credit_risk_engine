"""Conservative SBA portfolio quality rules; no customer-level information is reported.

This is a data-engineering *validation* layer, not a determination of credit quality.
Ambiguous codes and differences between approved and disbursed amounts are reviewed,
not declared errors without documentary evidence.
"""
from __future__ import annotations

import pandas as pd

CURRENCY_COLUMNS = ('DisbursementGross', 'BalanceGross', 'SBA_Appv', 'GrAppv', 'ChgOffPrinGr')


def clean_currency(series: pd.Series) -> pd.Series:
    """Convert US currency strings to numeric, retaining missing/malformed as NaN."""
    return pd.to_numeric(series.astype('string').str.replace(r'[$,\s]', '', regex=True), errors='coerce')


def classify_portfolio(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Return clean records, quarantined records, and aggregate audit information.

    Quarantine *only* demonstrable structural/amount contradictions. Unknown
    NAICS and revolving-credit codes are preserved and counted as review flags.
    The returned audit contains no borrower, loan or bank identifiers.
    """
    required = {'LoanNr_ChkDgt', 'NAICS', 'RevLineCr', 'SBA_Appv', 'GrAppv', 'DisbursementGross'}
    missing = required - set(df)
    if missing:
        raise ValueError(f'Missing required source columns: {sorted(missing)}')
    work = df.copy()
    for col in CURRENCY_COLUMNS:
        if col in work.columns:
            work[col] = clean_currency(work[col])

    loan_id = work['LoanNr_ChkDgt'].astype('string').str.strip()
    missing_id = loan_id.isna() | loan_id.eq('').fillna(True)
    amounts = [col for col in CURRENCY_COLUMNS if col in work.columns]
    negative_amount = work[amounts].lt(0).any(axis=1)
    # Guarantee cannot exceed the *approved* gross loan. Disbursement is a
    # different stage of the lifecycle; comparisons with it are review-only.
    guarantee_over_approval = work['SBA_Appv'].gt(work['GrAppv']).fillna(False)

    reason = pd.Series(pd.NA, index=work.index, dtype='string')
    reason.loc[missing_id] = 'ERR_MISSING_LOAN_ID'
    reason.loc[reason.isna() & negative_amount] = 'ERR_NEGATIVE_AMOUNT'
    reason.loc[reason.isna() & guarantee_over_approval] = 'ERR_GUARANTEE_EXCEEDS_APPROVAL'

    rev = work['RevLineCr'].astype('string').str.strip().str.upper()
    naics = pd.to_numeric(work['NAICS'], errors='coerce').astype('Int64')
    naics_0 = naics.isna() | naics.eq(0).fillna(True)
    work['macro_sector_code'] = naics.astype('string').str.slice(0, 2).fillna('00')
    work.loc[naics_0, 'macro_sector_code'] = '00'
    # Preserve the source values and use explicit review flags; no undocumented
    # assumption that '0' or 'T' means yes/no.
    reviews = {
        'unrecognized_or_missing_revolving_credit_code': int((~rev.isin(['Y', 'N'])).sum()),
        'unknown_or_missing_naics': int(naics_0.sum()),
        'sba_guarantee_exceeds_amount_disbursed_review_only': int(work['SBA_Appv'].gt(work['DisbursementGross']).sum()),
        'missing_bank_state_review_only': int(work['BankState'].isna().sum()) if 'BankState' in work else None,
    }
    bad = reason.notna()
    quarantine = work.loc[bad].copy()
    quarantine['error_reason_code'] = reason.loc[bad]
    clean = work.loc[~bad].copy()
    stats = {
        'raw_records': int(len(work)),
        'accepted_records': int(len(clean)),
        'quarantined_records': int(len(quarantine)),
        'primary_rejection_reasons': {str(k): int(v) for k, v in reason.dropna().value_counts().items()},
        'review_flags_nonexclusive': reviews,
        'policy': 'Only missing loan IDs, negative money amounts and guarantees greater than approved gross amounts are quarantined; all other rules require domain review.',
    }
    return clean, quarantine, stats
