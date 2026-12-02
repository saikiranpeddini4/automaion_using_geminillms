"""Run the fixed set of Gemini research prompts and save one complete report."""

import sys
from pathlib import Path

from gemini_utils import create_client, generate_text, load_api_key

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


def main() -> None:
    """Generate every section before replacing the previous report atomically."""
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


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
