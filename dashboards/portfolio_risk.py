"""Historical SBA portfolio case-study dashboard.

Overview and model views use explicitly dated, aggregated verification reports.
The warehouse view is optional; no bank, loan, borrower or raw fields are shown.
"""
from __future__ import annotations
import json
import os
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env')
VERIFY = ROOT / 'docs/verification'

st.set_page_config(page_title='SBA | Historical Quality & Risk', layout='wide', page_icon='📊')
st.markdown('''<style>
  .block-container {max-width: 1250px; padding-top: 2.2rem}
  h1,h2,h3 {letter-spacing: -0.025em}
  div[data-testid="stMetric"] {background: #10263c; border: 1px solid #24445f; border-radius: 14px; padding: 14px 18px;}
  div[data-testid="stMetricLabel"] {color: #b7c9d9}
  div[data-testid="stMetricValue"] {color: #45ddcf}
</style>''', unsafe_allow_html=True)

@st.cache_data

def report(name: str) -> dict:
    path = VERIFY / name
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        st.error(f'Missing aggregate verification report: {path}')
        st.stop()

quality = report('credit_quality_audit.json')
model = report('credit_temporal_validation.json')
flags = quality['review_flags_nonexclusive']

st.caption('INDEPENDENT PORTFOLIO STUDY  /  HISTORICAL SBA LOANS')
st.title('Credit portfolio | Quality & risk analytics')
st.write('Distinguishing genuine integrity exceptions from ambiguous codes, and testing resolved-loan classification across later approval years.')
st.info('**Scope:** historical analytical research, not a live credit decision system. The numbers on the first three tabs are verified aggregate source results, not counts from a connected production database.')

overview, audit, classification, warehouse = st.tabs(['Overview', 'Data-quality review', 'Temporal model', 'Warehouse (optional)'])
with overview:
    a,b,c,d=st.columns(4)
    a.metric('Source rows', f"{quality['raw_records']:,}")
    b.metric('Auto-quarantined¹', f"{quality['quarantined_records']:,}")
    c.metric('Revolving-code review flags', f"{flags['unrecognized_or_missing_revolving_credit_code']:,}")
    d.metric('Unknown NAICS review flags', f"{flags['unknown_or_missing_naics']:,}")
    st.caption('¹ Under narrow structural rules only. Zero exclusions ≠ every record is correct. Review flags can overlap.')
    st.markdown('### What the audit supports')
    st.write('The original quarantine policy rejected many uncertain values as invalid. The revised implementation retains them as review cases, and separates evidence about source quality from assumptions requiring a data dictionary.')
    st.markdown('### Analysis pipeline')
    st.code('Public historical CSV → explicit quality / review rules → SQL warehouse → approval-year model holdout → descriptive reporting',language='text')
with audit:
    st.subheader('Review-only findings')
    labels={
      'unrecognized_or_missing_revolving_credit_code':'Revolving-credit value',
      'unknown_or_missing_naics':'Unknown NAICS group',
      'sba_guarantee_exceeds_amount_disbursed_review_only':'Guarantee > disbursed amount',
      'missing_bank_state_review_only':'Missing bank state',
    }
    frame=pd.DataFrame({'Review flag':[labels[k] for k in labels], 'Records':[flags[k] for k in labels]})
    chart=px.bar(frame.sort_values('Records'),x='Records',y='Review flag',orientation='h',text='Records',
                 color_discrete_sequence=['#45c9c0'])
    chart.update_layout(height=330,margin=dict(l=0,r=10,t=10,b=0),showlegend=False,
                        xaxis_title='Records flagged (categories overlap)',yaxis_title='')
    st.plotly_chart(chart,use_container_width=True)
    st.caption('These are counts flagged for interpretation, not proven errors. A record can appear in multiple rows. The original 442,466 rejection count is a superseded policy result.')
    st.markdown('**Audit policy:** ' + quality['policy'])
with classification:
    a,b,c,d=st.columns(4)
    a.metric('Later-cohort ROC-AUC', f"{model['roc_auc']:.4f}")
    b.metric('Average precision', f"{model['average_precision']:.4f}")
    c.metric('Positive-class prevalence', f"{model['no_skill_average_precision']:.4f}")
    d.metric('Held-out resolved loans', f"{model['test_n']:,}")
    perf=pd.DataFrame({'Metric':['Average precision','Class prevalence'], 'Value':[model['average_precision'],model['no_skill_average_precision']]})
    fig=px.bar(perf,x='Metric',y='Value',text='Value',color='Metric',color_discrete_sequence=['#45c9c0','#6ca8de'])
    fig.update_traces(texttemplate='%{y:.3f}',textposition='outside')
    fig.update_layout(showlegend=False, yaxis_range=[0,1],margin=dict(l=0,r=0,t=18,b=0),height=290)
    st.plotly_chart(fig,use_container_width=True)
    st.write(f"Earlier approval years {model['train_approval_years'][0]}–{model['train_approval_years'][1]} (n={model['train_n']:,}) were used for training; later years {model['test_approval_years'][0]}–{model['test_approval_years'][1]} (n={model['test_n']:,}) were held out.")
    st.warning('Resolved-loan selection, different maturities, historical macroeconomic shocks and uncalibrated class-weighted probabilities limit any operational interpretation. ROC-AUC is ranking performance—not expected financial value or current credit risk.')
with warehouse:
    st.subheader('Historical sector SQL results')
    st.caption('Requires a separately rebuilt, local PostgreSQL database; its resolved-loan denominator differs from the complete source audit.')
    try:
        import psycopg2
        with psycopg2.connect(dbname=os.getenv('DB_NAME'),user=os.getenv('DB_USER'),
             password=os.getenv('DB_PASSWORD',os.getenv('DB_PASS','')),host=os.getenv('DB_HOST','localhost'),
             port=os.getenv('DB_PORT','5432'),connect_timeout=5) as conn:
            sql='''SELECT COALESCE(ds.sector_description,'Unknown sector') AS sector,
                COUNT(*) AS loans, SUM(CASE WHEN f.loan_status='CHGOFF' THEN 1 ELSE 0 END) AS chargeoffs
                FROM fact_credit_portfolio f LEFT JOIN dim_sectors ds ON f.sector_id=ds.sector_id
                WHERE f.loan_status IN ('P I F','CHGOFF')
                GROUP BY 1 ORDER BY loans DESC LIMIT 25'''
            rows=pd.read_sql_query(sql,conn)
        if rows.empty:st.warning('The local fact table has no resolved-loan observations.')
        else:
            rows['chargeoff_share_pct']=100*rows['chargeoffs']/rows['loans']
            st.dataframe(rows,hide_index=True,use_container_width=True)
            fig=px.bar(rows.nlargest(15,'loans'),x='sector',y='chargeoff_share_pct',color='loans',
                       title='Historical share of resolved loans charged off — descriptive only')
            fig.update_layout(xaxis_tickangle=-35,height=440)
            st.plotly_chart(fig,use_container_width=True)
    except Exception as exc:
        st.warning('The optional local PostgreSQL warehouse is not connected. The verified source-only tabs above remain available.')
        st.caption('For database setup, follow docs/LOCAL_RUN_AND_DASHBOARD.md. Technical detail: '+type(exc).__name__)

st.divider()
st.caption('Audit scope: December 2026 reproducibility review. Source-level data remain local; displayed values are aggregate educational results. See docs/case_study.md.')
