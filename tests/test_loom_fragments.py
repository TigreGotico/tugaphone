"""The loom fragments that scripts/build_loom_fragments.py writes.

Expected values come from tugaphone.phonemize, never from the script. The
fragment runs on the orthography2ipa IR interpreter, with no host hook.
"""
import json
import os
import sys

import bifonia
import pytest
from bifonia import add_extra_diacritics
from orthography2ipa import G2P, packaged_fragments, packaged_lexicon
from orthography2ipa.export_to_loom import host_hooks
from orthography2ipa.ir.cache import interpreter

import tugaphone
from tugaphone.lattice_core import _expander, normalize_spelling

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import benchmark  # noqa: E402
import build_loom_fragments as build  # noqa: E402

LECTS = ["pt-PT", "pt-BR"]

#: Floors from the first measurement: gold words and map keys on which the IR with
#: the fragment gives the phonemize output with no host hook. A change that lowers
#: one of them is a regression.
GOLD_FLOOR = {"pt-PT": (1000, 998), "pt-BR": (993, 988)}
KEY_FLOOR = {"pt-PT": 10318, "pt-BR": 6347}


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("fragments")
    build.main(["--out", str(out)])
    return {lect: json.loads((out / f"{lect}.json").read_text(encoding="utf-8")) for lect in LECTS}


def _ir(lect, fragment):
    return interpreter(lect, fragments=[*packaged_fragments(lect), fragment]), packaged_lexicon(lect, patches=True)


def _mismatches(lect, fragment, words):
    ir, lexicon = _ir(lect, fragment)
    return [(w, tugaphone.phonemize(w, lect), ir.transcribe(w, lexicon=lexicon)) for w in words
            if ir.transcribe(w, lexicon=lexicon) != tugaphone.phonemize(w, lect)]


def _with_hooks(lect, fragment, word):
    """The IR output when the host runs the expand and mark hooks that the export keeps."""
    ir, lexicon = _ir(lect, fragment)
    expanded = _expander(lect)(word)
    marked = add_extra_diacritics(expanded, lect)
    return ir.transcribe_runs([(marked, None, expanded)], lexicon=lexicon).ipa


def test_files_hold_one_fragment_for_each_lect(built):
    for lect in LECTS:
        fragment = built[lect]
        assert fragment["ir_version"] == 1
        assert fragment["langs"] == [lect]
        assert set(fragment) == {"ir_version", "langs", "words", "respell", "unsupported"}
        assert fragment["respell"]["words"]
        assert fragment["unsupported"] == build.UNSUPPORTED


def test_rows_are_one_lowercase_word_each(built):
    for lect in LECTS:
        for key, value in built[lect]["respell"]["words"].items():
            assert key != value
            assert build._is_token(key) and build._is_token(value), (key, value)


def test_rows_give_the_spelling_of_the_pre_engine_steps(built):
    expected = {
        "pt-PT": {"acção": "ação", "pharmacia": "farmácia", "mouse": "máuze"},
        "pt-BR": {"acção": "ação", "ideia": "idéia", "ideias": "idéias", "soma": "sôma"},
    }
    for lect, rows in expected.items():
        words = built[lect]["respell"]["words"]
        for word, spelled in rows.items():
            assert words[word] == spelled


def test_foreign_word_with_a_dictionary_reading_keeps_its_spelling(built):
    # phonemize skips a word that the lexicon holds, so the map must not respell it
    for lect in LECTS:
        lexicon = packaged_lexicon(lect, patches=True)
        words = built[lect]["respell"]["words"]
        held = [w for w in build.foreign_words()
                if w in lexicon and build.respell_foreign(w, lect, {}) != w]
        assert held
        for word in held:
            assert words.get(word, word) == normalize_spelling(word, lect).casefold()


@pytest.mark.parametrize("lect", LECTS)
def test_bifonia_rows_mark_the_same_in_every_context(built, lect):
    lexicon = packaged_lexicon(lect, patches=True)
    marks = build.constant_marks(lect, build.bifonia_words(lect))
    words = built[lect]["respell"]["words"]
    rows = {w: m for w, m in marks.items() if w not in lexicon and normalize_spelling(w, lect) == w}
    assert len(rows) > 20
    for word, mark in rows.items():
        assert words[word] == mark
        for frame in ("{}", "o {} novo", "eu {} sempre."):
            assert add_extra_diacritics(frame.format(word), lect) == frame.format(mark)


def test_bifonia_does_not_mark_a_lexicon_word(built):
    # the lexicon looks a word up by its unmarked spelling
    for lect in LECTS:
        lexicon = packaged_lexicon(lect, patches=True)
        marks = build.constant_marks(lect, build.bifonia_words(lect))
        held = [w for w in marks if w in lexicon and normalize_spelling(w, lect) == w]
        assert held
        words = built[lect]["respell"]["words"]
        assert [w for w in held if words.get(w) == marks[w]] == []


def test_context_senses_are_not_rows(built):
    # sede reads open (seat) or closed (thirst), so the word has no mark row
    assert "sede" not in built["pt-PT"]["respell"]["words"]
    assert "sede" in bifonia.AMBIGUOUS_WORDS
    assert "sede" not in build.constant_marks("pt-PT", build.bifonia_words("pt-PT"))


def test_hyphen_compound_is_two_tokens_in_the_ir():
    # The tokenizer splits at the hyphen, so a words row for há-de cannot be reached.
    ir = interpreter("pt-BR")
    assert [w.surface for w in ir.words([("há-de", None)])] == ["há", "de"]
    assert any("hyphen" in name for name in build.UNSUPPORTED)


def test_ha_de_reads_the_same_in_the_ir(built):
    ir, lexicon = _ir("pt-BR", built["pt-BR"])
    assert ir.transcribe("há-de ir", lexicon=lexicon) == tugaphone.phonemize("há-de ir", "pt-BR")


@pytest.mark.parametrize("lect", LECTS)
def test_gold_words_parity(built, lect):
    words = sorted(benchmark.load_fixture(lect))
    total, floor = GOLD_FLOOR[lect]
    assert len(words) == total
    bad = _mismatches(lect, built[lect], words)
    assert len(words) - len(bad) >= floor, bad
    for word, want, got in bad:
        assert _with_hooks(lect, built[lect], word) == want, (word, want, got)


@pytest.mark.parametrize("lect", LECTS)
def test_map_keys_parity(built, lect):
    keys = sorted(set(built[lect]["respell"]["words"]) | set(built[lect]["words"]))
    bad = _mismatches(lect, built[lect], keys)
    assert len(keys) - len(bad) >= KEY_FLOOR[lect], bad
    # a key that differs ends in a bifonia homograph, whose mark depends on the sentence
    for word, want, got in bad:
        assert built[lect]["respell"]["words"][word] in bifonia.AMBIGUOUS_WORDS, (word, want, got)
        assert _with_hooks(lect, built[lect], word) == want


def test_export_keeps_expand_and_mark_as_host_hooks():
    for lect in LECTS:
        hooks = host_hooks(G2P(lect, pipeline=tugaphone.pipeline(lect)))
        assert [h.split(":")[0] for h in hooks] == ["H1 expand", "H2 mark"]


def test_cli_rejects_a_code_that_is_not_a_lect(tmp_path):
    with pytest.raises(SystemExit):
        build.main(["--out", str(tmp_path), "--lects", "xx-XX"])
