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

#: (foreign word, Priberam respelling for pt-PT, whether the word loses the
#: final [ɨ] of the respelling: its source ends in a consonant letter and the
#: respelling in consonant plus "e")
PT_PT_WORDS = [
    ("download", "daunelôude", True),
    ("scanner", "scânèr", False),
    ("tweet", "tuíte", True),
    ("skate", "squeite", False),
    ("mouse", "máuze", False),
    ("upload", "âpelôude", True),
]

CONTACTS = ["none", "auto", "en", "es", "fr"]


@pytest.mark.parametrize("word,spelling,drops_final", PT_PT_WORDS)
@pytest.mark.parametrize("contact", CONTACTS)
def test_pt_pt_foreign_word_reads_its_respelling(word, spelling, drops_final, contact):
    expected = phonemize(spelling, "pt-PT")
    if drops_final:
        assert expected.endswith("ɨ")
        expected = expected[:-1]
    assert phonemize(word, "pt-PT", contact) == expected


def test_gold_values_are_the_respellings():
    for word, spelling, _ in PT_PT_WORDS:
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


def test_pt_br_reads_the_respelling_of_another_variety_when_it_has_none():
    # Priberam |daunelôude| is a pt-PT respelling; aportuguesador gives it for pt-BR too.
    assert foreign_respell_lang("pt-BR") == "pt-BR"
    assert aportuguesador.respell("download", "pt-BR") == "daunelôude"
    assert respell_foreign("download", "pt-BR") == "daunelôude"


@pytest.mark.parametrize("word,expected", [
    ("hobby", "róbi"),      # en.wiktionary, Brazil /ˈʁɔ.bi/; Priberam |óbi|
    ("laser", "lêizer"),    # en.wiktionary, Brazil /ˈlej.zeʁ/; Priberam |lâizèr|
    ("jazz", "jazz"),       # WikiPron, Brazil d͡ʒ ɛ s: no respelling, so the word keeps its spelling
])
def test_pt_br_has_its_own_value_where_a_brazilian_source_differs(word, expected):
    assert respell_foreign(word, "pt-BR") == expected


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


@pytest.mark.parametrize("word,ipa", [
    ("bit", "ˈbit"),    # respelling "bíte"; Veloso 2005 p. 624: final [ɨ] after a consonant is deletable
    ("chip", "ˈʃip"),   # Infopédia
    ("chat", "ˈʃɛt"),   # Priberam vowel kept; Infopédia ˈʃat is a different vowel
    ("blog", "ˈblɔɡ"),  # respelling "blógue": the digraph stays, only the [ɨ] goes
    ("site", "ˈsajtɨ"),  # the source ends in a vowel letter: unchanged
])
@pytest.mark.parametrize("contact", ["none", "auto"])
def test_consonant_final_source_loses_the_final_reduced_vowel(word, ipa, contact):
    assert phonemize(word, "pt-PT", contact) == ipa


def test_the_dropped_vowel_keeps_the_neighbours_and_native_words():
    assert phonemize("o blog novo", "pt-PT") == "u ˈblɔɡ ˈnovu"
    assert phonemize("o Chip, a casa", "pt-PT") == "u ˈʃip ɐ ˈkazɐ"
