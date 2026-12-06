"""Foreign words that aportuguesador respells read through the Portuguese lattice.

Gold is independent: the respelling strings below are the Priberam forms typed
out, and the expected IPA is the lattice output of that Portuguese spelling.
"""
import re

import aportuguesador
import pytest

from tugaphone import phonemize
from tugaphone.codeswitch import _TOKEN, respell_foreign
from tugaphone.registry import foreign_respell_lang

#: (foreign word, Priberam respelling for pt-PT)
PT_PT_WORDS = [
    ("download", "daunelôude"),
    ("scanner", "scânèr"),
    ("tweet", "tuíte"),
    ("skate", "squeite"),
    ("mouse", "máuze"),
    ("upload", "âpelôude"),
]

CONTACTS = ["none", "auto", "en", "es", "fr"]


@pytest.mark.parametrize("word,spelling", PT_PT_WORDS)
@pytest.mark.parametrize("contact", CONTACTS)
def test_pt_pt_foreign_word_reads_its_respelling(word, spelling, contact):
    assert phonemize(word, "pt-PT", contact) == phonemize(spelling, "pt-PT")


def test_gold_values_are_the_respellings():
    for word, spelling in PT_PT_WORDS:
        assert aportuguesador.respell(word, "pt-PT") == spelling


@pytest.mark.parametrize("word", ["casa", "gato", "xylofone", "Lisboa"])
def test_word_with_no_entry_is_unchanged(word):
    assert respell_foreign(word, "pt-PT") == word


def test_word_with_no_entry_keeps_its_ipa():
    # "casa" has no entry: the sentence reads the same as the Portuguese lattice.
    from tugaphone.lattice_core import engine
    assert phonemize("a casa", "pt-PT") == engine("pt-PT").transcribe("a casa")


def test_case_insensitive_and_punctuation_kept():
    expected = phonemize("scânèr", "pt-PT")
    assert phonemize("Scanner", "pt-PT") == expected
    assert phonemize("SCANNER", "pt-PT") == expected
    assert respell_foreign("O Scanner, novo!", "pt-PT") == "O Scânèr, novo!"
    assert respell_foreign("(tweet).", "pt-PT") == "(tuíte)."


def test_sentence_sandhi_with_portuguese_neighbours():
    got = phonemize("o meu scanner novo", "pt-PT", "auto")
    assert got == phonemize("o meu scânèr novo", "pt-PT")


@pytest.mark.parametrize("word", ["hardware", "password", "feedback"])
def test_a_word_with_a_dictionary_reading_keeps_it(word):
    # The packaged lexicon (hardware, feedback) and loanword_vowels.json
    # (password) hold the dictionary's own reading of the word.
    assert respell_foreign(word, "pt-PT", lexicon={"hardware", "feedback"}) == word


def test_phoneme_element_is_not_respelled():
    text = '<phoneme ph="ˈola">hardware</phoneme>'
    assert respell_foreign(text, "pt-PT") == text


def test_pt_br_has_no_respelling_for_the_priberam_words():
    # aportuguesador holds Priberam (European) respellings only, so a pt-BR
    # lect leaves the word to the earlier path.
    assert foreign_respell_lang("pt-BR") == "pt-BR"
    assert aportuguesador.respell("download", "pt-BR") is None
    assert respell_foreign("download", "pt-BR") == "download"


@pytest.mark.parametrize("lect,lang", [
    ("pt-PT", "pt-PT"), ("pt-PT-x-porto", "pt-PT"), ("pt-AO", "pt-PT"),
    ("pt-MZ", "pt-PT"), ("pt-BR", "pt-BR"), ("pt-BR-x-sp", "pt-BR"),
    ("pt-UY", "pt-BR"),
])
def test_lect_maps_to_aportuguesador_language(lect, lang):
    assert foreign_respell_lang(lect) == lang
    assert lang in aportuguesador.LANGS


def test_every_respelling_keeps_the_token_count():
    for key, entry in aportuguesador.entries().items():
        if entry.get("respell"):
            out = respell_foreign(key, "pt-PT")
            assert len(_TOKEN.findall(out)) == len(_TOKEN.findall(key)), key
            assert not re.search(r"\s", out), key
