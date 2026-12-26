"""Write tugaphone/data/inventory.json: the code points each lect can emit.

For each lect of ``tugaphone.list_dialects()``, the set is the code points of
``orthography2ipa.emission_inventory`` for the lect spec with the lexicon of
``tugaphone.pipeline(lect)``, plus the stress marks and the word space that
the engine writes. The engine output is NFC, so the set also holds the one
code point that NFC makes of a base and a combining mark of the set (y and the
tilde give U+1EF9). ``--check`` fails when a lect emits a code point that the
committed file does not list. A listed code point that the installed
orthography2ipa does not emit is no failure: the file also covers its next version.
"""
import argparse
import json
import sys
import unicodedata
import warnings
from pathlib import Path

from orthography2ipa import STRESS_MARKS, emission_inventory, get

from tugaphone import list_dialects, pipeline

OUT = Path(__file__).resolve().parent.parent / "tugaphone" / "data" / "inventory.json"

#: Signs that the engine puts between or across segments, never inside one.
MARKS = frozenset(STRESS_MARKS) | {" ", ".", "‿", "͜", "͡"}


def build() -> dict:
    data = {}
    for lect in list_dialects():
        lexicon = pipeline(lect).lexicon
        emissions = emission_inventory(get(lect), lexicon=lexicon)
        points = set("".join(emissions)) | set(STRESS_MARKS) | {" "}
        combining = [c for c in points if unicodedata.combining(c)]
        joined = (unicodedata.normalize("NFC", base + mark) for base in points for mark in combining)
        points |= {c for c in joined if len(c) == 1}
        data[lect] = {"phones": sorted(points - MARKS), "marks": sorted(points & MARKS)}
        print(f"{lect}: {len(lexicon)} lexicon words, {len(emissions)} emissions in, "
              f"{len(points)} code points out", file=sys.stderr)
    print(f"{len(data)} lects", file=sys.stderr)
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true",
                        help="exit 1 if a lect emits a code point that the committed file lacks")
    args = parser.parse_args()
    warnings.simplefilter("ignore")
    data = build()
    if args.check:
        committed = json.loads(OUT.read_text(encoding="utf-8"))
        missing = {f"{lect} {kind}": sorted(set(points) - set(committed.get(lect, {}).get(kind, ())))
                   for lect, kinds in data.items() for kind, points in kinds.items()}
        missing = {where: points for where, points in missing.items() if points}
        if missing:
            print(f"{OUT} lacks {missing}: run scripts/build_inventory.py", file=sys.stderr)
            return 1
        return 0
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
