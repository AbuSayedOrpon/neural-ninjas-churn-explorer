"""Churn Explorer - Streamlit app (UI follows the Stitch designs).
Run:  python -m streamlit run app.py"""
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from . import views as V
from .churn_lib import (ADDON_COLS, BAND_ORDER, explain, load_data, risk_group,
                       score_profile, train_models, what_if, welch_test)
from .ai_assistant import aggregate_facts, ask_groq
from .offers import draft_offer

st.set_page_config(page_title="Churn Explorer", page_icon="📉", layout="wide")
st.markdown(V.CSS, unsafe_allow_html=True)


@st.cache_data
def get_data():
    return load_data()


@st.cache_resource
def get_models():
    d, _ = load_data()
    return train_models(d)


df, is_sample = get_data()
models = get_models()
BASE = df["ChurnFlag"].mean() * 100


def show(html):
    st.markdown(html, unsafe_allow_html=True)


def plot(fig):
    try:
        st.plotly_chart(fig, width="stretch")
    except TypeError:  # older Streamlit
        st.plotly_chart(fig, use_container_width=True)


def seg(label, options, key):
    """Segmented control (falls back to horizontal radio on older Streamlit)."""
    if hasattr(st, "segmented_control"):
        v = st.segmented_control(label, options, key=key, selection_mode="single")
        return v if v is not None else options[0]
    return st.radio(label, options, key=key, horizontal=True)


def multi(label, options, key):
    if hasattr(st, "pills"):
        return st.pills(label, options, selection_mode="multi", key=key)
    return st.multiselect(label, options, key=key)


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    show(V.sidebar_html(models, df, is_sample))
    page = st.radio("Navigate", ["Explorer", "Statistical Test", "AI Analyst", "Score a Customer", "Model Details", "Data Quality"],
                    label_visibility="collapsed")

show(V.header_html(st.__version__))

# ================================================================= EXPLORER
if page == "Explorer":
    contracts = [c for c in V.CONTRACTS if c in set(df["Contract"])]
    FILTERS = {"f_contract": contracts, "f_tenure": BAND_ORDER,
               "f_net": sorted(df["InternetService"].unique()),
               "f_pay": sorted(df["PaymentMethod"].unique())}
    for k, v in FILTERS.items():
        st.session_state.setdefault(k, list(v))
    st.session_state.setdefault("f_addons", (0, 6))
    st.session_state.setdefault("f_svc", [])

    def reset_filters():
        for k, v in FILTERS.items():
            st.session_state[k] = list(v)
        st.session_state["f_addons"] = (0, 6)
        st.session_state["f_svc"] = []

    show(V.page_title("Explore customer cohorts", "Exploratory Cohort Intelligence", "INSTANT CROSS-FILTER"))

    with st.container(border=True):
        show('<div class="lab">Multi-factor segment slicers</div>')
        c = st.columns([1.2, 1.3, 1.2, 1.6, 1.2])
        with c[0]:
            multi("Contract type", FILTERS["f_contract"], "f_contract")
        with c[1]:
            multi("Tenure band", BAND_ORDER, "f_tenure")
        with c[2]:
            multi("Internet service", FILTERS["f_net"], "f_net")
        with c[3]:
            multi("Payment method", FILTERS["f_pay"], "f_pay")
        with c[4]:
            st.slider("Add-on bundle size", 0, 6, key="f_addons")
        with st.expander("Require specific add-on services"):
            st.multiselect("Customer has ALL of these add-ons", ADDON_COLS, key="f_svc")

    S = st.session_state
    lo, hi = S["f_addons"]
    mask = (df["Contract"].isin(S["f_contract"]) & df["TenureBand"].isin(S["f_tenure"])
            & df["InternetService"].isin(S["f_net"]) & df["PaymentMethod"].isin(S["f_pay"])
            & df["AddOnCount"].between(lo, hi))
    for svc in S["f_svc"]:
        mask &= df[svc] == "Yes"
    f = df[mask]

    active = len(f) != len(df)
    s1, s2, s3 = st.columns([3, 1, 1])
    s1.markdown(f"**Showing {len(f):,} of {len(df):,} customers** &nbsp;·&nbsp; Filters: "
                f"{'ACTIVE' if active else 'ALL'}")
    s2.button("Reset filters", on_click=reset_filters)
    s3.download_button("Export slice (.csv)", f.drop(columns=["TenureBand"]).to_csv(index=False),
                       "churn_slice.csv", "text/csv", disabled=f.empty)

    if f.empty:
        st.warning("No customers match these filters. Press Reset filters.")
        st.stop()

    for col, html in zip(st.columns(4), V.kpi_cards(f, BASE)):
        col.markdown(html, unsafe_allow_html=True)

    a, b = st.columns(2)
    with a, st.container(border=True):
        show(V.contract_html(f))
    with b, st.container(border=True):
        show(V.tenure_html(f))

    a, b = st.columns([1, 1.4])
    with a, st.container(border=True):
        show(V.payment_html(f))
    with b, st.container(border=True):
        show('<div class="hd" style="font-size:16px">Question 4 · Churn rate by add-on count</div>'
             '<div class="sub">Does churn fall as the number of add-ons rises?</div>')
        plot(V.addon_fig(f))
        show(V.addon_note(f))

    a, b = st.columns(2)
    with a, st.container(border=True):
        show(V.charges_html(f))
    with b, st.container(border=True):
        show(V.matrix_html(f))

    show(V.prescriptions_html(f))
    st.caption(f"Dataset: `telco_churn_cleaned.csv.gz` (processed workbook export)"
               " · Charges shown are observed amounts, not a future-loss forecast.")

# ============================================================ SCORE A CUSTOMER
elif page == "Statistical Test":
    show(V.page_title("Inference / group comparison", "Do monthly charges differ by churn status?", "WELCH TWO-SAMPLE T-TEST"))
    result = welch_test(df)
    if result is None:
        st.warning("The current data does not contain enough customers in both churn groups.")
    else:
        left = result["churned"]
        stayed = result["retained"]
        gap = float(left.mean() - stayed.mean())
        p_value = result["p"]
        # Welch confidence interval for the difference in means (churned - retained).
        from scipy import stats as scipy_stats
        import numpy as np
        se_left = left.std(ddof=1) / np.sqrt(len(left))
        se_right = stayed.std(ddof=1) / np.sqrt(len(stayed))
        se = float(np.sqrt(se_left**2 + se_right**2))
        df_welch = (se_left**2 + se_right**2) ** 2 / (
            se_left**4 / (len(left) - 1) + se_right**4 / (len(stayed) - 1))
        margin = float(scipy_stats.t.ppf(.975, df_welch) * se)
        ci_low, ci_high = gap - margin, gap + margin
        with st.container(border=True):
            st.markdown("#### Snapshot comparison")
            cols = st.columns(4)
            metrics = [("Churned customers", f"{len(left):,}", f"Mean ${left.mean():.2f}/month"),
                       ("Retained customers", f"{len(stayed):,}", f"Mean ${stayed.mean():.2f}/month"),
                       ("Mean charge gap", f"${gap:.2f}", "Churned minus retained"),
                       ("Two-sided p-value", "< 0.001" if p_value < .001 else f"{p_value:.3g}", "Welch test")]
            for col, (label, value, caption) in zip(cols, metrics):
                col.metric(label, value, help=caption)
            st.caption(f"95% Welch confidence interval for the mean difference: **${ci_low:.2f} to ${ci_high:.2f} per month**")

        chart_col, result_col = st.columns([1.2, 1])
        with chart_col, st.container(border=True):
            st.markdown("#### Mean monthly charges")
            import plotly.graph_objects as go
            means = [float(left.mean()), float(stayed.mean())]
            ses = [float(se_left), float(se_right)]
            fig = go.Figure(go.Bar(
                x=["Churned", "Retained"], y=means,
                error_y={"type": "data", "array": [1.96 * value for value in ses], "visible": True},
                marker_color=["#b9100b", "#2548e8"],
                text=[f"${value:.2f}" for value in means], textposition="outside",
                hovertemplate="%{x}<br>Mean: $%{y:.2f}/month<extra></extra>"))
            fig.update_layout(height=300, margin=dict(l=10, r=10, t=15, b=10),
                              yaxis_title="Monthly charge (USD)", showlegend=False,
                              paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            plot(fig)
            st.caption("Bars show group means; whiskers show approximate 95% confidence intervals for each mean.")
        with result_col, st.container(border=True):
            st.markdown("#### Interpretation")
            if p_value < .05:
                st.markdown(f"In this cleaned snapshot, customers marked as churned paid **${left.mean():.2f}/month on average**, versus **${stayed.mean():.2f}** for retained customers. The estimated difference is **${gap:.2f}/month** (95% CI ${ci_low:.2f}–${ci_high:.2f}; Welch t = {result['t']:.2f}; p = {p_value:.3g}).")
                st.success("The observed group difference is statistically significant at the 5% level.")
            else:
                st.markdown(f"The estimated mean difference is **${gap:.2f}/month** (95% CI ${ci_low:.2f}–${ci_high:.2f}; Welch t = {result['t']:.2f}; p = {p_value:.3g}).")
                st.info("The test does not show clear evidence of a mean difference at the 5% level.")
            st.warning("This is an association in a single, undated customer snapshot. It does not show that price causes churn or establish a future churn forecast.")
        st.caption("Method: two-sided independent-samples Welch t-test; unequal group variances are allowed.")

elif page == "AI Analyst":
    show(V.page_title("Aggregate-only assistant", "Ask the Churn Analyst", "LOCAL · OPENAI / GROQ OPTIONAL"))
    st.write("Explore cohort-level churn patterns in plain language. The assistant receives summary counts and averages only; customer IDs and row-level records are not sent.")
    a, b, c = st.columns(3)
    contracts = a.multiselect("Contract", sorted(df.Contract.unique()), default=sorted(df.Contract.unique()), key="ai_contract")
    tenure_bands = b.multiselect("Tenure band", BAND_ORDER, default=BAND_ORDER, key="ai_tenure")
    internet = c.multiselect("Internet service", sorted(df.InternetService.unique()), default=sorted(df.InternetService.unique()), key="ai_internet")
    ai_df = df[df.Contract.isin(contracts) & df.TenureBand.isin(tenure_bands) & df.InternetService.isin(internet)]
    if ai_df.empty:
        st.warning("No customers match these filters.")
    else:
        facts = aggregate_facts(ai_df)
        a1, a2, a3 = st.columns(3)
        a1.metric("Customers in cohort", f"{len(ai_df):,}")
        a2.metric("Observed churn", f"{ai_df.ChurnFlag.mean():.1%}")
        a3.metric("Mean monthly charge", f"${ai_df.MonthlyCharges.mean():.2f}")
        question = st.text_area("Question", placeholder="Which contract group has the highest observed churn, and how many customers are in that group?", max_chars=600, key="ai_question")
        if st.button("Generate AI answer", type="primary", disabled=not question.strip()):
            try:
                st.session_state["ai_answer"] = ask_groq(question.strip(), facts)
                st.session_state["ai_error"] = None
            except Exception as exc:
                st.session_state["ai_answer"] = None
                st.session_state["ai_error"] = str(exc)
        if st.session_state.get("ai_answer"):
            st.markdown(st.session_state["ai_answer"])
        elif st.session_state.get("ai_error"):
            st.info(st.session_state["ai_error"])
        else:
            top = pd.DataFrame(facts.get("churn_by_contract", []))
            if not top.empty:
                st.markdown("#### Local cohort snapshot")
                st.dataframe(top.rename(columns={"Contract":"Contract", "ChurnRate":"Churn rate (%)", "Customers":"Customers"}), hide_index=True, use_container_width=True)
                top_row = top.iloc[0]
                st.write(f"Within this selection, **{top_row['Contract']}** has the highest observed contract-level churn rate ({top_row['ChurnRate']:.1f}%, n = {int(top_row['Customers']):,}).")
        st.caption("Answers work locally without a key. Configure OPENAI_API_KEY to use OpenAI (preferred), or GROQ_API_KEY to use Groq. API requests contain the question and aggregate cohort facts only, never customer-level rows or IDs.")
        st.caption("Interpretation limit: this is an undated snapshot; patterns are associations, not causes or predictions.")

elif page == "Data Quality":
    show(V.page_title("Data provenance / validation", "Processed Dataset & Cleaning Log", "7,032 CLEANED ROWS"))
    log_path = str(Path(__file__).resolve().parent.parent / "cleaning_log.csv")
    dictionary_path = str(Path(__file__).resolve().parent.parent / "data_dictionary.csv")
    log = pd.read_csv(log_path)
    total_source = int(log["Rows before"].iloc[0])
    cleaned_rows = len(df)
    removed = total_source - cleaned_rows
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Original rows", f"{total_source:,}")
    c2.metric("Processed rows", f"{cleaned_rows:,}")
    c3.metric("Rows excluded", f"{removed:,}")
    c4.metric("Missing values in app data", f"{int(df.isna().sum().sum()):,}")
    st.markdown("#### Cleaning steps applied")
    st.dataframe(log, hide_index=True, use_container_width=True)
    st.markdown("#### Data scope and safeguards")
    st.markdown("""- The app reads only `telco_churn_cleaned.csv.gz`; the original/raw sheet and synthetic sample are not bundled.
- The supplied cleaned workbook contains 7,032 rows after required numeric-value validation; 11 incomplete rows were excluded.
- Tenure is used for lifecycle analysis. The data has no calendar timestamp, so a monthly trend cannot be supported.
- The app validates IDs, churn labels, numeric ranges and service categories when loading.
- AI Analyst transmits aggregate summaries only, never customer-level rows or IDs.""")
    st.download_button("Download cleaning log", log.to_csv(index=False), "cleaning_log.csv", "text/csv")
    if Path(dictionary_path).exists():
        st.markdown("#### Data dictionary")
        st.caption("Field names, data types, and the treatment applied in this processed dataset.")
        st.dataframe(pd.read_csv(dictionary_path), hide_index=True, use_container_width=True)

elif page == "Score a Customer":
    DEF = {"s_gender": "Female", "s_senior": "No", "s_partner": "No", "s_dep": "No",
           "s_contract": "Month-to-month", "s_pay": "Electronic check", "s_paper": True,
           "s_tenure": 2, "s_monthly": 89.5, "s_phone": "Yes", "s_lines": "No",
           "s_net": "Fiber optic", **{f"s_{a}": False for a in ADDON_COLS}}
    for k, v in DEF.items():
        st.session_state.setdefault(k, v)

    def reset_form():
        for k, v in DEF.items():
            st.session_state[k] = v
        st.session_state.pop("result", None)

    t1, t2 = st.columns([5, 1])
    with t1:
        show(V.page_title("Customer scoring studio / live inference",
                          "Explore a customer scenario and retention options"))
    t2.button("Reset form", on_click=reset_form)

    left, right = st.columns([1.35, 1])
    S = st.session_state
    NAMES = {"OnlineSecurity": ("Online Security", "Endpoint defense"),
             "OnlineBackup": ("Online Backup", "Cloud backup"),
             "DeviceProtection": ("Device Protection", "Hardware warranty"),
             "TechSupport": ("Tech Support", "24/7 priority desk"),
             "StreamingTV": ("Streaming TV", "IPTV channels"),
             "StreamingMovies": ("Streaming Movies", "VOD catalog")}

    with left, st.container(border=True):
        show('<div class="hd" style="font-size:18px;color:#002ec5">1. Account Demographics &amp; Plan Structure</div>')
        c1, c2 = st.columns(2)
        with c1:
            seg("Gender", sorted(df["gender"].unique()), "s_gender")
            seg("Partner present", ["Yes", "No"], "s_partner")
            st.selectbox("Contract agreement", V.CONTRACTS, key="s_contract")
        with c2:
            seg("Senior citizen", ["No", "Yes"], "s_senior")
            seg("Dependents present", ["Yes", "No"], "s_dep")
            st.selectbox("Payment method", sorted(df["PaymentMethod"].unique()), key="s_pay")
        st.toggle("Paperless billing enrolled", key="s_paper")
        c1, c2 = st.columns(2)
        c1.slider("Tenure (months)", 0, 72, key="s_tenure")
        c2.slider("Monthly charges ($)", 18.0, 120.0, step=0.5, key="s_monthly")
        total = S["s_tenure"] * S["s_monthly"]
        show(V._h(f'<div class="card flat"><div class="row"><div><div class="lab">Estimated total charges for demo</div>'
                  f'<div class="sub">Approximation: tenure × monthly charges; adjust with caution.</div></div>'
                  f'<div class="big" style="font-size:30px">${total:,.2f}</div></div></div>'))

        show('<div class="hd" style="font-size:18px;color:#002ec5;margin-top:14px">2. Network Services &amp; Value-Add Bundles</div>')
        c1, c2, c3 = st.columns(3)
        c1.selectbox("Phone service", ["Yes", "No"], key="s_phone")
        if S["s_phone"] == "No":
            c2.selectbox("Multiple lines", ["No phone service"], disabled=True, key="s_lines_off")
            lines = "No phone service"
        else:
            c2.selectbox("Multiple lines", ["No", "Yes"], key="s_lines")
            lines = S["s_lines"]
        c3.selectbox("Internet service", sorted(df["InternetService"].unique()), key="s_net",
                     format_func=lambda x: "No internet" if x == "No" else x)
        no_net = S["s_net"] == "No"
        show('<div class="lab" style="margin-top:6px">Security &amp; media add-ons'
             f'{" (disabled: no internet service)" if no_net else ""}</div>')
        addons = {}
        grid = st.columns(3)
        for i, svc in enumerate(ADDON_COLS):
            with grid[i % 3]:
                on = st.toggle(NAMES[svc][0], key=f"s_{svc}", disabled=no_net, help=NAMES[svc][1])
            addons[svc] = "No internet service" if no_net else ("Yes" if on else "No")

        if st.button("RUN REAL-TIME CHURN PREDICTION", type="primary"):
            profile = {"gender": S["s_gender"], "SeniorCitizen": 1 if S["s_senior"] == "Yes" else 0,
                       "Partner": S["s_partner"], "Dependents": S["s_dep"], "tenure": S["s_tenure"],
                       "PhoneService": S["s_phone"], "MultipleLines": lines,
                       "InternetService": S["s_net"], "Contract": S["s_contract"],
                       "PaperlessBilling": "Yes" if S["s_paper"] else "No",
                       "PaymentMethod": S["s_pay"], "MonthlyCharges": S["s_monthly"],
                       "TotalCharges": total, **addons}
            p = score_profile(models, profile)
            grp = risk_group(p["logit"])
            llm = draft_offer(profile, p["logit"], grp)
            S["result"] = {"profile": profile, "p": p, "group": grp, "llm": llm,
                           "ex": explain(models, profile),
                           "offers": what_if(models, profile, p["logit"])}

    with right:
        res = S.get("result")
        if not res:
            show(V._h('<div class="card"><div class="lab">Model inference output</div>'
                      '<div class="hd" style="font-size:20px;margin:6px 0">Waiting for a profile</div>'
                      '<div class="sub">Fill in the form and press <b>Run real-time churn prediction</b>. '
                      'The churn probability, the reasons and the retention offers appear here.</div></div>'))
        else:
            show(V.result_html(res["p"], BASE, res["ex"], models))
            show(V.offers_html(res["offers"], res["llm"]))
            brief = pd.DataFrame([{**res["profile"], "ChurnProbabilityLogReg": round(res["p"]["logit"], 4),
                                   "ChurnProbabilityTree": round(res["p"]["tree"], 4),
                                   "RiskGroup": res["group"],
                                   "Offers": " | ".join(o["title"] for o in res["offers"])}])
            st.download_button("Export customer brief (CSV)", brief.to_csv(index=False),
                               "customer_brief.csv", "text/csv")

# ================================================================ MODEL DETAILS
else:
    show(V.page_title("Model evaluation and explanation", "Model Architecture &amp; Evaluation Matrix",
                      "REPRODUCIBLE BASELINES"))
    show(V.model_insight_html(models))
    show('<div class="lab" style="margin:14px 0 6px">Model pipeline and held-out evaluation</div>')
    show(V.split_html(models))
    show(V.pipeline_html(models))
    show('<div style="height:10px"></div>')
    show(V.compare_html(models))
    show('<div style="height:10px"></div>')
    a, b = st.columns([1.7, 1])
    with a:
        show(V.coef_html(models))
    with b:
        show(V.tiers_html(models))
        with st.container(border=True):
            auc = models["metrics"]["Logistic regression"]["auc"]
            show(f'<div class="hd" style="font-size:16px">ROC curve</div><div class="sub">ROC-AUC: <b>{auc:.3f}</b> (0.5 = random guess)</div>')
            plot(V.roc_fig(models))
    card = {"model": "LogisticRegression(class_weight='balanced')", "seed": models["seed"],
            "environment": models["env"], "split": {"train": models["n_train"], "test": models["n_test"]},
            "metrics": models["metrics"],
            "top_risk_features": models["coefs"].head(3)["label"].tolist()}
    c1, c2 = st.columns([4, 1])
    c1.caption(f"Reproducibility: random_state={models['seed']} · {models['env']}")
    c2.download_button("Download model card (JSON)", json.dumps(card, indent=2), "model_card.json",
                       "application/json")
