"""Transparent rule-based criticality classification for incoming records."""

from __future__ import annotations

CRITICALITY_LEVELS = {"low", "medium", "high"}
_HIGH_CRITICALITY_TERMS = (
    "medical",
    "patient",
    "clinical",
    "safety",
    "emergency",
    "legal",
    "regulatory",
    "security",
    "privacy",
    "sensitive",
    "pii",
    "fraud",
)
_MEDIUM_CRITICALITY_TERMS = (
    "payment",
    "price",
    "pricing",
    "inventory",
    "refund",
    "customer",
    "order",
    "revenue",
    "shipping",
    "marketing",
)


def classify_task(record: dict[str, object]) -> tuple[str, str]:
    """Return a validated explicit level or a documented keyword-rule result."""
    supplied_level = record.get("criticality")
    if supplied_level is not None and str(supplied_level).strip():
        level = str(supplied_level).strip().lower()
        if level not in CRITICALITY_LEVELS:
            raise ValueError(
                "Criticality must be one of: low, medium, or high."
            )
        return level, "provided"

    searchable_text = " ".join(str(value) for value in record.values()).lower()
    if any(term in searchable_text for term in _HIGH_CRITICALITY_TERMS):
        return "high", "keyword_rules"
    if any(term in searchable_text for term in _MEDIUM_CRITICALITY_TERMS):
        return "medium", "keyword_rules"
    return "low", "keyword_rules"
