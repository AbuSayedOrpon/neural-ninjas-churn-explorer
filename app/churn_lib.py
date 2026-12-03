"""Shared data + model code for the Churn Explorer project."""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
import platform

import sklearn
from scipy import stats
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score, precision_score,
                             recall_score, roc_auc_score, roc_curve)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
PROCESSED_CSV = DATA_DIR / "telco_churn_cleaned.csv.gz"

ADDON_COLS = ["OnlineSecurity", "OnlineBackup", "DeviceProtection",
              "TechSupport", "StreamingTV", "StreamingMovies"]
BAND_ORDER = ["0-12", "13-24", "25-48", "49+"]
NUMERIC = ["tenure", "MonthlyCharges", "TotalCharges", "SeniorCitizen"]
CATEGORICAL = ["gender", "Partner", "Dependents", "PhoneService", "MultipleLines",
               "InternetService"] + ADDON_COLS + ["Contract", "PaperlessBilling",
                                                   "PaymentMethod"]


# ---------- Q2: tenure bands ----------
def tenure_band(months):
    """Group tenure (in months) into bands: 0-12, 13-24, 25-48, 49+."""
    if months <= 12:
        return "0-12"
    if months <= 24:
        return "13-24"
    if months <= 48:
        return "25-48"
    return "49+"


# ---------- data loading ----------
def load_data(path=None):
    """Load and validate the versioned, cleaned customer-level CSV only."""
    source = Path(path) if path else PROCESSED_CSV
    if not source.exists():
        raise FileNotFoundError(f"Processed dataset not found: {source}")
    df = pd.read_csv(source)
    required = ["customerID", "gender", "SeniorCitizen", "Partner", "Dependents", "tenure",
                "PhoneService", "MultipleLines", "InternetService", *ADDON_COLS, "Contract",
                "PaperlessBilling", "PaymentMethod", "MonthlyCharges", "TotalCharges", "Churn"]
    missing = sorted(set(required) - set(df.columns))
    if missing:
        raise ValueError(f"Processed dataset is missing required columns: {missing}")
    if (df["customerID"].isna().any() or df["customerID"].astype(str).str.strip().eq("").any()
            or not df["customerID"].is_unique):
        raise ValueError("Processed dataset must contain one nonblank row per unique customerID.")
    if not df["Churn"].isin(["Yes", "No"]).all():
        raise ValueError("Churn must contain only Yes and No.")
    for col in ["SeniorCitizen", "tenure", "MonthlyCharges", "TotalCharges"]:
        df[col] = pd.to_numeric(df[col], errors="raise")
    numeric = df[["SeniorCitizen", "tenure", "MonthlyCharges", "TotalCharges"]]
    if numeric.isna().any().any() or not np.isfinite(numeric.to_numpy(dtype=float)).all():
        raise ValueError("Processed dataset has missing or non-finite required numeric values.")
    if not df["tenure"].mod(1).eq(0).all():
        raise ValueError("Tenure must be a whole number of months.")
    if not df["SeniorCitizen"].isin([0, 1]).all():
        raise ValueError("SeniorCitizen must use the documented 0/1 values.")
    if (df["tenure"] < 0).any() or (df["MonthlyCharges"] < 0).any() or (df["TotalCharges"] < 0).any():
        raise ValueError("Tenure and charge values cannot be negative.")
    if not df["tenure"].between(0, 72).all():
        raise ValueError("Tenure must be between 0 and 72 months.")
    for col in ADDON_COLS:
        if not df[col].isin(["Yes", "No", "No internet service"]).all():
            raise ValueError(f"Unexpected category in {col}.")
    df["ChurnFlag"] = df["Churn"].eq("Yes").astype(int)
    df["TenureBand"] = pd.Categorical(df["tenure"].apply(tenure_band), categories=BAND_ORDER, ordered=True)
    df["AddOnCount"] = (df[ADDON_COLS] == "Yes").sum(axis=1)
    return df, False


def churn_rate_by(df, col):
    out = (df.groupby(col, observed=True)["ChurnFlag"].agg(["mean", "count"])
             .reset_index())
    out["ChurnRate"] = out["mean"] * 100
    return out.rename(columns={"count": "Customers"})[[col, "ChurnRate", "Customers"]]


def kpis(df):
    churned = df[df["ChurnFlag"] == 1]
    return {
        "customers": len(df),
        "churn_rate": df["ChurnFlag"].mean() * 100 if len(df) else 0.0,
        # Observed monthly charges for customers marked as churned; not a forecast
        "churned_monthly_charges": churned["MonthlyCharges"].sum(),
    }


# ---------- models ----------
def _preprocessor():
    return ColumnTransformer([
        ("num", StandardScaler(), NUMERIC),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
    ])


def risk_group(p):
    if p >= 0.60:
        return "High"
    if p >= 0.30:
        return "Medium"
    return "Low"


def pretty_feature(name):
    nums = {"tenure": "Tenure (months)", "MonthlyCharges": "Monthly charges",
            "TotalCharges": "Total charges", "SeniorCitizen": "Senior citizen"}
    if name in nums:
        return nums[name]
    for col in CATEGORICAL:
        if name.startswith(col + "_"):
            val = name[len(col) + 1:]
            if col == "Contract":
                return f"{val} contract"
            if col == "InternetService":
                return "No internet service" if val == "No" else f"{val} internet"
            if col == "PaymentMethod":
                return f"{val} payment"
            return f"{col}: {val}"
    return name


def _evaluate(model, X_te, y_te):
    proba = model.predict_proba(X_te)[:, 1]
    pred = (proba >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_te, pred).ravel()
    return {"accuracy": accuracy_score(y_te, pred), "recall": recall_score(y_te, pred),
            "precision": precision_score(y_te, pred), "f1": f1_score(y_te, pred),
            "auc": roc_auc_score(y_te, proba),
            "tp": int(tp), "fp": int(fp), "fn": int(fn), "tn": int(tn)}, proba


def train_models(df, seed=42):
    X = df[NUMERIC + CATEGORICAL]
    y = df["ChurnFlag"]
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=seed)

    logit = Pipeline([("pre", _preprocessor()),
                      ("clf", LogisticRegression(max_iter=2000, class_weight="balanced"))])
    tree = Pipeline([("pre", _preprocessor()),
                     ("clf", DecisionTreeClassifier(max_depth=5, min_samples_leaf=30,
                                                    class_weight="balanced",
                                                    random_state=seed))])
    results, probas = {}, {}
    for name, model in [("Logistic regression", logit), ("Decision tree", tree)]:
        model.fit(X_tr, y_tr)
        results[name], probas[name] = _evaluate(model, X_te, y_te)

    names = [n.split("__", 1)[1] for n in logit.named_steps["pre"].get_feature_names_out()]
    coefs = (pd.DataFrame({"feature": names, "coef": logit.named_steps["clf"].coef_[0]})
               .sort_values("coef", ascending=False).reset_index(drop=True))
    coefs["odds_ratio"] = np.exp(coefs["coef"])
    coefs["label"] = coefs["feature"].map(pretty_feature)

    fpr, tpr, _ = roc_curve(y_te, probas["Logistic regression"])
    p_all = logit.predict_proba(X)[:, 1]
    groups = pd.Series(p_all).map(risk_group)
    tiers = {g: int((groups == g).sum()) for g in ["High", "Medium", "Low"]}

    return {"logit": logit, "tree": tree, "metrics": results, "coefs": coefs,
            "n_total": len(df), "n_train": len(X_tr), "n_test": len(X_te),
            "n_train_pos": int(y_tr.sum()), "n_test_pos": int(y_te.sum()),
            "n_features": len(names), "roc": (fpr, tpr), "tiers": tiers, "seed": seed,
            "env": f"Python {platform.python_version()} \u00b7 scikit-learn {sklearn.__version__}"}


def plain_words(metrics):
    """Accuracy and recall in plain language."""
    acc, rec = metrics["accuracy"], metrics["recall"]
    return (f"The model is right for about {acc*10:.1f} of every 10 customers, and it "
            f"finds {rec*10:.1f} of every 10 customers who actually leave.")


def score_profile(models, profile: dict):
    row = pd.DataFrame([profile])[NUMERIC + CATEGORICAL]
    return {"logit": float(models["logit"].predict_proba(row)[0, 1]),
            "tree": float(models["tree"].predict_proba(row)[0, 1])}


def explain(models, profile: dict):
    """Per-customer log-odds contribution of every feature (coef x scaled value)."""
    pre, clf = models["logit"].named_steps["pre"], models["logit"].named_steps["clf"]
    x = pre.transform(pd.DataFrame([profile])[NUMERIC + CATEGORICAL])
    x = x.toarray() if hasattr(x, "toarray") else np.asarray(x)
    names = [n.split("__", 1)[1] for n in pre.get_feature_names_out()]
    out = pd.DataFrame({"feature": names, "log_odds": x[0] * clf.coef_[0]})
    out["label"] = out["feature"].map(pretty_feature)
    return out[out["log_odds"].abs() > 1e-9].sort_values("log_odds", ascending=False)


def what_if(models, profile: dict, p_before: float):
    """Re-score the customer after each possible retention action."""
    options = []
    monthly = profile["MonthlyCharges"]
    if profile["Contract"] == "Month-to-month":
        options.append(("Contract Switch Incentive", "PRIMARY PRESCRIPTION", {"Contract": "One year"},
            f"Offer a 12-month commitment with a 15% discount (assumed): bill moves from "
            f"${monthly:,.2f} to ${monthly*0.85:,.2f} per month, a customer saving of "
            f"${monthly*0.15*12:,.2f} a year."))
    if profile["InternetService"] != "No" and (profile["TechSupport"] == "No"
                                               or profile["OnlineSecurity"] == "No"):
        options.append(("Security Bundle", "STICKINESS BUNDLE",
            {"TechSupport": "Yes", "OnlineSecurity": "Yes"},
            "Activate a complimentary 3-month trial of Tech Support and Online Security "
            "to deepen engagement during the fragile first months."))
    if profile["PaymentMethod"] in ("Electronic check", "Mailed check"):
        options.append(("Auto-Pay Transition Credit", "FRICTION REDUCTION",
            {"PaymentMethod": "Bank transfer (automatic)"},
            "Give a one-time $10 credit (assumed) for moving to automatic bank payment, "
            "removing the monthly manual-payment step."))
    out = []
    for title, tag, change, text in options:
        after = score_profile(models, {**profile, **change})["logit"]
        out.append({"title": title, "tag": tag, "text": text, "before": p_before,
                    "after": after, "drop_pct": (p_before - after) / p_before * 100 if p_before else 0})
    return sorted(out, key=lambda o: -o["drop_pct"])


def welch_test(df):
    a = df.loc[df.ChurnFlag == 1, "MonthlyCharges"]
    b = df.loc[df.ChurnFlag == 0, "MonthlyCharges"]
    if len(a) < 2 or len(b) < 2:
        return None
    t, p = stats.ttest_ind(a, b, equal_var=False)
    return {"t": float(t), "p": float(p), "churned": a, "retained": b}
