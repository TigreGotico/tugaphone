#!/usr/bin/env python3
"""Write the orthography2ipa loom fragments of tugaphone, one file per lect.

A fragment holds the ``respell`` map that gives, for each word, the spelling that
``phonemize`` reads after its pre-engine steps: the foreign respelling, the
spelling step (desacordo_ortografico) and the context-free bifonia marks. The
map comes from the real tugaphone and bifonia functions run on candidate words.
The runtime of ``phonemize`` does not read the files.

Usage::

    python scripts/build_loom_fragments.py --out DIR [--lects pt-PT,pt-BR]
"""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from pathlib import Path
from typing import Dict, Iterable, List, Set, Tuple

import aportuguesador
import bifonia
import desacordo_ortografico
from bifonia import _DIACRITIZED, add_extra_diacritics
from orthography2ipa import packaged_lexicon

from tugaphone.codeswitch import final_vowel_dropped, respell_foreign
from tugaphone.lattice_core import normalize_spelling
from tugaphone.registry import PACKAGED_LEXICON_LECTS, list_dialects

DEFAULT_LECTS = ("pt-PT", "pt-BR")

#: Rules that the fragments cannot express. Each name is a host hook or a known gap.
UNSUPPORTED = [
    "expand: normalize_text reads numbers, dates, times, money, measures and abbreviations",
    "mark: bifonia chooses the vowel of a homograph from its sentence context",
    "respell_foreign: aportuguesador respells a hyphenated word part by part and keeps a title name",
    "mark after spelling: a respelled word that is a bifonia homograph takes its mark from the context, and the mark runs before the respell",
    "spelling rules: a word that no desacordo_ortografico table lists keeps its spelling",
    "hyphen merge: the pt-BR rules join manda-chuva into mandachuva, and the IR tokenizer splits at the hyphen",
]

#: desacordo_ortografico Lexicon attributes that are word lists, not spelling tables.
_NOT_SPELLING_TABLES = {"wordset"}

#: One sentence frame for each context a bifonia mark can depend on. ``{}`` is the word.
_FRAMES = (
    "{}", "o {}", "a {}", "um {}", "os {}", "as {}", "eu {}", "ele {}", "nós {}", "não {}",
    "para o {}", "{} o", "{} de", "{} que", "{} aqui.", "eu quero {}", "ele vai {}", "muito {}",
    "o {} é bom.", "ela {} sempre.", "um {} grande", "{}, mas não.", "{}, Rui, e saio.",
    "Ele disse {}.", "Vi o João {}.", "{} e jantar.",
)

_LETTERS = re.compile(r"[^\W\d_]+")


def _strings(table) -> Iterable[str]:
    if isinstance(table, dict):
        for key, value in table.items():
            yield key
            if isinstance(value, str):
                yield value
    elif isinstance(table, (set, frozenset)):
        yield from (item for item in table if isinstance(item, str))


def desacordo_words() -> Set[str]:
    """Every word that a spelling table of desacordo_ortografico lists."""
    lexicon = desacordo_ortografico.get_lexicon()
    words: Set[str] = set()
    for name in dir(lexicon):
        if name.startswith("_") or name in _NOT_SPELLING_TABLES:
            continue
        words.update(_strings(getattr(lexicon, name)))
    return words


def foreign_words() -> Set[str]:
    """Every aportuguesador key and its generated plural."""
    keys = set(aportuguesador.entries())
    return keys | {key + "s" for key in keys}


def bifonia_words(lect: str) -> Set[str]:
    return (set(bifonia.AMBIGUOUS_WORDS) | set(bifonia.PLURAL_OF)
            | set(bifonia.context_free_marks(lect)))


def _form(word: str, stem: str, sense: str, overrides: dict, sense_marks: dict) -> str | None:
    """The form that ``add_extra_diacritics`` writes for ``word`` in ``sense``."""
    ending = word[len(stem):]
    if stem in overrides:
        return overrides[stem] and overrides[stem] + ending
    if (stem, sense) in sense_marks:
        return sense_marks[(stem, sense)] and sense_marks[(stem, sense)] + ending
    return _DIACRITIZED.get((word, sense))


def constant_marks(lect: str, words: Iterable[str]) -> Dict[str, str]:
    """The words that ``add_extra_diacritics`` marks the same way in every context.

    A word qualifies when every sense of it in the bifonia tables gives one form,
    and the function gives that form in every sentence frame, capitalised or not.
    """
    overrides, sense_marks = bifonia.lect_overrides(lect), bifonia.lect_sense_marks(lect)
    free = bifonia.context_free_marks(lect)
    compound = bifonia.voc("compound_prefix_words")
    found: Dict[str, str] = {}
    for word in sorted(words):
        if word in compound:
            continue
        if word in bifonia.AMBIGUOUS_WORDS:
            stem = bifonia.PLURAL_OF.get(word, word)
            senses = bifonia.SENSE_POS.get(stem, {})
            forms = {_form(word, stem, sense, overrides, sense_marks) for sense in senses}
        else:
            forms = {free.get(word)}
        if len(forms) != 1:
            continue
        (mark,) = forms
        if not mark or mark == word:
            continue
        if all(_same(frame, word, mark, lect) for frame in _FRAMES):
            found[word] = mark
    return found


def _same(frame: str, word: str, mark: str, lect: str) -> bool:
    for plain, marked in ((word, mark), (word.capitalize(), mark.capitalize())):
        if add_extra_diacritics(frame.format(plain), lect) != frame.format(marked):
            return False
    return True


def respelled(word: str, lect: str, lexicon: dict, marks: Dict[str, str]) -> Tuple[str, bool]:
    """The spelling that ``phonemize`` reads for ``word`` before its rules, in today's order.

    The flag tells that a bifonia mark changed the spelling. The lexicon looks a word up
    by its unmarked spelling, so a word that it holds takes no mark.
    """
    spelled = normalize_spelling(respell_foreign(word, lect, lexicon), lect)
    if spelled in marks and spelled not in lexicon:
        return marks[spelled], True
    return spelled, False


def _is_token(word: str) -> bool:
    """A key the IR can reach: one lowercase NFC word of letters, with no hyphen."""
    return (word == unicodedata.normalize("NFC", word.casefold())
            and _LETTERS.fullmatch(word) is not None)


def build_respell(lect: str) -> Tuple[Dict[str, str], Dict[str, str], dict]:
    """The ``respell.words`` map of ``lect``, the ``words`` map of phones for the
    loanwords that lose their final [ɨ], and the counts of the build."""
    lexicon = packaged_lexicon(lect, patches=True) if lect in PACKAGED_LEXICON_LECTS else {}
    foreign = foreign_words()
    spelling = desacordo_words()
    bifonia_set = bifonia_words(lect)
    marks = constant_marks(lect, bifonia_set)
    candidates = foreign | spelling | set(lexicon) | bifonia_set | set(marks.values())
    candidates = {w.casefold() for w in candidates}
    words: Dict[str, str] = {}
    phones: Dict[str, str] = {}
    marked = homographs = 0
    skipped = {"key not a token": 0, "value not a token": 0}
    for word in sorted(candidates):
        if not _is_token(word):
            skipped["key not a token"] += 1
            continue
        if word not in lexicon:
            ipa = final_vowel_dropped(word, respell_foreign(word, lect, lexicon), lect)
            if ipa is not None:
                phones[word] = ipa
                continue
        out, has_mark = respelled(word, lect, lexicon, marks)
        out = out.casefold()
        if out == word:
            continue
        if not _is_token(out):
            skipped["value not a token"] += 1
            continue
        words[word] = out
        marked += has_mark
        homographs += out in bifonia.AMBIGUOUS_WORDS and not has_mark
    stats = {
        "lect": lect,
        "candidates": len(candidates),
        "rows": len(words),
        "phone_rows": len(phones),
        "bifonia_constant": len(marks),
        "bifonia_rows": marked,
        "rows_to_homograph": homographs,
        "skipped": skipped,
    }
    return words, phones, stats


def build_fragment(lect: str) -> Tuple[dict, dict]:
    words, phones, stats = build_respell(lect)
    fragment = {"ir_version": 1, "langs": [lect], "words": phones,
                "respell": {"words": words}, "unsupported": UNSUPPORTED}
    return fragment, stats


def main(argv: List[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True, type=Path, help="directory for the fragment files")
    ap.add_argument("--lects", default=",".join(DEFAULT_LECTS), help="comma-separated lect codes")
    args = ap.parse_args(argv)
    lects = [c.strip() for c in args.lects.split(",") if c.strip()]
    unknown = sorted(set(lects) - set(list_dialects()))
    if unknown:
        ap.error(f"not a tugaphone lect: {', '.join(unknown)}")
    args.out.mkdir(parents=True, exist_ok=True)
    for lect in lects:
        fragment, stats = build_fragment(lect)
        path = args.out / f"{lect}.json"
        path.write_text(json.dumps(fragment, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                        encoding="utf-8")
        print(f"{path}: {stats['candidates']} candidates in, {stats['rows']} rows out, "
              f"{stats['bifonia_rows']} bifonia rows, "
              f"{stats['rows_to_homograph']} rows that end in an unmarked homograph, skipped {stats['skipped']}")


if __name__ == "__main__":
    main()
