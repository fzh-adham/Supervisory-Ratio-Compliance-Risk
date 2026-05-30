import numpy as np
import pandas as pd

from src.models import Rule
from src.text_utils import normalize_name


def compare_value(value: float, operator: str, threshold: float) -> bool:
    if pd.isna(value):
        return False
    if operator == ">=":
        return value >= threshold
    if operator == "<=":
        return value <= threshold
    if operator == "==":
        return np.isclose(value, threshold)
    return False


def distance_to_threshold(value: float, operator: str, threshold: float) -> float:
    if pd.isna(value) or threshold == 0:
        return np.nan
    if operator == ">=":
        return ((value - threshold) / abs(threshold)) * 100
    if operator == "<=":
        return ((threshold - value) / abs(threshold)) * 100
    return -abs(value - threshold)


def risk_from_margin(is_compliant: bool, margin_pct: float, severity: str) -> tuple[str, int]:
    severity_boost = 10 if severity == "High" else 0
    if not is_compliant:
        return "High", min(85 + severity_boost, 100)
    if pd.isna(margin_pct):
        return "Review", 50
    if margin_pct < 2:
        return "Medium", min(55 + severity_boost, 100)
    if margin_pct < 5:
        return "Low", min(30 + severity_boost, 100)
    return "Low", min(10 + severity_boost, 100)


def evaluate_rules(df: pd.DataFrame, rules: list[Rule]) -> pd.DataFrame:
    date_column = next(
        (
            column
            for column in df.columns
            if normalize_name(column) in {"date", "period", "month", "report date", "تاریخ", "دوره", "ماه", "سال", "زمان"}
        ),
        None,
    )

    rows = []
    for rule in rules:
        if rule.ratio not in df.columns:
            continue

        series = pd.to_numeric(df[rule.ratio], errors="coerce")
        for index, value in series.items():
            compliant = compare_value(value, rule.operator, rule.threshold)
            margin = distance_to_threshold(value, rule.operator, rule.threshold)
            risk_level, risk_score = risk_from_margin(compliant, margin, rule.severity)

            rows.append(
                {
                    "Date": df.loc[index, date_column] if date_column else index + 1,
                    "Ratio": rule.ratio,
                    "Value": round(float(value), 4) if pd.notna(value) else np.nan,
                    "Rule": f"{rule.ratio} {rule.operator} {rule.threshold:g}",
                    "Compliant": "Yes" if compliant else "No",
                    "Risk Level": risk_level,
                    "Risk Score": min(risk_score, 100),
                    "Margin to Threshold (%)": round(float(margin), 2) if pd.notna(margin) else np.nan,
                    "Guideline Evidence": rule.source_text,
                }
            )

    return pd.DataFrame(rows)


def summarize_results(results: pd.DataFrame) -> dict:
    if results.empty:
        return {"overall_risk": "Review", "risk_score": 0, "breaches": 0, "observations": 0}

    breaches = int((results["Compliant"] == "No").sum())
    max_score = int(results["Risk Score"].max())

    if max_score >= 80:
        overall = "High"
    elif max_score >= 45:
        overall = "Medium"
    else:
        overall = "Low"

    return {"overall_risk": overall, "risk_score": max_score, "breaches": breaches, "observations": len(results)}
