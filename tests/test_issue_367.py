"""A place name that only starts with pt-BR-x-rio is not Rio de Janeiro."""

import pytest

from tugaphone import is_supported, resolve_lect

PLACES = ["pt-BR-x-rio-branco", "pt-BR-x-rio-claro", "pt-BR-x-rio-verde"]


@pytest.mark.parametrize("tag", PLACES)
def test_other_rio_place_falls_back_with_warning(tag):
    assert not is_supported(tag)
    with pytest.warns(UserWarning, match="not a tugaphone lect"):
        assert resolve_lect(tag) == "pt-BR"


def test_rio_grande_do_norte_is_not_supported():
    assert not is_supported("pt-BR-x-rio-grande-do-norte")
    with pytest.warns(UserWarning, match="not a tugaphone lect"):
        assert resolve_lect("pt-BR-x-rio-grande-do-norte") == "pt-BR"


@pytest.mark.parametrize("tag,lect", [
    ("pt-BR-x-rio", "pt-BR-x-rj"),
    ("pt-BR-x-rio-janeiro", "pt-BR-x-rj"),
    ("pt-BR-x-rio-janeiro-centro", "pt-BR-x-rj"),
    ("pt-BR-x-rio-grande-do-sul", "pt-BR-x-sul"),
])
def test_rio_de_janeiro_and_rio_grande_do_sul_keep_their_lects(tag, lect):
    assert resolve_lect(tag) == lect
