"""pt-PT -eem verb forms read the same with and without the circumflex.

Acordo Ortográfico 1990, Base IX, item 7: "Prescinde-se de acento circunflexo nas
formas verbais paroxítonas que contêm um e tónico/tônico oral fechado em hiato com
a terminação -em da 3ª pessoa do plural" (creem, deem, leem, veem, ...). The rule
names the closed e for every such form, so antedeem (a derivative of deem) reads
closed [e] like the listed forms; the list is examples.
"""
import pytest

from tugaphone import phonemize


def xfail(strict):
    return pytest.mark.xfail(strict=strict, raises=AssertionError,
                             reason="issue 593: unmarked -eem reads open [ɛ], circumflex reads closed [e]")


# The engine that has TigreGotico/orthography2ipa#3397 reads all but antedeem.
PAIRS = ["deem dêem", "leem lêem", "veem vêem", "creem crêem", "antedeem antedêem"]


@pytest.mark.parametrize("pair", [pytest.param(p, id=p.split()[0], marks=xfail(strict=p.startswith("ante"))) for p in PAIRS])
def test_same_reading_with_and_without_circumflex(pair):
    bare, marked = pair.split()
    assert phonemize(bare, "pt-PT") == phonemize(marked, "pt-PT")
