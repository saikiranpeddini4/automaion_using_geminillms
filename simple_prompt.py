"""Simple, safe Gemini SDK example."""

import sys

from gemini_utils import create_client, generate_text, load_api_key


def main() -> None:
    """Generate and print one concise explanation."""
    api_key = load_api_key()
    with create_client(api_key) as client:
        answer = generate_text(client, "Hello Gemini! Explain AI in simple words.")

    print(answer)


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
