"""Privacy-conscious aggregate AI helper for Churn Explorer."""
import json
import os

import pandas as pd

from churn_lib import churn_rate_by


def aggregate_facts(df: pd.DataFrame) -> dict:
    """Return compact group-level statistics only; never include customer rows or IDs."""
    n = len(df)
    if not n:
        return {"customers": 0, "message": "No customers match the selected filters."}
    churned = df.loc[df.ChurnFlag.eq(1)]
    by_contract = churn_rate_by(df, "Contract")
    by_tenure = churn_rate_by(df, "TenureBand")
    by_payment = churn_rate_by(df, "PaymentMethod")
    by_internet = churn_rate_by(df, "InternetService")
    def ranked(table, key, limit=5):
        return table.sort_values("ChurnRate", ascending=False).head(limit).to_dict(orient="records")
    profile = df.groupby(["Contract", "InternetService"], observed=True).agg(
        customers=("ChurnFlag", "size"), churn_rate=("ChurnFlag", "mean")
    ).reset_index()
    profile["churn_rate"] = (profile["churn_rate"] * 100).round(2)
    return {
        "customers": n,
        "churned_customers": int(churned.shape[0]),
        "churn_rate_pct": round(float(df.ChurnFlag.mean() * 100), 2),
        "average_monthly_charge_all_usd": round(float(df.MonthlyCharges.mean()), 2),
        "average_monthly_charge_churned_usd": round(float(churned.MonthlyCharges.mean()), 2) if len(churned) else None,
        "average_monthly_charge_retained_usd": round(float(df.loc[df.ChurnFlag.eq(0), "MonthlyCharges"].mean()), 2) if (~df.ChurnFlag.eq(1)).any() else None,
        "churn_by_contract": ranked(by_contract, "Contract"),
        "churn_by_tenure_band": by_tenure.to_dict(orient="records"),
        "churn_by_payment_method": ranked(by_payment, "PaymentMethod"),
        "churn_by_internet_service": ranked(by_internet, "InternetService"),
        "contract_and_internet_profiles": profile.sort_values("churn_rate", ascending=False).head(9).to_dict(orient="records"),
        "scope_note": "Single undated customer snapshot; group differences are associations, not causes or future predictions.",
    }


def _get_secret(name):
    value = os.getenv(name)
    if value:
        return value
    try:
        import streamlit as st
        return st.secrets.get(name)
    except Exception:
        return None


def ask_groq(question: str, facts: dict) -> str:
    """Send the user's question and aggregate facts only to an optional Groq endpoint."""
    api_key = _get_secret("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not configured. Add it to Streamlit secrets to enable the optional AI response.")
    from openai import OpenAI
    model = _get_secret("GROQ_MODEL") or "openai/gpt-oss-120b"
    client = OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1", timeout=30.0, max_retries=1)
    response = client.chat.completions.create(
        model=model,
        temperature=0.2,
        max_tokens=500,
        messages=[
            {"role": "system", "content": (
                "You are a careful telecom churn analysis assistant. Answer only from the supplied aggregate facts. "
                "Do not invent figures, imply causation, or claim that a static snapshot predicts the future. "
                "Mention denominators when relevant, explain uncertainty in plain language, and keep the response concise. "
                "The facts contain no customer-level records or identifiers."
            )},
            {"role": "user", "content": "Question: " + question[:600] + "\n\nAggregate facts (JSON):\n" + json.dumps(facts, ensure_ascii=False)},
        ],
    )
    return (response.choices[0].message.content or "No response was returned.").strip()
