"""benchmarks/per_summary.json must equal the values of benchmarks/results.json."""
import importlib.metadata
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import per_summary  # noqa: E402


def test_summary_matches_results():
    with open(per_summary.RESULTS_JSON, encoding="utf-8") as fh:
        results = json.load(fh)
    with open(per_summary.SUMMARY_JSON, encoding="utf-8") as fh:
        committed = json.load(fh)
    assert committed == per_summary.build_summary(results, committed["harness"])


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


def _row(dialect, versions=None):
    row = {"dialect": dialect, "region": per_summary.DIALECT_TO_REGION[dialect],
           "reference_kind": "human", "n": 2, "per": 0.1, "per_accepted": None}
    if versions is not None:
        row["versions"] = versions
    return row


def test_summary_names_the_versions_that_made_the_rows():
    versions = {"tugaphone": "0.0.1", "orthography2ipa": "7.0.0"}
    assert importlib.metadata.version("tugaphone") != "0.0.1"
    summary = per_summary.build_summary([_row("pt-PT", versions), _row("pt-BR", versions)], "h")
    assert summary["tugaphone"] == "0.0.1"
    assert summary["versions"] == versions


def test_summary_says_not_recorded_without_versions():
    summary = per_summary.build_summary([_row("pt-PT"), _row("pt-BR")], "h")
    assert summary["tugaphone"] == "not recorded"
    assert summary["versions"] == "not recorded"


def test_summary_refuses_rows_from_different_runs():
    rows = [_row("pt-PT", {"tugaphone": "0.0.1"}), _row("pt-BR", {"tugaphone": "0.0.2"})]
    with pytest.raises(ValueError):
        per_summary.build_summary(rows, "h")
