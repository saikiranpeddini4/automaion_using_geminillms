"""Focused tests for ingestion, classification, risk scoring, and reports."""

from __future__ import annotations

import csv
import io
import json
import unittest
from pathlib import Path

from modules.data_loader import load_records
from modules.data_processor import preprocess_records
from modules.gemini_engine import (
    GeminiAnalysisError,
    _extract_response_text,
    _parse_analysis,
)
from modules.report_generator import render_csv_report, render_json_report
from modules.risk_analyzer import assess_risk
from modules.workflow import process_records
from modules.task_classifier import classify_task


class _FakeAnalyzer:
    def __init__(self) -> None:
        self.calls = 0

    def analyze(self, record: dict[str, object]) -> dict[str, object]:
        self.calls += 1
        return {
            "summary": f"Reviewed {record['record_id']}",
            "pros": ["Consistent processing"],
            "cons": ["Requires human oversight"],
            "risks": ["Incorrect input interpretation"],
            "mitigations": ["Validate before action"],
            "recommendation": "Review the result before acting.",
        }


class WorkflowTests(unittest.TestCase):
    def test_ml_classifier_trains_and_classifies_task_text(self) -> None:
        level, source = classify_task(
            {"task": "Review patient clinical safety emergency"}
        )
        self.assertEqual(level, "high")
        self.assertEqual(source, "ml_model")

    def test_loads_csv_and_normalizes_explicit_criticality(self) -> None:
        records = load_records(
            "orders.csv",
            b"Order ID, Task, Criticality\nORD-1, Check order, MEDIUM\n",
        )

        processed = preprocess_records(records)

        self.assertEqual(processed[0]["record_id"], "ORD-1")
        self.assertEqual(processed[0]["criticality"], "medium")
        self.assertEqual(processed[0]["classification_source"], "provided")

    def test_bundled_samples_are_ingestible(self) -> None:
        data_directory = Path(__file__).resolve().parents[1] / "data"

        for sample_path in data_directory.iterdir():
            with self.subTest(sample=sample_path.name):
                records = load_records(sample_path.name, sample_path.read_bytes())
                self.assertTrue(preprocess_records(records))

    def test_rejects_bad_json_records_and_unsupported_files(self) -> None:
        with self.assertRaisesRegex(ValueError, "Every JSON record"):
            load_records("records.json", b'[{"task":"ok"}, null]')
        with self.assertRaisesRegex(ValueError, "CSV or JSON"):
            load_records("records.xlsx", b"")

    def test_high_criticality_requires_human_review(self) -> None:
        record = preprocess_records(
            [{"task": "Review patient safety escalation", "criticality": "high"}]
        )[0]

        risk = assess_risk(record)

        self.assertEqual(risk["severity"], "high")
        self.assertGreaterEqual(risk["score"], 70)
        self.assertTrue(risk["human_review_required"])

    def test_invalid_amount_is_reported_instead_of_ignored(self) -> None:
        record = preprocess_records(
            [{"task": "Review an order", "amount": "unknown"}]
        )[0]

        with self.assertRaisesRegex(ValueError, "amount field"):
            assess_risk(record)

    def test_invalid_dataset_is_rejected_before_any_gemini_calls(self) -> None:
        analyzer = _FakeAnalyzer()
        with self.assertRaisesRegex(ValueError, "amount field"):
            process_records(
                [
                    {"task": "Review an order", "amount": "15"},
                    {"task": "Review another order", "amount": "unknown"},
                ],
                analyzer,
            )
        self.assertEqual(analyzer.calls, 0)

    def test_workflow_and_reports_include_risk_and_analysis(self) -> None:
        results = process_records(
            [{"task": "Review product listing", "id": "ITEM-1"}],
            _FakeAnalyzer(),
        )

        self.assertEqual(results[0]["record_id"], "ITEM-1")
        self.assertEqual(results[0]["criticality"], "low")
        self.assertEqual(results[0]["risk"]["severity"], "low")
        self.assertEqual(json.loads(render_json_report(results))["results"], results)
        csv_rows = list(csv.DictReader(io.StringIO(render_csv_report(results))))
        self.assertEqual(csv_rows[0]["record_id"], "ITEM-1")
        self.assertEqual(csv_rows[0]["human_review_required"], "False")

    def test_gemini_response_requires_exact_validated_fields(self) -> None:
        with self.assertRaises(GeminiAnalysisError):
            _parse_analysis('{"summary":"missing required fields"}')

    def test_gemini_response_accepts_the_documented_shape(self) -> None:
        payload = {
            "summary": "A concise summary.",
            "pros": ["Consistent output"],
            "cons": ["Needs review"],
            "risks": ["Incorrect interpretation"],
            "mitigations": ["Validate the result"],
            "recommendation": "Use human approval.",
        }

        self.assertEqual(_parse_analysis(json.dumps(payload)), payload)

    def test_gemini_text_blocks_are_extracted_without_other_block_types(self) -> None:
        content = [
            {"type": "text", "text": '{"summary":"usable"}'},
            {"type": "thinking", "thinking": "not report content"},
        ]

        self.assertEqual(_extract_response_text(content), '{"summary":"usable"}')


if __name__ == "__main__":
    unittest.main()
