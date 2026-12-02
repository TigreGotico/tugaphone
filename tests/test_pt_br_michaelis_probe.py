"""pt-BR readings of Michaelis that tugaphone does not give.

``tests/data/pt_br_michaelis_probe.tsv`` holds rows of the Hugging Face dataset
TigreGotico/portuguese-unified-pronunciation-lexicon at revision
23898e1437dc77e84681bb7ce5580a9b3e2d04ba: region pt-BR, source Michaelis,
``ipa_narrow`` verbatim. Each row names one segment of the gold reading.

mid-vowel: the stressed vowel is open [ɔ ɛ] (hora ˈɔɾɐ, festa ˈfɛstɐ).
x: ⟨x⟩ between vowels reads [s] or [ks] (próximo ˈpɾɔsimu, fixo ˈfiksu).

Each test compares only that segment. The other segments of the gold use a
different notation for vowel reduction and are not part of the claim.
"""
import os
import re
import unicodedata

import pytest

from tugaphone import TugaPhonemizer

PROBE = os.path.join(os.path.dirname(__file__), "data", "pt_br_michaelis_probe.tsv")

_IPA_VOWELS = "aɐeɛiɨoɔuəʊɪ"
_LETTER_VOWELS = "aeiouáéíóúâêôãõàü"
_STRESSED = re.compile(f"ˈ[^{_IPA_VOWELS}]*([{_IPA_VOWELS}])")
#: One or more adjacent nuclei, each a vowel with its tilde and offglide.
_NUCLEI = re.compile(f"(?:[{_IPA_VOWELS}]̃?(?:[jw]̃?(?![{_IPA_VOWELS}]))?)+")
_LETTER_NUCLEI = re.compile(f"[{_LETTER_VOWELS}]+")

#: Mid-vowel rows that the o2i-lexicons floor already reads right.
READ_RIGHT = frozenset(
    "amarelo certo copo escola ferro festa guerra hora inverno loja melhor neve nosso nota nova obra pedra perna porta projeto prova resposta roda rosa sucesso velho volta zero".split()
)

REASONS = {
    "mid-vowel": "pt-BR stressed open mid vowel reads closed (needs orthography2ipa data)",
    "x": "pt-BR ⟨x⟩ between vowels reads [ʃ] for [s] or [ks] (orthography2ipa #2630)",
}


def stressed_vowel(ipa: str) -> str:
    """The first vowel after the primary stress mark."""
    return _STRESSED.search(unicodedata.normalize("NFD", ipa)).group(1)


def x_reading(word: str, ipa: str) -> str:
    """The consonants of ``ipa`` at the ⟨x⟩ of ``word``, for ⟨x⟩ between vowels.

    The vowel groups before ⟨x⟩ in the spelling count the nuclei before it in
    the reading.
    """
    before = len(_LETTER_NUCLEI.findall(word[:word.index("x")]))
    bare = re.sub("[ˈˌ.͡]", "", unicodedata.normalize("NFD", ipa))
    return _NUCLEI.split(bare)[before]


def segment(kind: str, word: str, ipa: str) -> str:
    return stressed_vowel(ipa) if kind == "mid-vowel" else x_reading(word, ipa)


def _rows():
    with open(PROBE, encoding="utf-8") as f:
        return [tuple(line.rstrip("\n").split("\t")) for line in f if not line.startswith("#")]


ROWS = _rows()


@pytest.fixture(scope="module")
def ph():
    return TugaPhonemizer()


@pytest.mark.parametrize("word,gold,kind,gold_segment,wrong_segment", ROWS)
def test_gold_row_has_its_segment(word, gold, kind, gold_segment, wrong_segment):
    assert segment(kind, word, gold) == gold_segment


@pytest.mark.parametrize(
    "word,kind,gold_segment",
    [
        pytest.param(
            word, kind, gold_segment,
            marks=() if kind == "mid-vowel" and word in READ_RIGHT else pytest.mark.xfail(
                strict=True, raises=AssertionError,
                reason=f"{REASONS[kind]}: reads [{wrong_segment}], Michaelis [{gold_segment}]",
            ),
        )
        for word, _, kind, gold_segment, wrong_segment in ROWS
    ],
)
def test_pt_br_reads_the_michaelis_segment(ph, word, kind, gold_segment):
    assert segment(kind, word, ph.phonemize_sentence(word, "pt-BR")) == gold_segment
