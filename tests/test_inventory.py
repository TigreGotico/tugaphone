"""The phone inventory of each lect: tugaphone.inventory, phones and marks."""
import os
import subprocess
import sys
import unicodedata
from pathlib import Path

import pytest

import tugaphone

ROOT = Path(__file__).resolve().parent.parent
GOLD = ROOT / "tests" / "data" / "gold"
GOLD_LECTS = sorted(p.stem for p in GOLD.glob("*.tsv"))


def _gold_rows(lect):
    with open(GOLD / f"{lect}.tsv", encoding="utf-8") as f:
        return [line.rstrip("\n").split("\t") for line in f
                if line.strip() and not line.startswith("#")]


@pytest.mark.parametrize("lect", GOLD_LECTS)
def test_gold_output_inside_inventory(lect):
    allowed = tugaphone.inventory(lect)
    outside = set()
    for row in _gold_rows(lect):
        word = row[0]
        passed = {c for c in word if unicodedata.category(c).startswith("P")}
        outside |= set(tugaphone.phonemize(word, lect)) - passed - allowed
    assert not outside, sorted(outside)


@pytest.mark.parametrize("lect", ["pt-PT", "pt-BR", "pt-PT-x-porto"])
def test_phones_and_marks_split_inventory(lect):
    phones, marks = tugaphone.phones(lect), tugaphone.marks(lect)
    assert phones | marks == tugaphone.inventory(lect)
    assert not phones & marks
    assert {"ˈ", " "} <= marks
    assert "a" in phones


def test_infopedia_phones_in_pt_pt():
    infopedia = "".join(row[1] for row in _gold_rows("pt-PT") if row[2] == "infopedia")
    expected = ["ʃ", "ʒ", "ɐ", "ʎ", "ɲ"]
    assert all(p in infopedia for p in expected)
    assert set(expected) <= tugaphone.phones("pt-PT")
    assert not {"ʘ", "ǂ", "ɮ"} & tugaphone.inventory("pt-PT")


def test_combining_marks_are_own_code_points():
    phones = tugaphone.phones("pt-PT")
    assert "̃" in phones
    assert "͡" in tugaphone.marks("pt-BR")


def test_tilde_joined_to_its_base_is_in_the_set():
    out = tugaphone.phonemize("juntos", "pt-PT-x-algarve")
    assert "ỹ" in out
    assert set(out) <= tugaphone.inventory("pt-PT-x-algarve")


def test_alias_takes_its_lect():
    assert tugaphone.inventory("pt-BR-x-sao-paulo") == tugaphone.inventory("pt-BR-x-sp")


def test_unknown_lect_falls_back_like_phonemize():
    with pytest.warns(UserWarning, match="not a tugaphone lect"):
        tugaphone.phonemize("casa", "xx-YY")
    with pytest.warns(UserWarning, match="not a tugaphone lect"):
        assert tugaphone.inventory("xx-YY") == tugaphone.inventory("pt-PT")


def test_committed_json_lists_each_emitted_code_point():
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    run = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_inventory.py"), "--check"],
                         cwd=ROOT, env=env, capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr
