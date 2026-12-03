"""Run the original Gemini prompts or analyze an input dataset."""

import argparse
import sys
from pathlib import Path

from gemini_utils import create_client, generate_text, load_api_key
from modules.data_loader import load_records
from modules.gemini_engine import GeminiAnalyzer
from modules.report_generator import save_reports
from modules.workflow import process_records

TASKS = {
    "TASK 1 - E-COMMERCE": """
    Can AI automate medium-criticality tasks in e-commerce?

    Give:
    1. Five Pros
    2. Five Cons
    3. Major risks
    4. Risk mitigation strategies
    5. Conclusion
    """,
    "TASK 2 - MEDICAL DOMAIN": """
    Can AI safely automate high-criticality tasks in the medical domain?

    Give:
    1. Five Pros
    2. Five Cons
    3. Major risks
    4. Risk mitigation strategies
    5. Conclusion
    """,
    "TASK 3 - AI VS QUANTUM COMPUTING": """
    Compare AI and Quantum Computing for automating low, medium and high
    criticality tasks.

    Give five comparison points for each level. Explain advantages,
    disadvantages, risks and feasibility.
    """,
}


def run_original_tasks() -> None:
    """Generate every original prompt section before replacing the report."""
    api_key = load_api_key()
    sections: list[str] = []

    with create_client(api_key) as client:
        for title, prompt in TASKS.items():
            print("\n" + "=" * 60)
            print(title)
            print("=" * 60)

            answer = generate_text(client, prompt)
            print(answer)
            sections.append(f"{title}\n{'=' * len(title)}\n{answer}")

    output_path = Path(__file__).with_name("results.txt")
    temporary_path = output_path.with_suffix(".tmp")
    temporary_path.write_text("\n\n".join(sections) + "\n", encoding="utf-8")
    temporary_path.replace(output_path)
    print(f"\nAll tasks completed. Saved results to {output_path.name}.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the original prompts or analyze a CSV/JSON dataset with Gemini."
    )
    parser.add_argument(
        "--input",
        type=Path,
        help="CSV or JSON file to analyze instead of running the original fixed prompts.",
    )
    parser.add_argument(
        "--simulate",
        action="store_true",
        help="Replay dataset rows one at a time with the configured interval.",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=1.0,
        help="Seconds between simulated rows (default: 1).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.interval < 0:
        raise ValueError("--interval must be zero or greater.")
    if args.simulate and args.input is None:
        raise ValueError("--simulate requires --input.")

    if args.input is None:
        run_original_tasks()
        return

    records = load_records(args.input.name, args.input.read_bytes())
    results = process_records(
        records,
        GeminiAnalyzer(),
        delay_seconds=args.interval if args.simulate else 0,
        on_record=lambda result: print(
            f"Processed {result['record_id']} "
            f"({result['risk']['severity']} risk)"
        ),
    )
    reports = save_reports(results)
    print(f"Processed {len(results)} records. Reports saved to {reports['json'].parent}.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
