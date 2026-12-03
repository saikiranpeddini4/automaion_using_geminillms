"""Sequential dataset processing workflow with optional stream simulation."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any, Protocol

from modules.data_processor import preprocess_records
from modules.risk_analyzer import assess_risk


class Analyzer(Protocol):
    def analyze(self, record: dict[str, object]) -> dict[str, object]: ...


def process_records(
    records: list[dict[str, Any]],
    analyzer: Analyzer,
    *,
    delay_seconds: float = 0,
    on_record: Callable[[dict[str, Any]], None] | None = None,
) -> list[dict[str, Any]]:
    """Preprocess, analyze, score, and optionally pace a batch of incoming records."""
    if delay_seconds < 0:
        raise ValueError("delay_seconds must be zero or greater.")

    normalized_records = preprocess_records(records)
    risk_assessments = [assess_risk(record) for record in normalized_records]
    results: list[dict[str, Any]] = []
    for index, (record, risk) in enumerate(zip(normalized_records, risk_assessments)):
        result = {
            **record,
            "risk": risk,
            "analysis": analyzer.analyze(record),
        }
        results.append(result)
        if on_record is not None:
            on_record(result)
        if delay_seconds and index < len(normalized_records) - 1:
            time.sleep(delay_seconds)
    return results
