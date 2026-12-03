"""Local, rule-based retention suggestions. No customer profile is sent externally."""

def _rule_offer(profile, group):
    ideas = []
    if profile.get("Contract") == "Month-to-month":
        ideas.append("test a 12-month contract offer with a clearly stated discount")
    if profile.get("InternetService") == "Fiber optic" and profile.get("TechSupport") == "No":
        ideas.append("test a short Tech Support trial")
    if profile.get("InternetService") != "No" and profile.get("OnlineSecurity") == "No":
        ideas.append("test a short Online Security trial")
    if profile.get("PaymentMethod") == "Electronic check":
        ideas.append("offer payment-method guidance and test an automatic-payment incentive")
    if not ideas:
        ideas.append("use a low-cost service check-in before offering a discount")
    if group == "Low":
        return "Low risk: consider a service check-in; avoid an unnecessary discount."
    return f"{group} risk: consider " + "; ".join(ideas[:2]) + ". Review eligibility, cost, and customer preference before acting."

def draft_offer(profile, prob, group):
    return _rule_offer(profile, group)
