"""Privacy-conscious aggregate AI helper for Churn Explorer."""
import json
import os

import pandas as pd

from .churn_lib import churn_rate_by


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


def _local_answer(question: str, facts: dict) -> str:
    """Answer common cohort questions locally using aggregate facts only."""
    q = question.casefold()
    groups = [
        ("contract", facts.get("churn_by_contract", []), "Contract"),
        ("tenure", facts.get("churn_by_tenure_band", []), "TenureBand"),
        ("payment", facts.get("churn_by_payment_method", []), "PaymentMethod"),
        ("internet", facts.get("churn_by_internet_service", []), "InternetService"),
    ]
    if facts.get("customers", 0) == 0:
        return "No customers match these filters. Expand the cohort filters and ask again."

    requested = next((item for item in groups if item[0] in q), None)
    wants_low = any(word in q for word in ("lowest", "least", "smallest", "minimum", "low churn"))
    wants_compare = any(word in q for word in ("compare", "difference", "vs", "versus", "higher", "lower"))
    if requested:
        label, rows, key = requested
        if rows:
            ranked = sorted(rows, key=lambda row: float(row.get("ChurnRate", row.get("churn_rate", 0))))
            chosen = ranked[0] if wants_low else ranked[-1]
            rate = float(chosen.get("ChurnRate", chosen.get("churn_rate", 0)))
            count = int(chosen.get("Customers", chosen.get("customers", 0)))
            category = chosen.get(key, "Selected segment")
            adjective = "lowest" if wants_low else "highest"
            answer = f"Among the selected {label} groups, **{category}** has the {adjective} observed churn rate: **{rate:.1f}%** ({count:,} customers)."
            if wants_compare and len(ranked) > 1:
                other = ranked[0] if not wants_low else ranked[-1]
                other_rate = float(other.get("ChurnRate", other.get("churn_rate", 0)))
                other_name = other.get(key, "the comparison group")
                answer += f" The range across these groups is **{abs(rate - other_rate):.1f} percentage points**, from {other_name} ({other_rate:.1f}%) to {category} ({rate:.1f}%)."
            return answer + " These are observed associations in this filtered, undated snapshot; they do not establish cause or predict future churn."

    churned = facts.get("churned_customers", 0)
    total = facts.get("customers", 0)
    rate = facts.get("churn_rate_pct", 0)
    if "charge" in q or "price" in q or "bill" in q:
        a = facts.get("average_monthly_charge_churned_usd")
        b = facts.get("average_monthly_charge_retained_usd")
        if a is not None and b is not None:
            return (f"In this selected cohort, observed churned customers averaged **${a:.2f}/month**, compared with **${b:.2f}/month** for retained customers (a ${a-b:.2f} difference). "
                    "This is an association in an undated snapshot, not evidence that price caused churn.")
    return (f"The filtered cohort contains **{total:,} customers**, including **{churned:,} marked as churned** ({rate:.2f}%). "
            "For segment detail, ask about contract, tenure, payment method, internet service, or monthly charges. "
            "These results describe an undated snapshot and do not establish causes or future predictions.")


def ask_groq(question: str, facts: dict) -> str:
    """Use OpenAI, then Groq, when configured; otherwise answer locally."""
    openai_key = _get_secret("OPENAI_API_KEY")
    groq_key = _get_secret("GROQ_API_KEY")
    system_prompt = (
        "You are a careful telecom churn analysis assistant. Answer only from the supplied aggregate facts. "
        "Do not invent figures, imply causation, or claim that a static snapshot predicts the future. "
        "Mention denominators when relevant, explain uncertainty in plain language, and keep the response concise. "
        "The facts contain no customer-level records or identifiers."
    )
    user_prompt = "Question: " + question[:600] + "\n\nAggregate facts (JSON):\n" + json.dumps(facts, ensure_ascii=False)
    if openai_key:
        from openai import OpenAI
        client = OpenAI(api_key=openai_key, timeout=30.0, max_retries=1)
        response = client.responses.create(
            model=_get_secret("OPENAI_MODEL") or "gpt-6-luna",
            instructions=system_prompt,
            input=user_prompt,
            max_output_tokens=500,
        )
        return (response.output_text or "No response was returned.").strip()
    if not groq_key:
        return _local_answer(question, facts)
    from openai import OpenAI
    model = _get_secret("GROQ_MODEL") or "openai/gpt-oss-120b"
    client = OpenAI(api_key=groq_key, base_url="https://api.groq.com/openai/v1", timeout=30.0, max_retries=1)
    response = client.chat.completions.create(
        model=model,
        temperature=0.2,
        max_tokens=500,
        messages=[
            {"role": "system", "content": (
                system_prompt
            )},
            {"role": "user", "content": user_prompt},
        ],
    )
    return (response.choices[0].message.content or "No response was returned.").strip()
