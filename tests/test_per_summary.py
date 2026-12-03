"""benchmarks/per_summary.json must equal the values of benchmarks/results.json."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import per_summary  # noqa: E402


def test_summary_matches_results():
    with open(per_summary.RESULTS_JSON, encoding="utf-8") as fh:
        results = json.load(fh)
    with open(per_summary.SUMMARY_JSON, encoding="utf-8") as fh:
        committed = json.load(fh)
    assert committed == per_summary.build_summary(
        results, committed["harness"], committed["tugaphone"])


def test_every_row_has_a_pinned_set():
    with open(per_summary.SUMMARY_JSON, encoding="utf-8") as fh:
        committed = json.load(fh)
    assert len(committed["rows"]) == len(per_summary.DIALECT_TO_REGION)
    for row in committed["rows"]:
        assert "#sha256=" in committed["gold"][row["set"]]


def test_reference_kind_is_copied_from_results():
    with open(per_summary.RESULTS_JSON, encoding="utf-8") as fh:
        kinds = {r["dialect"]: r["reference_kind"] for r in json.load(fh)}
    with open(per_summary.SUMMARY_JSON, encoding="utf-8") as fh:
        rows = json.load(fh)["rows"]
    assert {r["lect"]: r["reference_kind"] for r in rows} == kinds
