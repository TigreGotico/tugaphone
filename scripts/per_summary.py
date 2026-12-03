#!/usr/bin/env python3
"""Write benchmarks/per_summary.json from benchmarks/results.json.

The summary lists strict and accepted PER per lect with the gold pins that the
fixtures record. ``--check`` fails when the committed file differs.

Usage::

    python scripts/per_summary.py
    python scripts/per_summary.py --check
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))

from benchmark import DIALECT_TO_REGION, REPO_ROOT, RESULTS_JSON, fixture_path  # noqa: E402

from tugaphone.version import __version__  # noqa: E402

SUMMARY_JSON = os.path.join(REPO_ROOT, "benchmarks", "per_summary.json")
GOLD_REPO = "TigreGotico/portuguese-unified-pronunciation-lexicon"


def gold_pin(dialect: str) -> str:
    """The dataset commit and the SHA-256 of the file that the fixture sample comes from."""
    with open(fixture_path(dialect), encoding="utf-8") as fh:
        head = fh.read(600)
    sha256 = re.search(r"source sha256=(\w{64})", head).group(1)
    commit = re.search(r"portuguese-unified-pronunciation-lexicon@(\w{40})", head).group(1)
    return f"{GOLD_REPO}@{commit}#sha256={sha256}"


def harness_commit() -> str:
    """The last commit that changed the scoring script."""
    return subprocess.check_output(
        ["git", "log", "-1", "--format=%H", "--", "scripts/benchmark.py"],
        cwd=REPO_ROOT, text=True).strip()


def build_summary(results: list, harness: str, version: str) -> dict:
    rows = sorted(results, key=lambda r: r["dialect"])
    return {
        "tugaphone": version,
        "harness": harness,
        "gold": {r["region"]: gold_pin(r["dialect"]) for r in rows},
        "rows": [{"lect": r["dialect"], "set": r["region"],
                  "reference_kind": r["reference_kind"], "n": r["n"],
                  "per_strict": r["per"], "per_accepted": r["per_accepted"]}
                 for r in rows],
    }


def summary_text(summary: dict) -> str:
    return json.dumps(summary, indent=2, ensure_ascii=False) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true",
                    help="Fail when benchmarks/per_summary.json differs from a fresh derivation.")
    args = ap.parse_args()

    with open(RESULTS_JSON, encoding="utf-8") as fh:
        results = json.load(fh)
    if args.check:
        with open(SUMMARY_JSON, encoding="utf-8") as fh:
            committed = json.load(fh)
        harness, version = committed["harness"], committed["tugaphone"]
    else:
        harness, version = harness_commit(), __version__
    text = summary_text(build_summary(results, harness, version))
    print(f"{len(results)} results in, {len(json.loads(text)['rows'])} rows out "
          f"({len(DIALECT_TO_REGION)} dialects registered)")
    if args.check:
        with open(SUMMARY_JSON, encoding="utf-8") as fh:
            if fh.read() != text:
                sys.exit("benchmarks/per_summary.json is stale: run scripts/per_summary.py")
        print("per_summary.json matches results.json")
    else:
        with open(SUMMARY_JSON, "w", encoding="utf-8") as fh:
            fh.write(text)


if __name__ == "__main__":
    main()
