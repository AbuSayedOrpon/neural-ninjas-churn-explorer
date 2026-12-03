"""Answers to Questions 1-5 + the logistic-regression results.
Run:  python analysis.py"""
import pandas as pd
from scipy import stats
from .churn_lib import load_data, churn_rate_by, train_models, plain_words

pd.set_option("display.float_format", "{:.1f}".format)
df, is_sample = load_data()
if is_sample:
    print("!! Unexpected sample data loaded; use the bundled cleaned customer dataset.\n")

print("=== Q1. Churn rate ===")
print(f"Overall: {df.ChurnFlag.mean()*100:.1f}%  ({len(df)} customers)")
for col in ["Contract", "PaymentMethod", "InternetService"]:
    print(f"\nBy {col}:\n", churn_rate_by(df, col).to_string(index=False))

print("\n=== Q2. Churn by tenure band ===")
print(churn_rate_by(df, "TenureBand").to_string(index=False))

print("\n=== Q3. Monthly charges: churned vs stayed (Welch t-test) ===")
a = df.loc[df.ChurnFlag == 1, "MonthlyCharges"]
b = df.loc[df.ChurnFlag == 0, "MonthlyCharges"]
t, p = stats.ttest_ind(a, b, equal_var=False)
print(f"Mean churned: ${a.mean():.2f} | Mean stayed: ${b.mean():.2f} | t={t:.2f}, p={p:.3g}")
print("Plain words: " + (
    "p is tiny, so a gap this big would almost never happen by chance - the data shows an average charge difference between groups; this does not establish cause."
    if p < 0.05 else
    "p is not small, so the gap could easily be chance - no clear evidence of a difference."))

print("\n=== Q4. Churn by number of add-on services ===")
print(churn_rate_by(df, "AddOnCount").to_string(index=False))

print("\n=== Q5. Contract x Internet service pivot (churn rate %) ===")
pivot = df.pivot_table(index="Contract", columns="InternetService",
                       values="ChurnFlag", aggfunc="mean") * 100
print(pivot.to_string())
c, i = pivot.stack().idxmax()
grp = df[(df.Contract == c) & (df.InternetService == i)]
print(f"\nHighest-churn profile: {c} + {i} ({pivot.loc[c, i]:.1f}% churn, {len(grp)} customers)")
print(f"Monthly charges of customers marked as churned: ${grp.loc[grp.ChurnFlag==1,'MonthlyCharges'].sum():,.0f}")
print(f"Total monthly charges in this group:    ${grp.MonthlyCharges.sum():,.0f}")

print("\n=== Logistic regression ===")
m = train_models(df)
for name, r in m["metrics"].items():
    print(f"{name}: accuracy={r['accuracy']:.2f} recall={r['recall']:.2f} precision={r['precision']:.2f}")
print(plain_words(m["metrics"]["Logistic regression"]))
print("\nTop 3 features pushing churn risk UP:")
print(m["coefs"].head(3).to_string(index=False))
print("\nTop 3 features pushing risk DOWN:")
print(m["coefs"].tail(3).to_string(index=False))
