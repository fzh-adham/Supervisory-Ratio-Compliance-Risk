import re
from typing import Iterable

from src.models import Rule
from src.text_utils import normalize_compact, normalize_digits, normalize_name, split_sentences


def find_operator(sentence: str) -> str | None:
    sentence = normalize_digits(sentence)
    normalized_sentence = normalize_name(sentence)

    operator_patterns = [
        (
            r"\b(at\s+or\s+above|at\s+least|minimum|required\s+minimum|not\s+less\s+than|no\s+less\s+than|shall\s+not\s+fall\s+below|must\s+not\s+fall\s+below|not\s+fall\s+below)\b",
            ">=",
        ),
        (
            r"\b(below|less\s+than|under|maximum|cap|ceiling|not\s+exceed|must\s+not\s+exceed|shall\s+not\s+exceed|no\s+more\s+than|at\s+or\s+below)\b",
            "<=",
        ),
        (r"\b(equal\s+to|equals|must\s+equal|shall\s+equal)\b", "=="),
        (
            r"(حداقل|کف|کمینه|نباید.*کمتر.*باشد|نباید.*کمتر.*گردد|نباید.*کمتر.*شود|کمتر از.*نباشد|کمتر از.*نباشند|کمتر از.*حفظ ننمای|به کمتر از|از حد مقرر تنزل|کمتر از حد مقرر|در سطحی کمتر از.*حفظ ننمای|حفظ.*کمتر از.*ننمای)",
            ">=",
        ),
        (
            r"(حداکثر|سقف|بیشینه|نباید.*بیشتر.*باشد|نباید.*بیش از.*باشد|نباید.*بیش از.*گردد|نباید.*بیش از.*شود|نباید.*تجاوز|تجاوز نماید|تجاوز کند|بیش از.*نباشد|از.*فراتر نرود|از.*بالاتر نرود)",
            "<=",
        ),
        (r"(برابر با|مساوی با|دقیقاً|دقیقا)", "=="),
    ]

    for pattern, operator in operator_patterns:
        if re.search(pattern, sentence, flags=re.IGNORECASE):
            return operator
        if re.search(pattern, normalized_sentence, flags=re.IGNORECASE):
            return operator

    return None


def infer_ratio_name(sentence: str, ratio_columns: Iterable[str]) -> str | None:
    sentence_norm = normalize_name(sentence)
    sentence_compact = normalize_compact(sentence)
    candidates = sorted([str(column) for column in ratio_columns], key=len, reverse=True)

    alias_map = {
        "capital_adequacy": [
            "Capital Adequacy Ratio", "CAR", "نسبت کفایت سرمایه", "کفایت سرمایه", "حداقل نسبت کفایت سرمایه",
        ],
        "liquidity_coverage": [
            "Liquidity Coverage Ratio", "LCR", "نسبت پوشش نقدینگی", "پوشش نقدینگی", "حداقل نسبت پوشش نقدینگی",
        ],
        "non_performing_loan": [
            "Non Performing Loan Ratio", "Non-Performing Loan Ratio", "NPL", "نسبت مطالبات غیرجاری", "نسبت مطالبات غیر جاری", "مطالبات غیرجاری", "مطالبات غیر جاری",
        ],
        "leverage": ["Leverage Ratio", "نسبت اهرمی", "اهرم", "اهرم مالی"],
        "loan_to_deposit": [
            "Loan to Deposit Ratio", "LDR", "نسبت تسهیلات به سپرده", "نسبت تسهیلات به سپرده‌ها", "نسبت تسهیلات به سپرده ها", "تسهیلات اعطایی به سپرده", "تسهیلات اعطایی به سپرده‌های جذب‌شده", "تسهیلات اعطایی به سپرده های جذب شده",
        ],
    }

    for column in candidates:
        column_norm = normalize_name(column)
        column_compact = normalize_compact(column)
        if column_norm and column_norm in sentence_norm:
            return column
        if column_compact and column_compact in sentence_compact:
            return column

    for aliases in alias_map.values():
        alias_hit = any(
            normalize_name(alias) in sentence_norm or normalize_compact(alias) in sentence_compact
            for alias in aliases
        )
        if not alias_hit:
            continue

        for column in candidates:
            column_norm = normalize_name(column)
            column_compact = normalize_compact(column)
            for alias in aliases:
                alias_norm = normalize_name(alias)
                alias_compact = normalize_compact(alias)
                if (
                    alias_norm in column_norm
                    or column_norm in alias_norm
                    or alias_compact in column_compact
                    or column_compact in alias_compact
                ):
                    return column

    sentence_tokens = set(sentence_norm.split())
    best_column = None
    best_score = 0.0

    for column in candidates:
        column_tokens = set(normalize_name(column).split())
        if not column_tokens:
            continue
        score = len(column_tokens & sentence_tokens) / len(column_tokens)
        if score > best_score and score >= 0.5:
            best_column = column
            best_score = score

    return best_column


def extract_rules_locally(guideline_text: str, ratio_columns: Iterable[str]) -> list[Rule]:
    rules: list[Rule] = []
    seen: set[tuple[str, str, float]] = set()

    number_pattern = re.compile(
        r"(-?\d+(?:\.\d+)?)\s*(?:%|درصد|فيصد|percent|percentage\s+points)?",
        flags=re.IGNORECASE,
    )

    for sentence in split_sentences(guideline_text):
        sentence = normalize_digits(sentence)
        ratio = infer_ratio_name(sentence, ratio_columns)
        operator = find_operator(sentence)
        number = number_pattern.search(sentence)

        if not ratio or not operator or not number:
            continue

        threshold = float(number.group(1))
        key = (ratio, operator, threshold)
        if key in seen:
            continue
        seen.add(key)

        severity_words = ["must", "shall", "required", "mandatory", "موظف", "مکلف", "نباید", "باید"]
        severity = "High" if any(word in sentence.lower() for word in severity_words) else "Medium"

        rules.append(
            Rule(
                ratio=ratio,
                operator=operator,
                threshold=threshold,
                severity=severity,
                source_text=sentence,
            )
        )

    return rules
