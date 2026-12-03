# Project report summary

This project analyzes 7,032 processed telecom customer rows and presents results in an interactive Streamlit app. Overall observed churn is 26.58% (1,869). The app validates IDs, labels, numeric ranges, and categories; no raw workbook or synthetic sample is included. The dataset is undated, so tenure bands are lifecycle comparisons rather than calendar trends.

## Results
- Month-to-month contract: 42.7%; electronic check: 45.3%; fiber: 41.9%.
- Tenure-band rates: 47.7%, 28.7%, 20.4%, 9.5%.
- Monthly charge means: $74.44 churned vs $61.31 retained; difference $13.13; 95% Welch CI $11.73–$14.54; p=2.66e-72.
- Month-to-month + fiber: 54.6% (1,162/2,128).

## Limitations
This is an observational snapshot with no dates or follow-up; associations do not establish causality. Model estimates are educational baselines. Retention recommendations require controlled testing. Optional AI uses aggregate cohort facts only.

See `docs/project_report.pdf` for the detailed report. Live app: https://neural-ninjas-churn-explorer.streamlit.app/
