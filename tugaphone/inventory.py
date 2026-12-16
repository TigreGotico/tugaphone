"""The code points that tugaphone can emit for each lect.

``scripts/build_inventory.py`` writes ``data/inventory.json`` from the
orthography2ipa spec of each lect and its packaged lexicon.
"""
import functools
import json
from pathlib import Path

from tugaphone.registry import resolve_lect


@functools.cache
def _data() -> dict:
    with open(Path(__file__).parent / "data" / "inventory.json", encoding="utf-8") as f:
        return {lect: {part: frozenset(points) for part, points in sets.items()}
                for lect, sets in json.load(f).items()}


def phones(lect: str) -> frozenset:
    """The segmental code points of ``lect``: letters, modifier letters and diacritics."""
    return _data()[resolve_lect(lect)]["phones"]


def marks(lect: str) -> frozenset:
    """The code points that the engine writes between or across segments: stress marks, space, syllable dot, linking tie and tie bars."""
    return _data()[resolve_lect(lect)]["marks"]


def inventory(lect: str) -> frozenset:
    """Every code point that ``phonemize(text, lect)`` writes with ``contact="none"``.

    Input punctuation that passes through unchanged is not in the set. The code
    points are those of the output string, which is NFC: a nasal vowel is one
    code point where Unicode has one (õ), else a base and U+0303 (ɐ̃). An alias
    takes the set of its lect, and an unknown code warns and takes the
    ``resolve_lect`` fallback, as ``phonemize`` does.
    """
    return phones(lect) | marks(lect)
