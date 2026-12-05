"""Grade a JSONL file of pairs.

Each input line: {"id": "...", "prompt": "...", "a": "...", "b": "...", "rubric": "(optional)"}

    python -m pairgrader examples/sample.jsonl --out results.jsonl
"""

import argparse
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from .grader import DEFAULT_RUBRIC, compare, make_client


def main() -> None:
    parser = argparse.ArgumentParser(description="Pairwise A-vs-B LLM grader")
    parser.add_argument("input", help="JSONL file of pairs")
    parser.add_argument("--out", default="results.jsonl")
    parser.add_argument("--effort", default="medium", choices=["low", "medium", "high", "xhigh", "max"])
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    with open(args.input) as f:
        items = [json.loads(line) for line in f if line.strip()]

    client = make_client()

    def grade(item):
        return compare(
            client,
            item["prompt"],
            item["a"],
            item["b"],
            rubric=item.get("rubric", DEFAULT_RUBRIC),
            effort=args.effort,
            id=str(item.get("id", "")),
        )

    with ThreadPoolExecutor(args.workers) as pool:
        results = list(pool.map(grade, items))

    with open(args.out, "w") as f:
        for r in results:
            f.write(r.model_dump_json() + "\n")

    counts = Counter(r.winner for r in results)
    n = len(results)
    consistent = sum(r.consistent for r in results)
    for r in results:
        flag = "" if r.consistent else "  (orderings disagreed)"
        print(f"{r.id:>10}  winner={r.winner}{flag}")
    print(f"\nA wins {counts['A']}/{n}, B wins {counts['B']}/{n}, ties {counts['tie']}/{n}")
    print(f"Position-consistent: {consistent}/{n}")
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
