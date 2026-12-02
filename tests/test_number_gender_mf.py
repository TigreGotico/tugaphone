"""A numeral takes the gender of the noun after it, also when tugalex lists the noun as ``mf``.

Genders are those of the nouns in Portuguese dictionaries: coração m, moto f, visão f.
"""
import pytest

from tugaphone.text_normalization import normalize_text

XFAIL = pytest.mark.xfail(strict=True, raises=AssertionError,
                          reason="issue 592: tugalex gender mf reads as masculine")

CASES = [
    pytest.param("Vi 2 corações.", "Vi dois corações.", marks=XFAIL),
    pytest.param("Tenho 2 motos.", "Tenho duas motos.", marks=XFAIL),
    pytest.param("2 visões", "duas visões", marks=XFAIL),
    pytest.param("Tenho 21 motos.", "Tenho vinte e uma motos.", marks=XFAIL),
    pytest.param("Comprei 1 coração.", "Comprei um coração.", marks=XFAIL),
    ("2 cabeças", "duas cabeças"),
    ("2 caixas", "duas caixas"),
    ("Tenho 2 malas.", "Tenho duas malas."),
    ("Vi 2 pontas.", "Vi duas pontas."),
    ("Comprei 2 meias.", "Comprei duas meias."),
    ("2 câmaras", "duas câmaras"),
    ("22 caixas", "vinte e duas caixas"),
]


@pytest.mark.parametrize("text,expected", CASES)
def test_numeral_gender(text, expected):
    assert normalize_text(text, "pt-PT") == expected
