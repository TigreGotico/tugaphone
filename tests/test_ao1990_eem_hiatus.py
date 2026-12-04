"""pt-PT -eem verb forms read the same with and without the circumflex.

Acordo Ortográfico 1990, Base IX, item 7: "Prescinde-se de acento circunflexo nas
formas verbais paroxítonas que contêm um e tónico/tônico oral fechado em hiato com
a terminação -em da 3ª pessoa do plural" (creem, deem, leem, veem, ...). The rule
names the closed e for every such form, so antedeem (a derivative of deem) reads
closed [e] like the listed forms; the list is examples.
"""
import pytest

from tugaphone import phonemize

XFAIL = pytest.mark.xfail(strict=False, raises=AssertionError,
                          reason="issue 593: unmarked -eem reads open [ɛ], circumflex reads closed [e]. "
                          "passes from the orthography2ipa #2947 alpha")

PAIRS = ["deem dêem", "leem lêem", "veem vêem", "creem crêem", "antedeem antedêem"]


@pytest.mark.parametrize("pair", [pytest.param(p, id=p.split()[0], marks=XFAIL) for p in PAIRS])
def test_same_reading_with_and_without_circumflex(pair):
    bare, marked = pair.split()
    assert phonemize(bare, "pt-PT") == phonemize(marked, "pt-PT")
