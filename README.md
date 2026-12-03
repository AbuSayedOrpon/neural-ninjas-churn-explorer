# Neural Ninjas · Telecom Churn Explorer

An interactive Streamlit presentation app built from the **cleaned customer-level Telco Churn dataset**. It explores observed churn patterns, compares charges by churn status, evaluates two baseline classifiers, and provides an optional aggregate-only AI analyst.

## Dataset used

- Source: IBM Telco Customer Churn sample (WA_Fn-UseC_-Telco-Customer-Churn).
- App data: `telco_churn_cleaned.csv.gz`, exported from the supplied `Cleaned Data` sheet.
- Records: **7,032 processed customers**. The workbook cleaning process excluded 11 records with missing required numeric values from the 7,043-row source.
- The ZIP includes the processed CSV, cleaning log, and data dictionary. It does **not** include the raw/source sheet or the synthetic sample CSV.
- The data is an undated snapshot. Use tenure bands rather than a calendar trend; associations do not establish causes or future outcomes.

## Features

- Cross-filtered cohort explorer for contract, tenure, internet service, payment method, and add-on count.
- KPI cards and charts with cohort counts and denominators, plus CSV export.
- Welch two-sample test comparing monthly charges of customers marked churned vs retained, with a plain-language association caveat.
- AI Analyst that sends the question and **aggregate cohort facts only** to Groq; customer rows and IDs are never sent. A local summary still works when no API key is configured.
- Customer scoring studio with logistic regression and decision tree estimates, feature explanations, and clearly labeled model-based intervention scenarios. Retention suggestions use local rules; individual profiles are not sent to an AI provider.
- Model evaluation, ROC curve, reproducibility details, JSON model card, cleaning log, and data dictionary.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The app loads the processed CSV bundled in the project root. It does not download raw data or silently switch to synthetic records.

## Optional AI setup

For the AI Analyst, create `.streamlit/secrets.toml` locally (this file is ignored by Git):

```toml
GROQ_API_KEY = "your-key"
GROQ_MODEL = "openai/gpt-oss-120b"
```

On Streamlit Community Cloud, add the same values in **App settings → Secrets**. Keep the key private. If no key is set, the app still shows its local cohort summary.

## Deploy on Streamlit Community Cloud

1. Upload this project folder to a GitHub repository you control.
2. Open [share.streamlit.io](https://share.streamlit.io/) and choose **Create app**.
3. Select the repository, branch, and `app.py` as the main file.
4. Deploy. Streamlit will assign a share URL ending in `.streamlit.app`; set any AI secret in the app settings.

A live URL can only be issued after the project is deployed from a GitHub repository in a Streamlit Community Cloud account. The project is prepared for that deployment; this ZIP itself does not create a hosted URL.

## Project structure

```text
app.py                 Streamlit pages and navigation
ai_assistant.py        Aggregate-only optional AI integration
churn_lib.py           Data checks, analysis helpers, and model pipeline
views.py               Reusable dashboard visual components
offers.py               Local rule-based retention suggestions
analysis.py             Reproducible Q1–Q5 command-line analysis
telco_churn_cleaned.csv.gz
cleaning_log.csv
data_dictionary.csv
requirements.txt
```

## Method and presentation notes

- Train/test split: stratified 75/25, random seed 42.
- Models: balanced logistic regression and a depth-limited decision tree.
- Report precision, recall, F1, accuracy, ROC-AUC, and confusion counts together; accuracy alone hides the cost of false positives and false negatives.
- The customer scorer uses a demo estimate for total charges (`tenure × monthly charges`). It is an illustrative input, not a verified customer bill.
- Offer re-scoring is an observational model scenario, not a measured treatment effect.
- AI text is optional and should be reviewed before a class presentation.
