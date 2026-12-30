"""A hyphenated compound is one prosodic word with one primary stress.

Each element of a compound by juxtaposition keeps its own stress, and the
last one is the strongest: "pelo fato de ter cada radical o seu acento
tônico, sendo o último o mais forte e o que nos orienta na classificação
da posição do acento nas palavras compostas" (Bechara, *Moderna Gramática
Portuguesa*, p. 340, quoted in Ciberdúvidas, resposta 28042). So the last
element takes the primary mark ``ˈ`` and every earlier element takes the
secondary mark ``ˌ``, as the Portal da Língua Portuguesa writes
*guarda-chuva* ``gwˌaɾ|dɐ|ʃˈu|vɐ``.

A clitic joined by a hyphen is not a compound element. An enclitic
pronoun, an article or a preposition has no stress of its own and leans
on its host: *fala-se* is one prosodic word ``[ˈfalas]`` (Toneli 2011,
citing Vigário 2003). It takes no mark at all, neither ``ˈ`` nor ``ˌ``.
In mesoclisis the future or conditional ending after the pronoun is the
last stressed element, as the Portal writes *vê-lo-emos*
``vˌe|lu|ˈe|muʃ``.

Each expected row names its source. A row is a list with one entry per
hyphen element: ``(mark, syllable)`` gives the mark and the 0-based
syllable of that element it stands before, and ``None`` means no mark.
"""
import pytest

import re
import unicodedata

from tugaphone import TugaPhonemizer, phonemize

P, S = "ˈ", "ˌ"

# A syllable nucleus: a run of vowel symbols. The glides [j w] are not nuclei.
NUCLEUS = re.compile("[aɐeɛəɨioɔuʊɪ][\u0303]?")


def element_marks(ipa):
    """One entry per space-separated element: (mark, syllable) or None.

    The syllable is the count of nuclei before the mark.
    """
    out = []
    for element in unicodedata.normalize("NFD", ipa).split():
        marks = [(ch, len(NUCLEUS.findall(element[:i])))
                 for i, ch in enumerate(element) if ch in (P, S)]
        assert len(marks) <= 1, f"{element!r} carries two marks"
        out.append(marks[0] if marks else None)
    return out


PT_PT = [
    # Portal da Língua Portuguesa, Lisbon
    ("guarda-chuva", [(S, 0), (P, 0)]),     # gwˌaɾ|dɐ|ʃˈu|vɐ
    ("pisca-pisca", [(S, 0), (P, 0)]),      # pˌiʃ|kɐ|pˈiʃ|kɐ
    ("couve-flor", [(S, 0), (P, 0)]),       # kˌo|vɨ|flˈoɾ
    ("segunda-feira", [(S, 1), (P, 0)]),    # sɨ|gˌũ|dɐ|fˈɐj|ɾɐ
    ("norte-americano", [(S, 0), (P, 3)]),  # nˌɔɾ|tɨ|ɐ|mɨ|ɾi|kˈɐ|nu
    ("pé-de-meia", [(S, 0), None, (P, 0)]),  # pˌɛ|dɨ|mˈɐj|ɐ
    ("bem-me-quer", [(S, 0), None, (P, 0)]),  # bˌɐ̃j|mɨ|kˈɛɾ
    ("vê-lo-emos", [(S, 0), None, (P, 0)]),  # vˌe|lu|ˈe|muʃ
    # Infopédia: one primary, on the last element; the article is atonic
    ("lobo-da-alsácia", [(S, 0), None, (P, 1)]),  # lobudaɫˈsasjɐ
    # Infopédia: pronominal verbs, the enclitic is atonic
    ("amancebar-se", [(P, 3), None]),       # ɐmɐ̃səˈbars
    ("atreves-te", [(P, 1), None]),         # ɐˈtrɛvəʃt
    # Enclisis and mesoclisis (Acordo Ortográfico 1990, Base VIII, 1.º b:
    # dá-la(s), fá-lo(s)-ás): the pronoun is atonic, the verb keeps the
    # stress, and in mesoclisis the ending is the last stressed element.
    ("chamo-me", [(P, 0), None]),
    ("dá-lo", [(P, 0), None]),
    ("fá-lo-ia", [(S, 0), None, (P, 0)]),
]

PT_BR = [
    # Portal da Língua Portuguesa, Rio de Janeiro
    ("guarda-chuva", [(S, 0), (P, 0)]),     # gwˌaɦ|dɐ|ʃˈu|vɐ
    ("pé-de-meia", [(S, 0), None, (P, 0)]),  # pˌɛ|dʒi|mˈej|ɐ
    ("bem-me-quer", [(S, 0), None, (P, 0)]),  # bˌẽj|mi|kˈɛɾ
    ("vê-lo-emos", [(S, 0), None, (P, 0)]),  # vˌe|lʊ|ˈẽ|mʊʃ
]


@pytest.mark.parametrize("word,expected", PT_PT)
def test_compound_marks_pt_pt(word, expected):
    ipa = phonemize(word, "pt-PT")
    assert element_marks(ipa) == expected, ipa


@pytest.mark.parametrize("word,expected", PT_BR)
def test_compound_marks_pt_br(word, expected):
    ipa = phonemize(word, "pt-BR")
    assert element_marks(ipa) == expected, ipa


# The lexicon has a row for the whole compound, and orthography2ipa can write it
# without a space. The syllable is counted from the start of the compound.
# Portal da Língua Portuguesa, Lisbon: gwˌaɾ|dɐ|nɔ|tˈuɾ|nu
def test_a_compound_with_a_lexicon_row_has_the_same_marks(phonemizer):
    for ipa in (phonemize("guarda-noturno", "pt-PT"), phonemizer.phonemize_sentence("guarda-noturno", "pt-PT")):
        text = unicodedata.normalize("NFD", ipa)
        marks = [(ch, len(NUCLEUS.findall(text[:i]))) for i, ch in enumerate(text) if ch in (P, S)]
        assert marks == [(S, 0), (P, 3)], ipa


@pytest.mark.parametrize("word,_", PT_PT)
def test_compound_has_one_primary(word, _):
    ipa = phonemize(word, "pt-PT")
    assert ipa.count(P) == 1, ipa


def test_space_separated_words_keep_their_own_primary():
    """Only the hyphen joins a compound: two words keep two primaries."""
    ipa = phonemize("guarda chuva", "pt-PT")
    assert element_marks(ipa) == [(P, 0), (P, 0)], ipa


def test_compound_inside_a_sentence():
    """The compound rule stops at the whitespace around the compound."""
    ipa = phonemize("guarda-chuva amarelo", "pt-PT")
    assert element_marks(ipa) == [(S, 0), (P, 0), (P, 2)], ipa


@pytest.fixture(scope="module")
def phonemizer():
    return TugaPhonemizer()


def mark_kinds(expected):
    return [entry[0] if entry else None for entry in expected]


@pytest.mark.parametrize("lang,word,expected",
                         [("pt-PT", w, e) for w, e in PT_PT] + [("pt-BR", w, e) for w, e in PT_BR])
def test_pipeline_compound_marks(lang, word, expected, phonemizer):
    """The pipeline goes through orthography2ipa, which gives a hyphen-joined
    group one primary on its last stressed element."""
    ipa = phonemizer.phonemize_sentence(word, lang)
    assert [m[0] if m else None for m in element_marks(ipa)] == mark_kinds(expected), ipa


def test_pipeline_space_separated_words_keep_their_own_primary(phonemizer):
    ipa = phonemizer.phonemize_sentence("guarda chuva", "pt-PT")
    assert [m[0] if m else None for m in element_marks(ipa)] == [P, P], ipa
