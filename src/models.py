from dataclasses import dataclass


@dataclass
class Rule:
    ratio: str
    operator: str
    threshold: float
    severity: str
    source_text: str
