"""A tonic ⟨í ú⟩ after a vowel is a hiatus that carries the stress.

The Acordo Ortográfico 1990, Base X, 1.º writes the acute on a tonic ⟨i u⟩
preceded by a vowel "com que não formam ditongo" (juízes, saída, baú), so the
accent marks the stress and the hiatus at once. The acute is a spelling rule
and does not decide speech. The stress mark sits on the accented vowel. After
⟨a o u⟩ the vowel before it is a pretonic nucleus that reduces (⟨o⟩ → [u],
⟨a⟩ → [ɐ]). Before a stressed ⟨ú⟩, ⟨e i⟩ become the glide [j].

Source: TigreGotico/infopedia-pt-ipa (Infopédia, pt-PT), dataset revision
e8f7acad51983577baa894b589ca564251aa0979, rows: conteúdo kõˈtjudu,
peúga ˈpjuɡɐ, miúdo ˈmjudu (glide); saúde sɐˈud(ə), saída sɐˈidɐ (hiatus
kept after a). The dataset has no reúne row; ˈʁjunɨ follows the conteúdo and
peúga pattern.

Infopédia reduces the pretonic ⟨a⟩ before a stressed hiatus vowel in país
pɐˈiʃ, saúde sɐˈud(ə), ataúde ɐtɐˈud(ə), aí ɐˈi, faísca fɐˈiʃkɐ, baía bɐˈiɐ,
saída sɐˈidɐ and raiz ʀɐˈiʃ. It prints baú baˈu, and tugaphone gives bɐˈu.
The baú row is not in these tests until a second source settles it.

Unaccented ⟨ui oi⟩ are falling diphthongs and stay one syllable: Infopédia
reads cuidado [kujˈdadu] and muito [ˈmũj̃tu].
"""
from importlib.metadata import version

import pytest
from packaging.version import Version

from tugaphone import TugaPhonemizer

LECTS = ["pt-PT", "pt-PT-x-lisbon"]


@pytest.fixture(scope="module")
def ph():
    return TugaPhonemizer()


HIATUS = [
    ("proíbe", "pɾuˈibɨ"),
    ("juízes", "ʒuˈizɨʃ"),
    ("atribuído", "ɐtɾibuˈidu"),
    ("saída", "sɐˈidɐ"),
]

# Infopédia: ⟨e i⟩ before a stressed ⟨ú⟩ become [j] and the stress moves left.
GLIDE = [
    ("reúne", "ˈʁjunɨ"),
    ("conteúdo", "kõˈtjudu"),
    ("peúga", "ˈpjuɡɐ"),
    pytest.param(
        "miúdo", "ˈmjudu",
        marks=pytest.mark.xfail(
            Version(version("orthography2ipa")) < Version("7.148.1a1"),
            strict=True,
            reason="orthography2ipa before 7.148.1a1 keeps the iú hiatus (miˈudu); "
            "Infopédia glides it. "
            "https://github.com/TigreGotico/tugaphone/issues/586",
        ),
    ),
]


@pytest.mark.parametrize("lect", LECTS)
@pytest.mark.parametrize("word,expected", GLIDE)
def test_e_i_glide_before_stressed_u(ph, lect, word, expected):
    assert ph.phonemize_sentence(word, lect) == expected


@pytest.mark.parametrize("lect", LECTS)
@pytest.mark.parametrize("word,expected", HIATUS)
def test_stress_on_the_accented_hiatus_vowel(ph, lect, word, expected):
    assert ph.phonemize_sentence(word, lect) == expected


@pytest.mark.parametrize("lect", LECTS)
def test_saude_stress_on_the_accented_u(ph, lect):
    # Portal: sɐ.ˈu.dɨ. Only the stressed syllable is asserted: the lexicon
    # entry drops the final vowel, which is outside this rule.
    assert ph.phonemize_sentence("saúde", lect).startswith("sɐˈu")


DIPHTHONGS = [
    ("muito", "ˈmũj̃tu"),
    ("fui", "ˈfuj"),
    ("cuidado", "kujˈdadu"),
    ("foi", "ˈfoj"),
]


@pytest.mark.parametrize("lect", LECTS)
@pytest.mark.parametrize("word,expected", DIPHTHONGS)
def test_unaccented_diphthong_stays_one_syllable(ph, lect, word, expected):
    assert ph.phonemize_sentence(word, lect) == expected
