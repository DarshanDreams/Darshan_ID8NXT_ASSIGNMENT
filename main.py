"""Command line interface for the Grounded or Not checker."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from checker import check_answer


def main() -> int:
    parser = argparse.ArgumentParser(description="Check answer claims against a plain-text reference.")
    parser.add_argument("--reference", required=True, type=Path, help="Reference text file")
    parser.add_argument("--answer", required=True, type=Path, help="AI answer text file")
    parser.add_argument("--json", action="store_true", help="Print structured JSON only")
    args = parser.parse_args()
    try:
        reference = args.reference.read_text(encoding="utf-8")
        answer = args.answer.read_text(encoding="utf-8")
    except OSError as exc:
        parser.error(f"cannot read input file: {exc}")
    results = [r.to_dict() for r in check_answer(reference, answer)]
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        if not results:
            print("No claims to check (answer or reference is empty).")
        for index, item in enumerate(results, 1):
            print(f"{index}. {item['verdict']}: {item['claim']}")
            print(f"   Why: {item['explanation']}")
            print(f"   Evidence: {item['evidence'] or '(none found)'}")
        print("\nJSON:")
        print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
