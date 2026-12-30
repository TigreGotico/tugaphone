"""A numeral takes the gender of the noun after it. tugalex gives the gender of the noun.

Genders are those of the nouns in Portuguese dictionaries: coração m, moto f, visão f.
"""
import pytest

from tugaphone.text_normalization import normalize_text

CASES = [
    ("Vi 2 corações.", "Vi dois corações."),
    ("Tenho 2 motos.", "Tenho duas motos."),
    ("2 visões", "duas visões"),
    ("Tenho 21 motos.", "Tenho vinte e uma motos."),
    ("Comprei 1 coração.", "Comprei um coração."),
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
