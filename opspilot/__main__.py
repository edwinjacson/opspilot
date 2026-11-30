"""Command line: python -m opspilot "how do I rotate the CI load balancer certificate?" """

from __future__ import annotations

import sys

from .rag import build


def main() -> int:
    if len(sys.argv) < 2:
        print('Usage: python -m opspilot "your question"')
        return 2
    result = build().ask(" ".join(sys.argv[1:]))
    print(result.answer)
    if result.sources:
        print("\nSources:")
        for source in result.sources:
            print(f"  - {source}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
