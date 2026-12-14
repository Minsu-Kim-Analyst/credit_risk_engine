"""Reproducible *retrospective* SBA loan outcome analysis using approval-era inputs.

This is not a loan underwriting decision service. Outcomes are known only for
resolved loans; censoring and macroeconomic change can bias validation.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score,average_precision_score,precision_score,recall_score,balanced_accuracy_score,brier_score_loss
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT=Path(__file__).resolve().parents[1]
NUMERIC=['Term','NoEmp','GrAppv','SBA_Appv']
CATEGORICAL=['RevLineCr','macro_sector']


def prepare_analysis_frame(source:pd.DataFrame)->pd.DataFrame:
    required=set(NUMERIC+CATEGORICAL[:1]+['ApprovalFY','MIS_Status','NAICS'])
    if not required.issubset(source.columns):
        raise ValueError(f'Missing columns: {sorted(required-set(source.columns))}')
    df=source.copy()
    for col in ['GrAppv','SBA_Appv']:
        df[col]=pd.to_numeric(df[col].astype('string').str.replace(r'[$,\s]','',regex=True),errors='coerce')
    for col in ['Term','NoEmp']:
        df[col]=pd.to_numeric(df[col],errors='coerce')
    df['ApprovalFY']=pd.to_numeric(df['ApprovalFY'],errors='coerce')
    df['macro_sector']=pd.to_numeric(df['NAICS'],errors='coerce').fillna(0).astype(int).astype(str).str[:2]
    df['RevLineCr']=df['RevLineCr'].astype('string').str.strip().str.upper().where(lambda s:s.isin(['Y','N']),'UNKNOWN').astype(str)
    df=df[df['MIS_Status'].isin(['P I F','PIF','CHGOFF']) & df['ApprovalFY'].notna()].copy()
    df['default_target']=(df['MIS_Status']=='CHGOFF').astype(int)
    return df


def evaluate(source:pd.DataFrame,train_through:int=2006,test_start:int=2007,test_end:int=2009)->dict:
    df=prepare_analysis_frame(source)
    train=df[df['ApprovalFY'].between(1989,train_through)].copy()
    test=df[df['ApprovalFY'].between(test_start,test_end)].copy()
    if train.empty or test.empty or train['default_target'].nunique()<2 or test['default_target'].nunique()<2:
        raise ValueError('Temporal cohorts must each contain both resolved classes')
    if int(train['ApprovalFY'].max())>=int(test['ApprovalFY'].min()):
        raise ValueError('Train and test approval cohorts overlap')
    preprocess=ColumnTransformer([
        ('numeric',Pipeline([('imputer',SimpleImputer(strategy='median')),('scale',StandardScaler())]),NUMERIC),
        ('categorical',Pipeline([('imputer',SimpleImputer(strategy='most_frequent')),('encode',OneHotEncoder(handle_unknown='ignore'))]),CATEGORICAL),
    ])
    classifier=Pipeline([('features',preprocess),('model',LogisticRegression(class_weight='balanced',max_iter=1000,random_state=42))])
    classifier.fit(train[NUMERIC+CATEGORICAL],train['default_target'])
    p=classifier.predict_proba(test[NUMERIC+CATEGORICAL])[:,1]
    predicted=(p>=0.5).astype(int)
    y=test['default_target']
    return {
        'purpose':'Historical resolved-loan classification only; not pre-approval deployment or a calibrated underwriting decision',
        'train_approval_years':[int(train['ApprovalFY'].min()),int(train['ApprovalFY'].max())],
        'test_approval_years':[int(test['ApprovalFY'].min()),int(test['ApprovalFY'].max())],
        'train_n':int(len(train)),'test_n':int(len(test)),
        'test_chargeoff_prevalence':round(float(y.mean()),6),
        'roc_auc':round(float(roc_auc_score(y,p)),6),
        'average_precision':round(float(average_precision_score(y,p)),6),
        'no_skill_average_precision':round(float(y.mean()),6),
        'precision_at_0_5':round(float(precision_score(y,predicted,zero_division=0)),6),
        'recall_at_0_5':round(float(recall_score(y,predicted,zero_division=0)),6),
        'balanced_accuracy_at_0_5':round(float(balanced_accuracy_score(y,predicted)),6),
        'brier_score':round(float(brier_score_loss(y,p)),6),
        'leakage_control':'Approval-era fields only; no DisbursementGross, charge-off date or MIS_Status predictors',
        'limitations':'Resolved-outcome selection, differing loan maturity and vintage shifts can bias performance; class-weighted probabilities are not calibrated.'
    }


def main(argv=None)->int:
    parser=argparse.ArgumentParser()
    parser.add_argument('--input',type=Path,default=ROOT/'data/raw/SBAnational.csv')
    parser.add_argument('--output',type=Path,default=ROOT/'reports/credit_temporal_validation.json')
    args=parser.parse_args(argv)
    source=pd.read_csv(args.input,low_memory=False)
    result=evaluate(source)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))
    return 0

if __name__=='__main__':raise SystemExit(main())
