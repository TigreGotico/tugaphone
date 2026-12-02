"""Loanwords on the default path (contact="none") against Infopédia.

``tests/data/loanwords_infopedia.tsv`` holds rows of the Hugging Face dataset
TigreGotico/infopedia-pt-ipa at revision e8f7acad51983577baa894b589ca564251aa0979,
``ipa`` verbatim. A row compares with the Infopédia folds of ``scripts/benchmark.py``.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import benchmark  # noqa: E402
from tugaphone import phonemize  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data", "loanwords_infopedia.tsv")

#: Words that read by letter rules today.
LETTER_RULES = frozenset(
    "email software internet online site design marketing hardware feedback workshop "
    "stress jeans croissant boutique laptop hacker blog jazz password cowboy".split()
)


def _rows():
    with open(DATA, encoding="utf-8") as f:
        lines = [line.rstrip("\n").split("\t") for line in f if not line.startswith("#")]
    return [(word, ipa) for word, ipa, *_ in lines[1:]]


def _param(word, ipa):
    marks = ()
    if word in LETTER_RULES:
        marks = pytest.mark.xfail(
            strict=True, raises=AssertionError,
            reason="issue 591: loanword read by letter rules")
    return pytest.param(word, ipa, id=word, marks=marks)


@pytest.mark.parametrize("word,gold", [_param(w, i) for w, i in _rows()])
def test_loanword_reading(word, gold):
    distance, _ = benchmark.score_word(phonemize(word, "pt-PT"), [gold], word=word)
    assert distance == 0
