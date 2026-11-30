"""Retrieval and refusal checks that run in CI. Fails the build if quality drops below the thresholds.

Usage: python eval/run_eval.py [--min-hit-rate 0.9] [--min-refusal-rate 1.0]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from opspilot.config import Settings
from opspilot.rag import build


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", default=str(Path(__file__).with_name("questions.yaml")))
    parser.add_argument("--min-hit-rate", type=float, default=0.9)
    parser.add_argument("--min-refusal-rate", type=float, default=1.0)
    args = parser.parse_args()

    cases = yaml.safe_load(Path(args.cases).read_text())["cases"]
    pilot = build(Settings())

    hits = answerable = refusals_ok = unanswerable = 0
    failures: list[str] = []
    for case in cases:
        result = pilot.ask(case["question"])
        if case.get("expect_refusal"):
            unanswerable += 1
            if result.refused:
                refusals_ok += 1
            else:
                failures.append(f"should refuse: {case['question']!r} -> {result.sources}")
        else:
            answerable += 1
            docs = {s.split("#")[0] for s in result.sources}
            if not result.refused and case["expect_doc"] in docs:
                hits += 1
            else:
                failures.append(f"missed {case['expect_doc']}: {case['question']!r} -> {result.sources}")

    hit_rate = hits / answerable if answerable else 1.0
    refusal_rate = refusals_ok / unanswerable if unanswerable else 1.0
    print(f"Retrieval hit rate: {hits}/{answerable} = {hit_rate:.0%}")
    print(f"Correct refusals:   {refusals_ok}/{unanswerable} = {refusal_rate:.0%}")
    for line in failures:
        print(f"  FAIL {line}")

    ok = hit_rate >= args.min_hit_rate and refusal_rate >= args.min_refusal_rate
    print("PASS" if ok else "FAIL: below threshold")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
