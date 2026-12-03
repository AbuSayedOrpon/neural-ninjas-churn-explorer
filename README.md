# Neural Ninjas — Telecom Churn Explorer

[![Live demo](https://img.shields.io/badge/Live%20Demo-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://neural-ninjas-churn-explorer.streamlit.app/)

**Live app:** https://neural-ninjas-churn-explorer.streamlit.app/  ·  **GitHub:** https://github.com/AbuSayedOrpon/neural-ninjas-churn-explorer

Professional interactive dashboard and reproducible analysis using the supplied processed telecom churn data.

## Features
- Interactive customer explorer with five filters, cohort charts, KPIs, and CSV export.
- Welch statistical comparison with a clear association caveat.
- Optional aggregate-only AI Analyst; local fallback needs no API key.
- Customer profile scoring, baseline model evaluation, ROC-AUC, and model card.
- Data-quality page with cleaning log and data dictionary.

## Dataset
The project bundles only `data/telco_churn_cleaned.csv.gz`: 7,032 processed records. The cleaning log records 11 exclusions from the 7,043-row source. Raw workbook and synthetic data are excluded. This is an undated snapshot; tenure is not a calendar trend.

## Windows quick start
Install Python 3.11, extract the ZIP, then double-click `run_windows.bat`. The script builds `.venv`, installs `requirements.txt` including Plotly, verifies imports in that environment, and starts Streamlit with the same Python.

Manual commands:
```bat
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
The photographed `No module named 'plotly'` error means Plotly was missing from the Python environment used for launch. Use the launcher or the commands above; do not install Plotly into a different Python installation.

## Key results
- 7,032 customers; 1,869 churned; 26.58% observed rate.
- Month-to-month 42.7%; electronic check 45.3%; fiber optic 41.9%.
- Churned vs retained monthly-charge means: $74.44 vs $61.31; gap $13.13 (95% Welch CI $11.73–$14.54).
- Month-to-month + fiber: 54.6% (1,162 / 2,128).

## Optional AI
No key is bundled. Set `GROQ_API_KEY` only in local ignored Streamlit secrets or Streamlit Cloud Secrets. The AI page sends aggregate summaries and the question, not customer-level rows or IDs.

## Academic deliverables
See `notebook/` and `docs/` for the Jupyter notebook, 4–6-page report PDF, editable 12-minute PPTX and matching PDF, AI-use log, and contribution sheet. The fourth team member is not identified in supplied files; complete that name and obtain actual contribution/signature details before submission.
