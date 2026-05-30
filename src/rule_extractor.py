import json
from typing import Iterable

from src.config import get_secret_or_env
from src.local_extractor import extract_rules_locally, infer_ratio_name
from src.models import Rule
from src.openai_client import call_gpt_chat, extract_json_from_text
from src.text_utils import normalize_name


def rules_from_payload(payload: object, ratio_columns: Iterable[str]) -> list[Rule]:
    if isinstance(payload, dict):
        payload = payload.get("rules", [])

    if not isinstance(payload, list):
        return []

    valid_columns = {str(column): str(column) for column in ratio_columns}
    valid_normalized = {normalize_name(column): column for column in valid_columns}
    rules: list[Rule] = []

    for item in payload:
        if not isinstance(item, dict):
            continue

        ratio = str(item.get("ratio", "")).strip()
        matched_ratio = valid_columns.get(ratio) or valid_normalized.get(normalize_name(ratio))
        if not matched_ratio:
            matched_ratio = infer_ratio_name(ratio, ratio_columns)

        operator = str(item.get("operator", "")).strip()
        if operator not in {">=", "<=", "=="}:
            continue

        try:
            threshold = float(item.get("threshold"))
        except (TypeError, ValueError):
            continue

        severity = str(item.get("severity", "Medium")).strip().title()
        if severity not in {"High", "Medium", "Low"}:
            severity = "Medium"

        source_text = str(item.get("source_text", "")).strip()
        if matched_ratio:
            rules.append(
                Rule(
                    ratio=matched_ratio,
                    operator=operator,
                    threshold=threshold,
                    severity=severity,
                    source_text=source_text or f"{matched_ratio} {operator} {threshold:g}",
                )
            )

    return rules


def extract_rules_with_llm(guideline_text: str, ratio_columns: Iterable[str]) -> tuple[list[Rule], str]:
    ratio_columns = list(ratio_columns)

    prompt = {
        "guideline_text": guideline_text[:30000],
        "available_ratio_columns": ratio_columns,
        "task": (
            "Extract compliance threshold rules from the guideline. "
            "The guideline may be Persian/Farsi, English, or mixed. "
            "Only return rules that can be matched to exactly one of the available_ratio_columns. "
            "The ratio value in output must be copied exactly from available_ratio_columns, not translated. "
            "Convert Persian/Arabic digits to English digits. "
            "Return percent thresholds as numeric values without the % sign. "
            "Use operator >= when the text means the ratio must not be below the threshold. "
            "Persian examples for >= include: حداقل، کف، نباید کمتر از، کمتر از ... نباشد، کمتر از ... حفظ ننمایند، در سطحی کمتر از ... حفظ ننماید. "
            "English examples for >= include: minimum, at least, not less than, shall not fall below. "
            "Use operator <= when the text means the ratio must not be above the threshold. "
            "Persian examples for <= include: سقف، حداکثر، نباید بیش از، نباید تجاوز نماید، از ... فراتر نرود. "
            "English examples for <= include: maximum, cap, must not exceed, no more than. "
            "Use operator == only for exact equality. "
            "Severity is High for موظف/مکلف/نباید/باید/must/shall/required, Medium for should/expected guidance, otherwise Low. "
            "Ignore reporting deadlines, sanctions, explanations, and calculation methodology unless they contain a numeric threshold for a ratio."
        ),
        "output_schema": {
            "rules": [
                {
                    "ratio": "one of available_ratio_columns",
                    "operator": ">=, <=, or ==",
                    "threshold": "number",
                    "severity": "High, Medium, or Low",
                    "source_text": "exact or near-exact guideline sentence supporting the rule",
                }
            ]
        },
    }

    messages = [
        {
            "role": "system",
            "content": (
                "You are a bilingual Persian/Farsi and English financial-supervision rule extractor. "
                "Return only valid JSON. Do not return markdown. Do not explain. "
                "Do not invent ratios, operators, thresholds, or evidence. "
                "When matching Farsi text to columns, handle spelling variants such as غیرجاری/غیر جاری, سپرده‌ها/سپرده ها, and Arabic/Persian character variants. "
                "Always copy ratio names exactly from the provided available_ratio_columns. "
                "Your response must be a JSON object with this exact shape: "
                '{"rules":[{"ratio":"...","operator":">=","threshold":12.5,"severity":"High","source_text":"..."}]}'
            ),
        },
        {"role": "user", "content": json.dumps(prompt, default=str, ensure_ascii=False)},
    ]

    try:
        temperature = float(get_secret_or_env("LLM_TEMPERATURE", "0.0"))
        model = get_secret_or_env("OPENAI_MODEL", "gpt-4.1-mini")
        raw_text = call_gpt_chat(messages=messages, temperature=temperature, format_json=True)
        payload = extract_json_from_text(raw_text)
        rules = rules_from_payload(payload, ratio_columns)

        if rules:
            return rules, f"GPT rule extraction used with model {model}."

        return (
            extract_rules_locally(guideline_text, ratio_columns),
            "GPT returned no usable rules, so the local parser was used.",
        )

    except Exception as exc:
        return (
            extract_rules_locally(guideline_text, ratio_columns),
            f"GPT rule extraction failed, so the local parser was used: {exc}",
        )
