# Neural Ninjas — Telecom Churn Explorer

[![Live demo](https://img.shields.io/badge/Live%20Demo-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://neural-ninjas-churn-explorer.streamlit.app/)

**Live app:** https://neural-ninjas-churn-explorer.streamlit.app/  ·  **GitHub:** https://github.com/AbuSayedOrpon/neural-ninjas-churn-explorer

Professional interactive dashboard and reproducible analysis using the supplied processed telecom churn data.

## Features
- Interactive customer explorer with five filters, cohort charts, KPIs, and CSV export.
- Welch statistical comparison with a clear association caveat.
- Aggregate-only Analyst with useful local answers and optional Groq model enhancement.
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

## Analyst answers
The Analyst works without an API key using a local aggregate-only answer engine for cohort, segment, and charge questions. To enable model-generated text, add `OPENAI_API_KEY` to local ignored Streamlit secrets or Streamlit Cloud Secrets; OpenAI is preferred if both providers are set. You may optionally set `OPENAI_MODEL` (default: `gpt-6-luna`). Groq is also supported through `GROQ_API_KEY` and optional `GROQ_MODEL`. No key is bundled. API requests include the question and aggregate cohort facts only, never customer-level rows or IDs. API usage may incur charges.

For local Windows use, create `.streamlit/secrets.toml` with:
```toml
OPENAI_API_KEY = "your-new-secret-key"
```
Keep this file private and out of GitHub. On Streamlit Community Cloud, add the same key under the app's **Settings → Secrets**.

## Troubleshooting the Chrome display
The dashboard CSS sets the text font only on the page and app containers, so Streamlit's own icon font remains intact. If an older cached build still shows icon names as text, restart the app and hard-refresh Chrome with **Ctrl+Shift+R**. If Chrome shows a missing-package error, launch with `run_windows.bat`; it installs dependencies into the app's `.venv` before starting Streamlit.

## Academic deliverables
See `notebook/` and `docs/` for the Jupyter notebook, 4–6-page report PDF, editable 12-minute PPTX and matching PDF, AI-use log, and contribution sheet. The fourth team member is not identified in supplied files; complete that name and obtain actual contribution/signature details before submission.
