"""Hiatus before the diminutive suffixes: *Vinha* reads *V.inha*.

A vowel that meets the ``-inh-`` of a diminutive, or of a word
lexicalised from one, does not diphthongise. *rainha* is ``ra.i.nha``
with the ``i`` as a nucleus of its own, not ``rai.nha`` with a falling
``[aj]``. The break decides two things at once: the suffix vowel
becomes the penult and takes the stress, and the vowel before it stays
atonic and reduces.

The ``u`` of ``qu``/``gu`` is a graphic filler rather than a nucleus,
so *mesquinho* and *amiguinho* keep ``qui``/``gui`` whole, and a
consonant before the suffix leaves nothing to break, so *cozinha* and
*farinha* are untouched.

Syllabification already places the suffix vowel correctly for every
word below. These cases are the guard on that: they run the real
pipeline and lock the outcome so a syllabifier change cannot silently
turn the hiatus back into a diphthong.
"""
import pytest

import re
import unicodedata

from tugaphone import phonemize

# A vowel, an optional stress mark, then [i] before [ɲ]: the [i] is a nucleus
# of its own after another nucleus, so the two are in hiatus. The mark after
# [i] is the later stress of a verb (embainhar ẽbɐiˈɲaɾ).
# A pretonic ⟨o u⟩ can be the glide [w]: Infopédia moinho ˈmwiɲu. Mateus &
# d'Andrade 1998, §1.3 describe it for a high vowel before a vowel.
HIATUS_BEFORE_NH = re.compile("[aɐeɛəɨioɔuʊw][\u0303]?[ˈˌ]?i[ˈˌ]?ɲ")


def ipa(word):
    return phonemize(word, "pt-PT").strip()


# Vowel + -inh-: the suffix vowel is a syllable of its own and carries
# the stress.
HIATUS_WORDS = [
    "rainha", "rainhas", "moinho", "moinhos", "campainha", "bainha",
    "bainhas", "ladainha", "tainha", "sainha", "remoinho",
    "embainhar", "amoinhar", "arruinhar",
    "cainho", "azoinha",
]

# Controls: -inha/-inho after a consonant, and true diphthongs that
# must survive untouched.
DIPHTHONG_CONTROLS = [
    "cozinha", "vizinha", "sozinho", "farinha", "galinha", "andorinha",
    "raia", "moita", "boina", "baixinho", "pauzinho", "coisinha",
    "mesquinho", "amiguinho", "saquinho", "rosquinha",
]


@pytest.mark.parametrize("word", HIATUS_WORDS)
def test_suffix_vowel_is_its_own_syllable(word):
    out = unicodedata.normalize("NFD", ipa(word))
    assert HIATUS_BEFORE_NH.search(out), f"{word}: expected a hiatus before [ɲ], got {out}"


@pytest.mark.parametrize("word", DIPHTHONG_CONTROLS)
def test_controls_keep_their_syllabification(word):
    out = unicodedata.normalize("NFD", ipa(word))
    assert not HIATUS_BEFORE_NH.search(out), f"{word}: must not gain a hiatus break, got {out}"


@pytest.mark.parametrize("word,expected", [
    ("rainha", "ʁɐ·ˈi·ɲɐ"),
    ("campainha", "kɐ̃·pɐ·ˈi·ɲɐ"),
    ("bainha", "bɐ·ˈi·ɲɐ"),
    ("ladainha", "lɐ·dɐ·ˈi·ɲɐ"),
    ("tainha", "tɐ·ˈi·ɲɐ"),
    ("cozinha", "ku·ˈzi·ɲɐ"),
    ("vizinha", "vi·ˈzi·ɲɐ"),
    ("farinha", "fɐ·ˈɾi·ɲɐ"),
    ("raia", "ˈʁaj·ɐ"),  # Infopédia ˈʀajɐ, with [a] (praia ˈprajɐ)
    ("moita", "ˈmoj·tɐ"),
])
def test_european_portuguese_ipa(word, expected):
    """The expected forms carry syllable dots; the output carries none."""
    assert ipa(word) == expected.replace("·", "")


def test_sozinho_keeps_or_reduces_the_vowel_of_so():
    # Infopédia sɔˈziɲu, which prints no secondary stress; the other form
    # reduces the vowel of só.
    assert ipa("sozinho").replace("ˌ", "") in {"suˈziɲu", "sɔˈziɲu"}


def test_moinho_has_a_vowel_or_a_glide():
    # Infopédia ˈmwiɲu; the other form keeps the two vowels.
    assert ipa("moinho") in {"muˈiɲu", "ˈmwiɲu"}


