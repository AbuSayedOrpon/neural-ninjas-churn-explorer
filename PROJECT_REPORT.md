# Project Upgrade Report — Neural Ninjas Telecom Churn Explorer

## Summary

The uploaded `churn_explorer` project was upgraded into a presentation-ready, deployable Streamlit dashboard. It now uses the earlier supplied **cleaned customer-level dataset** and does not include the workbook's raw/original data sheet or the project's synthetic sample data.

## Data source and processing

- Source workbook: `Final_Telco_Customer_Churn_Cleaned.xlsx`.
- The app dataset was exported only from its `Cleaned Data` sheet to `telco_churn_cleaned.csv.gz`.
- **7,032 processed customer rows** are included. The cleaning log records 7,043 source records and 11 exclusions for missing required numeric values.
- `cleaning_log.csv` and `data_dictionary.csv` are included for presentation and review.
- The raw/source sheet, synthetic sample CSV, and sample-data generator were removed from the app package.
- Loader checks now stop on missing columns, duplicate or missing customer IDs, invalid churn labels, nonnumeric or missing required numeric values, invalid tenure/charges, and unexpected add-on categories. The app no longer silently falls back to synthetic data.

## Project comparison and features adopted

The two earlier Olist project references were used as design and analysis examples. The churn app now follows their strengths where they fit the dataset:

- Clear, interactive cohort filters and a polished KPI-led dashboard.
- A dedicated **Statistical Test** page with group counts, means, Welch's t-test, and an explicit association-not-causation explanation.
- An **AI Analyst** for plain-language questions over aggregate cohort statistics.
- A **Data Quality** page showing the supplied cleaning steps, row counts, data scope, and dictionary.
- CSV export for filtered cohorts and the model card export for reproducibility.

Olist-specific state, delivery-route, seller, and date-trend features were not copied because the telco dataset has no matching logistics fields or calendar date. Tenure bands are used for customer-lifecycle comparisons instead.

## Flaws corrected

1. **Synthetic data was the default fallback.** Removed the synthetic CSV and generator; the app loads the bundled processed dataset only and reports an error if it is missing.
2. **The previous scorer could send an individual customer profile to an AI provider.** The customer scoring page now uses local rule-based suggestions. The optional AI page sends only the user's question and aggregate counts/averages; no row-level record or customer ID is sent.
3. **Revenue wording implied a forecast.** Replaced “revenue at risk”/“MRR at risk” with “charges for observed churners” or similarly explicit labels. These are charges in the snapshot, not forecast losses.
4. **Intervention scores could read like proven offer effects.** Re-labelled them as hypothetical model scenarios and stated they are not causal or measured treatment effects.
5. **Data loading was permissive.** Added strict structural, label, numeric, category, and range checks. Invalid values stop the app instead of being quietly coerced.
6. **The original cleaned dataset was not wired into the app.** The processed workbook rows are now the single bundled source for dashboard metrics and model training.

## Results from the bundled processed dataset

- Customers: **7,032**; churned: **1,869**; observed churn rate: **26.58%**.
- Average monthly charge: **$74.44** for the churned group and **$61.31** for the retained group.
- Welch test: **t = 18.34**, **p ≈ 2.66 × 10⁻⁷²**. This supports a difference in group means in this snapshot; it does not establish that higher charges cause churn.
- Highest contract × internet profile: **Month-to-month + Fiber optic**, **54.6% observed churn** among **2,128** customers.
- Held-out logistic regression: **73.3% accuracy**, **79.7% recall**, **49.9% precision**, **0.840 ROC-AUC**.
- Held-out decision tree: **71.0% accuracy**, **84.6% recall**, **47.5% precision**, **0.824 ROC-AUC**.

The model uses a stratified 75/25 split and seed 42. Recall is useful for finding more churners, while the lower precision means many customers flagged by the model did not churn. Present both sides of that tradeoff. Model scores are educational estimates, not a validated operational forecast.

## Presentation flow (about 4 minutes)

1. **Question (20 sec):** “Our project explores which customer groups have higher observed churn in the supplied telecom snapshot.”
2. **Data and cleaning (40 sec):** Show the Data Quality page. Explain that 7,043 source rows became 7,032 validated records after 11 incomplete records were excluded; the app uses only the processed CSV.
3. **Explore the drivers (60 sec):** In Explorer, filter by contract and tenure. Point out the 42.7% month-to-month churn rate and the decreasing pattern across tenure bands. Mention the denominator counts.
4. **Compare groups (40 sec):** Show the Statistical Test page. Explain the mean-charge difference and p-value, then clearly say this is association, not proof of cause.
5. **Show the model (60 sec):** Open Model Details; compare recall, precision, and ROC-AUC for logistic regression and the decision tree. Explain why recall and precision must be considered together.
6. **Demonstrate the app (40 sec):** Change one cohort filter, show the KPIs/charts update, and download a CSV. Optionally show AI Analyst only if a Groq key has been configured.
7. **Close (20 sec):** “These results help us prioritize groups for further testing. A controlled retention experiment would be needed to show whether any offer actually reduces churn.”

## Live demo status

The project is prepared for Streamlit Community Cloud, and setup steps are in `README.md`. A public `.streamlit.app` URL cannot be created from this ZIP alone: Streamlit Cloud requires the app files to be published in a GitHub repository and deployed through an account. No GitHub repository or signed-in GitHub CLI is currently connected in this workspace. After the project is uploaded to a repository and deployed, Streamlit will issue the one-click public app URL. The optional AI answer also needs a private `GROQ_API_KEY` secret in the Streamlit settings.

## How to get the one-click Streamlit link

1. Create a GitHub repository you control and upload the contents of the ZIP (not the ZIP file itself).
2. Sign in at [Streamlit Community Cloud](https://share.streamlit.io/), create an app from that repository, and select `app.py` on the `main` branch.
3. Add `GROQ_API_KEY` and optionally `GROQ_MODEL` under the app's Secrets settings if you want AI answers; keep the key out of GitHub.
4. After deployment, copy the URL Streamlit assigns ending in `.streamlit.app`. That is the one-click demo link to open during your presentation.

## Validation performed

- Python syntax compilation passed for the project modules.
- Data loading check passed: 7,032 rows, zero missing values in the loaded table, and no duplicate customer IDs.
- Q1–Q5 analysis and both model-training pipelines completed against the bundled cleaned CSV.
- Aggregate AI context serialized without including row-level records.
- Full Streamlit UI/browser validation was not possible in this environment because Streamlit and Plotly are not installed here; the deployment requirements are declared in `requirements.txt`.

## Design references

- [Olist operations dashboard repository](https://github.com/D-L2001/olist-operations-dashboard)
- [Olist live Streamlit dashboard](https://olist-operations-dashboard.streamlit.app/)
- [Earlier cleaned telco workbook](https://chatgpt.com/library?file_id=libfile_1acbf0945dec8191927ba20e38da1585&account_id=personal)
