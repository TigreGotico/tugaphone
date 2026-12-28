"""The lexicon each engine holds: the o2i-lexicons exceptions and patches of its
lect, with those that its spec inherits, and nothing outside tugaphone's engines."""
import subprocess
import sys
import textwrap

import o2i_lexicons
import pytest
from orthography2ipa import G2P, Pipeline, load_lexicon, parse_lexicon_text

from tugaphone import lattice_core, list_dialects, phonemize


def read(path):
    return parse_lexicon_text(path.read_text(encoding="utf-8"))


def packaged(lect):
    """The exceptions and the patches of *lect*; an exception wins."""
    return {**read(o2i_lexicons.patch_tsv_path(lect)), **read(o2i_lexicons.tsv_path(lect))}


@pytest.mark.parametrize("lect", ["pt-PT", "pt-BR"])
def test_a_national_lect_holds_its_packaged_lexicon(lect):
    assert lattice_core.engine(lect).pipeline.lexicon == packaged(lect)


@pytest.mark.parametrize("word", ["antidumping", "alvíxaras"])
def test_a_packaged_entry_reaches_the_pt_pt_output(word):
    # The pt-PT rules get each of these words wrong, so the lexicon answers.
    assert phonemize(word, "pt-PT") == packaged("pt-PT")[word]


@pytest.mark.parametrize("lect, kind, word", [
    ("pt-PT", "exception", "alvíxaras"), # ⟨x⟩ as [s]: the spelling cannot show it
    ("pt-PT", "patch", "antidumping"),   # a loan with the English ⟨u⟩
    ("pt-BR", "exception", "absorve"),   # the height of a stressed mid vowel
    ("pt-BR", "patch", "chip"),          # the final vowel of a loan
])
def test_both_kinds_of_entry_reach_the_output(lect, kind, word):
    path = o2i_lexicons.tsv_path(lect) if kind == "exception" else o2i_lexicons.patch_tsv_path(lect)
    entry = read(path)[word]
    assert phonemize(word, lect) == entry
    assert G2P(lect).transcribe_word(word) != entry


def test_a_packaged_entry_reaches_the_pt_br_output():
    # The pt-BR rules read this stressed ⟨e⟩ close. The reading below is the
    # Brazilian one written by hand, so it does not come from the packaged file.
    assert phonemize("aborrece", "pt-BR") == "aboˈʁɛsi"
    assert G2P("pt-BR", pipeline=Pipeline(lexicon={})).transcribe_word("aborrece") == "aboˈʁesi"


@pytest.mark.parametrize("lect", ["pt-PT", "pt-BR"])
def test_every_entry_reaches_the_output(lect):
    # A sentence reads a hyphened compound part by part, and the spelling step
    # rewrites some keys before the lexicon, so neither reaches its own entry.
    entries = {word: ipa for word, ipa in packaged(lect).items()
               if "-" not in word and lattice_core.normalize_spelling(word, lect) == word}
    assert len(entries) > 6000
    assert {word: phonemize(word, lect) for word in entries} == entries


def test_a_word_bifonia_marks_reaches_its_lexicon_entry():
    # bifonia adds a trema to «equitativo» before the lexicon step.
    assert phonemize("equitativo", "pt-PT") == packaged("pt-PT")["equitativo"]


@pytest.mark.parametrize("lect", ["pt-PT", "pt-BR"])
def test_a_key_that_the_spelling_step_rewrites_reads_as_the_new_spelling(lect):
    rewritten = {word: lattice_core.normalize_spelling(word, lect) for word in packaged(lect)}
    rewritten = {old: new for old, new in rewritten.items() if old != new}
    assert rewritten
    assert {old: phonemize(old, lect) for old in rewritten} == {
        old: phonemize(new, lect) for old, new in rewritten.items()}


# VOP lemma 56027: "fractura - nome feminino ... Brasil ... variante AO de : fratura".
@pytest.mark.parametrize("old, new", [
    ("fractura", "fratura"), ("fracturamento", "fraturamento"), ("fracturar", "fraturar"),
])
def test_a_pre_ao1990_spelling_reads_as_its_ao1990_form(old, new):
    assert phonemize(old, "pt-PT") == phonemize(new, "pt-PT")


def test_a_regional_lect_inherits_the_lexicon_of_its_national_lect():
    # orthography2ipa: pt-PT-x-coimbra has the lexicon_base pt-PT, and pt-PT-x-porto has none.
    assert lattice_core.engine("pt-PT-x-coimbra").pipeline.lexicon["croissant"] == packaged("pt-PT")["croissant"]
    assert packaged("pt-PT").keys() > lattice_core.engine("pt-PT-x-porto").pipeline.lexicon.keys() - packaged(
        "pt-PT-x-porto").keys()


def test_a_lexicon_of_another_engine_does_not_reach_a_lect_without_one(tmp_path):
    source = tmp_path / "pt-AO.tsv"
    source.write_text("gato\tˈzzz\n", encoding="utf-8")
    own = G2P("pt-AO", pipeline=Pipeline(lexicon=load_lexicon(source)))
    assert own.transcribe_word("gato") == "ˈzzz"
    lattice_core.clear_caches()
    try:
        assert phonemize("gato", "pt-AO") != "ˈzzz"
    finally:
        lattice_core.clear_caches()


def test_a_plain_engine_stays_on_the_rules_in_a_fresh_process():
    # A fresh process, because pytest shares its process with every other test.
    # A plain G2P reads each word the same before and after tugaphone runs.
    script = textwrap.dedent("""
        from orthography2ipa import G2P
        before = G2P("pt-BR").transcribe_word("aborrece"), G2P("pt-PT").transcribe_word("alvíxaras")
        from tugaphone import phonemize
        tugaphone = phonemize("aborrece", "pt-BR"), phonemize("alvíxaras", "pt-PT")
        after = G2P("pt-BR").transcribe_word("aborrece"), G2P("pt-PT").transcribe_word("alvíxaras")
        print(*before, *tugaphone, *after)
    """)
    run = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True,
                         check=True)
    rules_br, rules_pt, lexicon_br, lexicon_pt, after_br, after_pt = run.stdout.split()
    assert (after_br, after_pt) == (rules_br, rules_pt)
    assert (lexicon_br, lexicon_pt) == (packaged("pt-BR")["aborrece"], packaged("pt-PT")["alvíxaras"])
    assert (rules_br, rules_pt) != (lexicon_br, lexicon_pt)


# AO1990 Nota Explicativa 4.2 b): a mute c or p does not keep the vowel before it open
# (corar, padeiro stay open with no consonant; accionar, actual reduce beside it), so the
# vowel is lexical and comes from the o2i-lexicons entry. The readings are Infopédia's in the
# spec's symbols: afetar ɐfɛˈtar, receção ʀəsɛˈsɐ̃w̃, respetivo ʀəʃpɛˈtivu. The spelling step
# gives the pre-AO1990 spellings the same reading.
@pytest.mark.parametrize("word, reading", [
    ("afetar", "ɐfɛˈtaɾ"),
    ("receção", "ʁɨsɛˈsɐ̃w̃"),
    ("respetivo", "ʁɨʃpɛˈtivu"),
    ("afectar", "ɐfɛˈtaɾ"),
    ("recepção", "ʁɨsɛˈsɐ̃w̃"),
    ("respectivo", "ʁɨʃpɛˈtivu"),
])
def test_the_vowel_before_a_dropped_c_or_p_reads_open(word, reading):
    assert phonemize(word, "pt-PT") == reading
