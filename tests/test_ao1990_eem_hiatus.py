"""pt-PT -eem verb forms read the same with and without the circumflex.

Acordo Ortográfico 1990, Base IX, item 7: "Prescinde-se de acento circunflexo nas
formas verbais paroxítonas que contêm um e tónico/tônico oral fechado em hiato com
a terminação -em da 3ª pessoa do plural" (creem, deem, leem, veem, ...). The rule
names the closed e for every such form, so antedeem (a derivative of deem) reads
closed [e] like the listed forms; the list is examples.
"""
import pytest
from orthography2ipa import get

from tugaphone import phonemize

# The orthography2ipa rule PT_EEM_CLOSE closes the vowel. The mark follows the
# rule and not a version number: the orthography2ipa pull request that adds the
# rule runs this suite before a release carries it.
ENGINE_CLOSES_EEM = any(rule.id == "PT_EEM_CLOSE" for rule in get("pt-PT").allophone_rules)
XFAIL = pytest.mark.xfail(not ENGINE_CLOSES_EEM, strict=True, raises=AssertionError,
                          reason="issue 593: unmarked -eem reads open [ɛ], circumflex reads closed [e]")

PAIRS = ["deem dêem", "leem lêem", "veem vêem", "creem crêem", "antedeem antedêem"]


@pytest.mark.parametrize("pair", [pytest.param(p, id=p.split()[0], marks=XFAIL) for p in PAIRS])
def test_same_reading_with_and_without_circumflex(pair):
    bare, marked = pair.split()
    assert phonemize(bare, "pt-PT") == phonemize(marked, "pt-PT")
