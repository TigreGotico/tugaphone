"""Foreign words that aportuguesador respells read through the Portuguese lattice.

Gold is independent: the respelling strings below are the Priberam forms typed
out, and the expected IPA is the lattice output of that Portuguese spelling.
"""
import os
import re
import sys

import aportuguesador
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import benchmark  # noqa: E402

from tugaphone import phonemize
from tugaphone.codeswitch import _TOKEN, respell_foreign
from tugaphone.lattice_core import engine
from tugaphone.registry import foreign_respell_lang

#: (foreign word, Priberam respelling for pt-PT, pt-PT phones). Phones are fixed
#: literals: the Portuguese lattice reading of the respelling, and for a word
#: whose source ends in a consonant letter and whose respelling ends in
#: consonant plus "e" without the final [ɨ] (Infopédia gives no final vowel).
PT_PT_WORDS = [
    ("download", "daunelôude", "dawnɨˈloud"),
    ("scanner", "scânèr", "ˈskɐnɛɾ"),
    ("tweet", "tuíte", {"tuˈit", "ˈtwit"}),  # ⟨u⟩ before ⟨í⟩: a vowel or a glide
    ("skate", "squeite", "ˈskejtɨ"),
    ("mouse", "máuze", "ˈmawzɨ"),
    ("upload", "âpelôude", "ˈɐpɨloud"),
]

INFOPEDIA = os.path.join(os.path.dirname(__file__), "data", "loanwords_infopedia.tsv")

CONTACTS = ["none", "auto", "en", "es", "fr"]


@pytest.mark.parametrize("word,spelling,phones", PT_PT_WORDS)
@pytest.mark.parametrize("contact", CONTACTS)
def test_pt_pt_foreign_word_reads_its_respelling(word, spelling, phones, contact):
    assert phonemize(word, "pt-PT", contact) in ({phones} if isinstance(phones, str) else phones)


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


def _gold(word):
    with open(INFOPEDIA, encoding="utf-8") as f:
        rows = [line.rstrip("\n").split("\t") for line in f if not line.startswith("#")]
    gold = next(row[1] for row in rows[1:] if row[0] == word)
    return [re.sub(r"\(([^)]*)\)", r"\1", gold), re.sub(r"\([^)]*\)", "", gold)]


@pytest.mark.parametrize("word", ["chip", "blog", "site"])
@pytest.mark.parametrize("contact", ["none", "auto"])
def test_consonant_final_source_matches_infopedia(word, contact):
    distance, _ = benchmark.score_word(phonemize(word, "pt-PT", contact), _gold(word), word=word)
    assert distance == 0


@pytest.mark.parametrize("word", ["chip", "blog"])
def test_consonant_final_source_has_no_final_reduced_vowel(word):
    assert not phonemize(word, "pt-PT").endswith("ɨ")


def test_a_vowel_final_source_keeps_its_reduced_vowel():
    assert aportuguesador.respell("skate", "pt-PT") == "squeite"
    assert phonemize("skate", "pt-PT").endswith("ɨ")


def test_the_dropped_vowel_keeps_the_neighbours():
    assert phonemize("o blog novo", "pt-PT") == phonemize("o blog novo", "pt-PT", "auto")
    assert phonemize("o Chip, a casa", "pt-PT").split()[1:3] == phonemize("chip", "pt-PT").split() + ["ɐ"]


def test_other_lects_keep_the_final_reduced_vowel():
    # the rule covers European Portuguese only; the respelling of chip is "chipe"
    assert aportuguesador.respell("chip", "pt-PT") == "chipe"
    assert phonemize("chip", "pt-AO") == engine("pt-AO").transcribe("chipe")
    assert phonemize("chip", "pt-AO").endswith("ɨ")
