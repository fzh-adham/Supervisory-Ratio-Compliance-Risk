import json

import pandas as pd

from src.config import get_secret_or_env
from src.models import Rule
from src.openai_client import call_gpt_chat


def local_narrative(summary: dict, results: pd.DataFrame) -> str:
    if results.empty:
        return "No rules could be matched to the uploaded ratio columns. Review the guideline wording or ratio column names."

    worst = results.sort_values(["Risk Score"], ascending=False).head(5)
    breach_ratios = sorted(results.loc[results["Compliant"] == "No", "Ratio"].unique())

    lines = [
        f"Overall compliance risk is {summary['overall_risk']} with a maximum risk score of {summary['risk_score']}/100.",
        f"The assessment found {summary['breaches']} breach observations across {summary['observations']} ratio observations.",
    ]

    if breach_ratios:
        lines.append("Ratios requiring supervisory attention: " + ", ".join(breach_ratios) + ".")

    lines.append("Highest-risk observations:")
    for _, row in worst.iterrows():
        lines.append(
            f"- {row['Date']}: {row['Ratio']} = {row['Value']} against {row['Rule']} "
            f"({row['Risk Level']} risk, compliant: {row['Compliant']})."
        )

    return "\n".join(lines)


def generate_narrative(summary: dict, rules: list[Rule], results: pd.DataFrame) -> str:
    if results.empty:
        return local_narrative(summary, results)

    compact_results = (
        results.sort_values("Risk Score", ascending=False)
        .head(20)[["Date", "Ratio", "Value", "Rule", "Compliant", "Risk Level", "Risk Score", "Margin to Threshold (%)"]]
        .to_dict(orient="records")
    )

    prompt = {
        "summary": summary,
        "rules": [rule.__dict__ for rule in rules],
        "highest_risk_observations": compact_results,
        "instruction": (
            "Write a concise compliance-risk assessment for a supervisory audience. "
            "If the input rules/evidence are Persian, write the narrative in Persian. "
            "Otherwise write in English. Do not invent rules or facts. "
            "Use the calculated risk results as the source of truth."
        ),
    }

    messages = [
        {
            "role": "system",
            "content": "You are a careful bilingual Persian/Farsi and English compliance risk analyst for financial supervisory ratios. Do not invent facts.",
        },
        {"role": "user", "content": json.dumps(prompt, default=str, ensure_ascii=False)},
    ]

    try:
        temperature = float(get_secret_or_env("LLM_TEMPERATURE", "0.0"))
        return call_gpt_chat(messages=messages, temperature=temperature, format_json=False)
    except Exception as exc:
        return local_narrative(summary, results) + f"\n\nGPT narrative was unavailable: {exc}"
