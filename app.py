"""Streamlit interface for dataset-based AI task analysis."""

from __future__ import annotations

import hashlib
import time
from pathlib import Path
from typing import Any

import streamlit as st

from modules.data_loader import MAX_RECORDS, load_records
from modules.data_processor import preprocess_records
from modules.gemini_engine import GeminiAnalyzer
from modules.report_generator import (
    render_csv_report,
    render_json_report,
    render_markdown_report,
    save_reports,
)
from modules.workflow import process_records

PROJECT_ROOT = Path(__file__).resolve().parent
SAMPLE_FILES = {
    "E-commerce orders (CSV)": PROJECT_ROOT / "data" / "ecommerce.csv",
    "Monitoring events (JSON)": PROJECT_ROOT / "data" / "monitoring.json",
    "Automation tasks (CSV)": PROJECT_ROOT / "data" / "automation_tasks.csv",
}

st.set_page_config(page_title="AI Task Automation", page_icon="⚙️", layout="wide")
st.title("AI Task Automation & Risk Assessment")
st.caption("CSV/JSON ingestion · LangChain + Gemini · risk scoring · downloadable reports")
st.warning(
    "Use synthetic or de-identified data only. Gemini output is advisory; "
    "this app does not execute actions or make professional decisions."
)

source_mode = st.radio("Input source", ("Sample dataset", "Upload CSV or JSON"), horizontal=True)
if source_mode == "Sample dataset":
    sample_label = st.selectbox("Choose a sample", list(SAMPLE_FILES))
    sample_path = SAMPLE_FILES[sample_label]
    file_name = sample_path.name
    file_content = sample_path.read_bytes()
else:
    uploaded_file = st.file_uploader("Upload a UTF-8 CSV or JSON file", type=("csv", "json"))
    if uploaded_file is None:
        st.info("Upload a file or switch to a sample dataset to preview and process records.")
        st.stop()
    file_name = uploaded_file.name
    file_content = uploaded_file.getvalue()

try:
    records = load_records(file_name, file_content)
    prepared_records = preprocess_records(records)
except ValueError as exc:
    st.error(str(exc))
    st.stop()

source_fingerprint = hashlib.sha256(
    file_name.encode("utf-8") + b"\0" + file_content
).hexdigest()
st.subheader("Input preview")
st.write(f"{len(prepared_records)} records (maximum {MAX_RECORDS})")
st.dataframe(prepared_records, width="stretch", hide_index=True)

simulate = st.checkbox("Simulate incoming records", value=False)
delay_seconds = (
    st.slider("Delay between records (seconds)", min_value=0.0, max_value=5.0, value=1.0, step=0.5)
    if simulate
    else 0.0
)

if st.button("Analyze dataset with Gemini", type="primary"):
    progress = st.progress(0)
    status = st.empty()
    completed: list[dict[str, Any]] = []

    def update_progress(result: dict[str, Any]) -> None:
        completed.append(result)
        progress.progress(len(completed) / len(prepared_records))
        status.write(f"Analyzed {result['record_id']} ({result['risk']['severity']} risk)")
        if simulate and delay_seconds and len(completed) < len(prepared_records):
            time.sleep(delay_seconds)

    try:
        results = process_records(
            records,
            GeminiAnalyzer(),
            on_record=update_progress,
        )
        saved_reports = save_reports(results)
    except (RuntimeError, ValueError, OSError) as exc:
        st.error(str(exc))
    else:
        st.session_state["results"] = results
        st.session_state["report_source"] = source_fingerprint
        st.session_state["report_paths"] = {
            key: str(path) for key, path in saved_reports.items()
        }
        st.success(f"Analysis complete. Reports also saved to {saved_reports['json'].parent}.")

if (
    st.session_state.get("report_source") == source_fingerprint
    and st.session_state.get("results")
):
    results = st.session_state["results"]
    st.subheader("Analysis results")
    st.dataframe(
        [
            {
                "Record": result["record_id"],
                "Criticality": result["criticality"],
                "Risk score": result["risk"]["score"],
                "Severity": result["risk"]["severity"],
                "Human review required": result["risk"]["human_review_required"],
                "Summary": result["analysis"]["summary"],
            }
            for result in results
        ],
        width="stretch",
        hide_index=True,
    )
    report_contents = {
        "JSON": (render_json_report(results), "application/json", "json"),
        "CSV": (render_csv_report(results), "text/csv", "csv"),
        "Markdown": (render_markdown_report(results), "text/markdown", "md"),
    }
    columns = st.columns(len(report_contents))
    for column, (label, (content, mime_type, extension)) in zip(
        columns, report_contents.items()
    ):
        column.download_button(
            f"Download {label}",
            data=content,
            file_name=f"automation-report.{extension}",
            mime=mime_type,
            width="stretch",
        )
