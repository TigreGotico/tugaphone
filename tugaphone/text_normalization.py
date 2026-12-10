"""Text rewrites around text2spoken, the reader of numbers, dates and times.

:func:`normalize_text` is the ``expand`` step of the pipeline after the
spelling step. It expands the abbreviations of the tables below,
letter-spelled acronyms and letter-digit codes, which text2spoken leaves as
written. :func:`tugaphone.number_utils.read_numbers` then reads the numbers:
text2spoken first, and tugaphone's fallback rewrites for the forms that it
leaves as written. Last, Roman numerals that text2spoken left are read.

The digit rewrites (:func:`split_number_ranges`, :func:`expand_clock_times`,
:func:`separate_unit_symbols`) live in :mod:`tugaphone.number_utils` and are
importable from here too.

The reading rules for ranges, clock times, separators, abbreviations, and
regnal numerals are ported from the European-Portuguese TTS front-end
tts_eu_pt (https://github.com/logus2k/tts_eu_pt), written by Antonio Cruz
and released under the Apache License 2.0. The rules from that project's
``tts_eu_pt/g2p.py`` were reimplemented here in tugaphone's own idiom; one
rule was deliberately left out: the original elides "vinte e cinco" to
"vinte cinco" in the twenties, but standard European Portuguese keeps the
conjunction, so tugaphone always reads "vinte e cinco".
"""
from __future__ import annotations

import functools
import json
import re
from collections.abc import Callable
from pathlib import Path

from tugalex import TugaLexicon

from tugaphone.number_utils import (
    UNIT_NAMES, _SIGNED_NUMBER, expand_clock_times, read_numbers,
    separate_unit_symbols, split_number_ranges, text2spoken_reading, text2spoken_tag,
    warn_unread_digits)

_DATA = Path(__file__).parent / "data"


def _name_gender(word: str) -> str:
    """The gender a name gives a title or an ordinal, from tugalex: a name of
    both genders, or a word that is not a name, gives masculine. A name in
    capitals ("ANA") has the gender of the name ("Ana")."""
    if word.isupper():
        word = word.title()
    return "feminine" if TugaLexicon.get_given_name_gender(word) == "f" else "masculine"


# ---------------------------------------------------------------------------
# Abbreviations. Two groups:
#
# * UNCONDITIONAL: expanded wherever they appear, with no regard to what
#   follows -- section/reference markers ("vs.", "pág./págs.", "tel.",
#   "art.", "fig.", "cap.", "séc.") and place-name abbreviations ("Av.",
#   "R.", "Lx.", "n.º"/"nº") that stand for the same word whether followed
#   by a capitalised name, a lowercase word, or end of sentence.
# * NAME-INTRODUCING: "D." is expanded only right before a capitalised word
#   (the name it introduces): alone it is as often an initial or a letter.
#   It reads "Dona" before a feminine given name ("D. Maria") and "Dom"
#   otherwise: "D." is the abbreviation "de dom e de dona" (Priberam).
#   The personal titles "Sr.", "Dr.", "Eng.", "Prof." and their feminine and
#   plural forms stand for one word wherever they appear ("o Sr. presidente",
#   "os Srs. deputados", "falei com o Dr."), so they are unconditional.
#
# Forms with a superscript ending ("Sr.ª", "Sr.as", "n.os", "Ex.mo") match no
# ordinary word, so they are unconditional. The expansions follow the
# Vocabulário Ortográfico of the Academia das Ciências de Lisboa ("Sr.ª"
# senhora, "V. Ex.ª" Vossa Excelência, "S. Ex.ª" Sua Excelência, "Ex.mo"
# Excelentíssimo, "Dr.ª" Doutora, "Eng.ª" Engenheira, "prof.ª" professora)
# and the vocabularies quoted by Ciberdúvidas: 33650 ("Srs.", "Sr.as",
# "VV. Ex.as", "V. Exas.", "Exmos.") and 15826 ("n.os", "Ex.as").
# ---------------------------------------------------------------------------
_UNCONDITIONAL_ABBREVIATIONS = {
    "vs.": "versus",
    "pág.": "página",
    "págs.": "páginas",
    "tel.": "telefone",
    "art.": "artigo",
    "fig.": "figura",
    "cap.": "capítulo",
    "séc.": "século",
    "Av.": "Avenida",
    "R.": "Rua",
    "Lx.": "Lisboa",
    "n.º": "número",
    "nº": "número",
    "N.º": "número",
    "Nº": "número",
    "n.os": "números",
    "nºs": "números",
    "Nºs": "números",
    "N.os": "números",
    "Sr.ª": "Senhora",
    "Sr.as": "Senhoras",
    "Dr.ª": "Doutora",
    "Eng.ª": "Engenheira",
    "Prof.ª": "Professora",
    "Ex.ª": "Excelência",
    "Ex.as": "Excelências",
    "Exa.": "Excelência",
    "Exas.": "Excelências",
    "Ex.mo": "Excelentíssimo",
    "Ex.ma": "Excelentíssima",
    "Ex.mos": "Excelentíssimos",
    "Ex.mas": "Excelentíssimas",
    "Exmo.": "Excelentíssimo",
    "Exma.": "Excelentíssima",
    "Exmos.": "Excelentíssimos",
    "Exmas.": "Excelentíssimas",
    "Sr.": "Senhor",
    "Sra.": "Senhora",
    "Srs.": "Senhores",
    "Sras.": "Senhoras",
    "Dr.": "Doutor",
    "Dra.": "Doutora",
    "Eng.": "Engenheiro",
    "Prof.": "Professor",
}
# Reference markers stand before the number of a part of a text ("cap. 3",
# "art. 5.º", "séc. XIX"). Capitalised at the start of a sentence or a
# reference, they expand only before that number: "Cap." before a name is
# also the military rank, and "Art." a name.
_REFERENCE_MARKERS = frozenset({"cap.", "art.", "fig.", "pág.", "págs.", "séc.", "tel."})
_CAPITALISED_MARKERS = {
    key.capitalize(): _UNCONDITIONAL_ABBREVIATIONS[key].capitalize()
    for key in _REFERENCE_MARKERS
}
_HONORIFIC_ABBREVIATIONS = {
    "D.": "Dom",
}
# Nouns a capital letter labels ("a vitamina D.", "a alínea D."): after them
# "D." is the letter, whatever word follows.
_LETTER_LABEL_NOUNS = frozenset({
    "vitamina", "letra", "alínea", "classe", "grupo", "tipo", "plano",
})
# A capitalised article after "D." starts a new sentence, so "D." is a letter
# there ("D. As vantagens são claras.").
_SENTENCE_ARTICLES = frozenset({"A", "As", "O", "Os"})

# "V." and "S." are the possessive of a following "Excelência" form only:
# alone, "V." is a letter or a Roman numeral and "S." is "São".
_POSSESSIVES = {
    "V.": ("Vossa", "Vossas"),
    "VV.": ("Vossas", "Vossas"),
    "Vv.": ("Vossas", "Vossas"),
    "S.": ("Sua", "Suas"),
}
_EXCELENCIA_PLURAL = {"Ex.as": True, "Exas.": True, "Ex.ª": False, "Exa.": False}
# The possessive written with no space before the form ("V.Exa.").
_GLUED_POSSESSIVE = re.compile(r"(?<![\w.])(VV?|Vv|S)\.(?=Ex(?:\.ª|\.as|as?\.))")
# Punctuation after an abbreviation's own period ("V. Ex.ª, obrigado").
_ABBREVIATION_TRAIL = ",;:!?)\"”»"

# pt-BR only. ABL, Vocabulário Ortográfico, list of reductions: "apto"
# apartamento (printed there with no period), "Ltda." limitada, "S.A."
# sociedade anônima (read by its letters, "ésse á", as Brazilians say it),
# "Prof.ª" professora, "dep." departamento, "obs." observação, "ex." exemplo,
# "tel." telefone. "Profa.", "depto." and "bl." (bloco) have no source. The
# forms match in any case ("Apto.", "LTDA."). "Obs.:" and "Ex.:" expand only
# before their colon, because "ex." is also "exército" and "Ex.ª" is another
# word. "bl." and "apto." expand only before a letter or a number that labels
# the block or the flat: at a sentence end "apto." is the adjective.
_BR_ABBREVIATIONS = {
    "profa.": "professora", "apto.": "apartamento", "depto.": "departamento",
    "ltda.": "limitada", "tel.": "telefone",
}
_BR_TITLES = frozenset({"professora", "telefone"})
_BR_LABELS = {"Obs.": "Observação", "Ex.": "Exemplo"}
_BR_LETTER_ABBREVIATION = "S.A."
_BLOCK_LABEL = re.compile(r"[A-Z]|\d+[A-Za-z]?")
_BLOCK_CAPITAL = re.compile(r"[A-Z]")

# Weekday abbreviations. No dictionary lists them; they are the common ones in
# calendars and opening hours. Most of them are also a word ("dom", "ter") or
# end a sentence, so they expand only with evidence of a weekday, see
# ``_is_weekday``. "sáb." is no other word.
_WEEKDAYS = {
    "seg.": "segunda-feira", "ter.": "terça-feira", "qua.": "quarta-feira",
    "qui.": "quinta-feira", "sex.": "sexta-feira", "sáb.": "sábado", "dom.": "domingo",
}
# Words that join two weekday abbreviations ("seg. a sex.", "sáb. e dom.").
_WEEKDAY_LINKS = frozenset("e a ou às as até ao aos de dia - – — / &".split())
_FEMININE_LIST = frozenset("às nas toda todas cada".split())
_MASCULINE_LIST = frozenset("aos nos todo todos cada".split())
# After a list word the abbreviation needs one of these, or a time, a day number or "de"
# and a part of the day: "seg." and "dom." are also "seguinte" and "dom" ("nos dom. espirituais").
_AFTER_LIST_WORD = frozenset("e ou a o as os à às ao até pela pelo".split())
_CLAUSE_WORDS = frozenset("na no nesta neste".split())
_PLURAL_BEFORE_WEEKDAY = frozenset("aos às nos nas todos todas".split())
_WEEKDAY_PLURALS = {
    "segunda-feira": "segundas-feiras", "terça-feira": "terças-feiras",
    "quarta-feira": "quartas-feiras", "quinta-feira": "quintas-feiras",
    "sexta-feira": "sextas-feiras", "sábado": "sábados", "domingo": "domingos",
}
_FEMININE_BEFORE = frozenset("na nesta esta próxima última".split())
_MASCULINE_BEFORE = frozenset("no neste este próximo último".split())
_STRONG_BEFORE = frozenset("próxima próximo última último nesta neste".split())
_FEMININE_AFTER = frozenset("passada retrasada próxima".split())
_MASCULINE_AFTER = frozenset("passado retrasado próximo".split())
_MONTH_NAMES = ("janeiro fevereiro março abril maio junho julho agosto setembro "
                "outubro novembro dezembro").split()
_DAY_NUMBER = re.compile(r"\(\d{1,2}\)|\d{1,2}/\d{1,2}(?:/\d{2,4})?|\d{1,2}(?:h\d{0,2}|:\d\d)")
_TIME = re.compile(r"\d{1,2}(?:h\d{0,2}|:\d\d)")
_SENTENCE_END = (".", "!", "?", "…")

_LEAD_PUNCT = "(“\"'¿¡«"


def _is_capitalised(word: str) -> bool:
    core = word.lstrip(_LEAD_PUNCT)
    return bool(core) and core[0].isupper()


def _abbreviation_edges(word: str) -> tuple[str, str, str]:
    """(leading punctuation, abbreviation with its own period, trailing
    punctuation) of a token: "(Cap." -> ("(", "Cap.", "")."""
    body = word.lstrip(_LEAD_PUNCT)
    core = body.rstrip(_ABBREVIATION_TRAIL)
    return word[:len(word) - len(body)], core, body[len(core):]


def _ends_sentence(word: str) -> bool:
    return word.rstrip(")\"”»'").endswith(_SENTENCE_END)


def _near_holiday(words: list[str], i: int) -> bool:
    """"dom. e feriados" and "feriados e dom.": a holiday beside the abbreviation."""
    following = [_split_edges(w)[1] for w in words[i + 1:i + 3]]
    if following[:1] and following[0].startswith("feriado"):
        return True
    if len(following) > 1 and following[0] in ("e", "ou") and following[1].startswith("feriado"):
        return True
    previous = [_split_edges(w)[1].lower() for w in words[max(i - 2, 0):i]]
    return len(previous) > 1 and previous[0].startswith("feriado") and previous[1] in ("e", "ou")


def _relative_day(words: list[str], i: int, before: list[str]) -> bool:
    """"na sex. passada", "na qui. que vem", "na próxima ter.": a determiner of
    the gender of the weekday, with a word after it that names a past or next
    day, or a determiner that needs none."""
    if not before:
        return False
    masculine = _abbreviation_edges(words[i])[1].lower() in ("sáb.", "dom.")
    determiners = _MASCULINE_BEFORE if masculine else _FEMININE_BEFORE
    if before[-1] not in determiners:
        return False
    after = [_split_edges(w)[1].lower() for w in words[i + 1:i + 3]]
    names_day = after[:1] and after[0] in (_MASCULINE_AFTER if masculine else _FEMININE_AFTER)
    return bool(before[-1] in _STRONG_BEFORE or names_day or after[:2] == ["que", "vem"])


def _is_weekday_plural(words: list[str], i: int) -> bool:
    """Whether the weekday abbreviation ``words[i]`` is plural: a plural determiner
    stands before the first abbreviation of its chain ("aos sáb. e dom.")."""
    start = i
    while start >= 2 and _split_edges(words[start - 1])[1].lower() in ("e", "ou") and \
            _abbreviation_edges(words[start - 2])[1].lower() in _WEEKDAYS:
        start -= 2
    while start >= 1 and words[start - 1].endswith((".,", ".;")) and \
            _abbreviation_edges(words[start - 1])[1].lower() in _WEEKDAYS:
        start -= 1
    determiner = _split_edges(words[start - 1])[1].lower() if start else ""
    return determiner in _PLURAL_BEFORE_WEEKDAY or determiner in ("os", "as")


def _is_weekday(words: list[str], i: int, line_starts: frozenset[int] = frozenset()) -> bool:
    """Whether the weekday abbreviation ``words[i]`` stands for a weekday here:
    "sáb." always; any other when another weekday abbreviation is in the same
    sentence, joined by a word or a comma ("seg. a sex."); in a frame of a holiday
    ("dom. e feriados") or of a relative day ("na sex. passada"); when a list
    word of its gender comes before it and a mark, a link word or a time follows
    ("aos dom.", "toda sex."); or when it opens a clause and a day number or a
    time follows ("Qui. 12/12", "Horário: sex. às 11h"). After a number "seg."
    is seconds ("30 seg.")."""
    core = _abbreviation_edges(words[i])[1].lower()
    if core == "sáb.":
        return True
    if i and re.fullmatch(r"[\d.,]+", _split_edges(words[i - 1])[1]):
        return False
    before = [_split_edges(w)[1].lower() for w in words[max(i - 2, 0):i]]
    if _near_holiday(words, i) or _relative_day(words, i, before):
        return True
    for step in (1, -1):
        j = i + step
        while 0 <= j < len(words) and abs(j - i) <= 4:
            token = _abbreviation_edges(words[j])[1].lower()
            if token in _WEEKDAYS and (abs(j - i) > 1 or words[min(i, j)].endswith((".,", ".;"))):
                seconds = token == "seg." and re.fullmatch(r"[\d.,]+", _split_edges(words[j - 1])[1])
                if not seconds:
                    return True
            if token in _WEEKDAYS or not (_DAY_NUMBER.fullmatch(words[j].rstrip(",;:."))
                                          or _split_edges(words[j])[1].lower() in _WEEKDAY_LINKS):
                break
            j += step
    return (_after_list_word(words, i, before, core)
            or (_opens_clause(words, i, line_starts) and _day_or_time_follows(words, i)))


def _opens_clause(words: list[str], i: int, line_starts: frozenset[int]) -> bool:
    """Whether ``words[i]`` opens a clause that a day number or a time may follow: it is
    the first token of the text or of a line, follows "(", "[", ".", "!", "?", "…", "na",
    "no", "nesta" or "neste"; or it follows a comma, a semicolon, a colon, a dash, "e" or
    "ou" and another weekday abbreviation stands in the same sentence."""
    if i == 0 or i in line_starts or words[i][:1] in "([":
        return True
    previous = words[i - 1]
    if previous[-1] in ".!?…" or previous.lower() in _CLAUSE_WORDS:
        return True
    if previous[-1] in ",;:—–-" or previous.lower() in ("e", "ou"):
        return _weekday_in_sentence(words, i, line_starts)
    return False


def _weekday_in_sentence(words: list[str], i: int, line_starts: frozenset[int]) -> bool:
    """Whether another weekday abbreviation in the sentence of ``words[i]`` is "sáb." or
    opens its own clause before a day number or a time."""
    for step in (-1, 1):
        j = i + step
        while 0 <= j < len(words):
            if _abbreviation_edges(words[j])[1].lower() in _WEEKDAYS:
                if (_abbreviation_edges(words[j])[1].lower() == "sáb."
                        or (_opens_strongly(words, j, line_starts) and _day_or_time_follows(words, j))):
                    return True
            elif _ends_sentence(words[j]):
                break
            j += step
    return False


def _opens_strongly(words: list[str], j: int, line_starts: frozenset[int]) -> bool:
    return (j == 0 or j in line_starts or words[j][:1] in "([" or words[j - 1][-1] in ".!?…"
            or words[j - 1].lower() in _CLAUSE_WORDS)


def _day_or_time_follows(words: list[str], i: int) -> bool:
    after = [_split_edges(w)[1] for w in words[i + 1:i + 4]]
    if not after:
        return False
    if _DAY_NUMBER.fullmatch(words[i + 1].rstrip(",;:.")):
        return True
    if after[0] == "dia" and len(after) > 1 and after[1].isdigit():
        return True
    if len(after) > 2 and after[0].isdigit() and after[1] == "de" and after[2].lower() in _MONTH_NAMES:
        return True
    return len(after) > 1 and after[0] in ("às", "as") and _TIME.fullmatch(after[1]) is not None


def _after_list_word(words: list[str], i: int, before: list[str], core: str) -> bool:
    """A list word of the gender of the day stands before the abbreviation, and the
    end of the text, a mark, a link word or a time follows it."""
    if not before:
        return False
    list_words = _MASCULINE_LIST if core in ("sáb.", "dom.") else _FEMININE_LIST
    determiner = before[-1]
    if core == "seg." and determiner == "cada":
        return False  # "cada seg." is "each second"; "cada seg. e qua." has a partner
    if determiner in ("os", "as") and len(before) > 1:
        determiner = {"todos": "todos", "todas": "todas"}.get(before[0], "")
    if determiner not in list_words:
        return False
    if i + 1 == len(words) or _abbreviation_edges(words[i])[2] != "":
        return True
    following = [_split_edges(w)[1] for w in words[i + 1:i + 3]]
    if following[0] in _AFTER_LIST_WORD:
        return True
    if following[0] == "das":
        return len(following) > 1 and _TIME.fullmatch(following[1]) is not None
    if following[0] == "de":
        return len(following) > 1 and following[1] in ("manhã", "tarde", "noite")
    return _day_or_time_follows(words, i)


def _is_number(word: str) -> bool:
    """Whether *word* is a number in digits ("5", "5.º") or Roman numerals."""
    core = _split_edges(word)[1]
    return core[:1].isdigit() or _roman_value(core) is not None


_LABEL_BEFORE = frozenset("""no do ao pelo num um o meu seu nosso neste nesse deste desse
    e ou para em de""".split())
_DASHES = frozenset({"-", "–", "—"})


_CONJUNCTION_BEFORE = frozenset("e ou para em de o um".split())
_OWNED_BEFORE = frozenset("no do ao pelo num neste nesse deste desse meu seu nosso".split())


def _is_lowercase_word(token: str) -> bool:
    return _split_edges(token)[1][:1].islower()


def _labels_unit(words: list[str], i: int, line_starts: frozenset[int] = frozenset()) -> bool:
    """Whether ``words[i]`` ("apto.", "bl.") stands before a label of a flat or
    a block, as in "no apto. 302" or "Rua A, 10, bl. B". Both sides must
    agree. After: a number ("302", "12B", "nº 12", "(302)") or a capital
    letter, and no lowercase word follows the label ("bl. A casa" and "apto. 3
    dias depois" are sentences). Only after "no", "do", "ao" and the like may a
    lowercase word follow a number ("no apto. 45 do bloco 2"), and not for
    "bl.". Before: the start of the text or of a line, a comma, colon,
    semicolon, bracket or dash, or an article or preposition. Otherwise "apto."
    is the adjective at the end of a sentence ("Ele está apto. 2024 será
    melhor.")."""
    if i + 1 >= len(words):
        return False
    previous = words[i - 1] if i else ""
    lead = _abbreviation_edges(words[i])[0]
    if (i and i not in line_starts and not lead and not previous.endswith((",", ":", ";", "("))
            and previous not in _DASHES and previous.lower() not in _LABEL_BEFORE):
        return False
    last = i + 1
    _, label, trail = _split_edges(words[last])
    if label.lower() in ("nº", "n.º") and i + 2 < len(words):
        last = i + 2
        _, label, trail = _split_edges(words[last])
    if _BLOCK_LABEL.fullmatch(label) is None:
        return False
    if label.isalpha() and previous.lower() in _CONJUNCTION_BEFORE and not lead:
        return False  # "e apto. A, B e C" lists adjectives
    owned = (_abbreviation_edges(words[i])[1].lower() == "apto." and i > 0
             and previous.lower() in _OWNED_BEFORE and label[0].isdigit())
    return trail != "" or owned or last + 1 >= len(words) or not _is_lowercase_word(words[last + 1])


def _expansion(words: list[str], i: int, lang: str = "pt-PT",
               line_starts: frozenset[int] = frozenset()) -> str | None:
    """The words that the abbreviation ``words[i]`` stands for in its
    context, or None when ``words[i]`` is not read as an abbreviation there."""
    _, core, trail = _abbreviation_edges(words[i])
    following = _abbreviation_edges(words[i + 1])[1] if i + 1 < len(words) else None
    if text2spoken_tag(lang) == "pt-BR":
        if core == _BR_LETTER_ABBREVIATION:
            return "ésse á"
        if core.lower() == "apto." and not _labels_unit(words, i, line_starts):
            return None
        if core.lower() in _BR_ABBREVIATIONS:
            expansion = _BR_ABBREVIATIONS[core.lower()]
            return expansion.capitalize() if core[0].isupper() and expansion in _BR_TITLES else expansion
        if core in _BR_LABELS and trail.startswith(":"):
            return _BR_LABELS[core]
        if core.lower() == "bl." and _labels_unit(words, i, line_starts):
            return "bloco"
    if core.lower() in _WEEKDAYS and _is_weekday(words, i, line_starts):
        weekday = _WEEKDAYS[core.lower()]
        if _is_weekday_plural(words, i):
            weekday = _WEEKDAY_PLURALS[weekday]
        if following is not None and following.lower().startswith(("feira", "-feira")):
            weekday = weekday.split("-")[0]  # "qua. feira" is "quarta feira"
        return weekday.capitalize() if core[0].isupper() else weekday
    possessive = _POSSESSIVES.get(core)
    if possessive is not None and following in _EXCELENCIA_PLURAL:
        return possessive[_EXCELENCIA_PLURAL[following]]
    if core in _UNCONDITIONAL_ABBREVIATIONS:
        return _UNCONDITIONAL_ABBREVIATIONS[core]
    if core in _CAPITALISED_MARKERS and following is not None and _is_number(following):
        return _CAPITALISED_MARKERS[core]
    after_label = i > 0 and _abbreviation_edges(words[i - 1])[1].lower() in _LETTER_LABEL_NOUNS
    if (core in _HONORIFIC_ABBREVIATIONS and following is not None
            and _is_capitalised(words[i + 1]) and not after_label
            and _split_edges(following)[1].title() not in _SENTENCE_ARTICLES):
        if _name_gender(_split_edges(following)[1]) == "feminine":
            return "Dona"
        return _HONORIFIC_ABBREVIATIONS[core]
    return None


def _is_marker_number(words: list[str], j: int, is_foreign: Callable[[str], bool]) -> bool:
    """Whether ``words[j]`` is the number of the reference marker before it.

    A single I, V or X is also the English pronoun or a letter ("I wore a
    cap. I liked it.", "street art. V for Vendetta"), so it counts only when
    neither the word before the marker nor the two words after the numeral
    are foreign. The English evidence is the clause that the pronoun starts.
    Before the marker there is often a citation's author or year ("Gibbon
    1985, cap. I, p. 36"), which the router reads as foreign. A word before
    the marker that ends a sentence is outside the window, and punctuation
    ends the window after the numeral ("li o cap. I.")."""
    if not _is_number(words[j]):
        return False
    _, core, trail = _split_edges(words[j])
    if core not in ("I", "V", "X"):
        return True
    neighbours = words[max(j - 2, 0):j - 1]
    if neighbours and neighbours[0].rstrip("»”’\"')]").endswith((".", "!", "?", "…")):
        neighbours = []
    if not trail:
        for word in words[j + 1:j + 3]:
            neighbours.append(word)
            if _split_edges(word)[2]:
                break
    return not any(is_foreign(w) for w in neighbours)


def _is_portuguese_abbreviation(words: list[str], i: int,
                                is_foreign: Callable[[str], bool], lang: str) -> bool:
    core = _abbreviation_edges(words[i])[1]
    if core == "R." or _expansion(words, i, lang) is None:
        return False
    if core.lower() in _REFERENCE_MARKERS:
        return i + 1 < len(words) and _is_marker_number(words, i + 1, is_foreign)
    return True


def stays_portuguese(words: list[str], i: int,
                     is_foreign: Callable[[str], bool] = lambda word: False,
                     lang: str = "pt-PT") -> bool:
    """Whether code-switch routing must keep ``words[i]`` Portuguese because
    only Portuguese reads it in its context.

    That is an abbreviation :func:`expand_abbreviations` expands there, with
    two limits. A reference marker counts only before its number, because
    "art." and "cap." are also English words at a sentence end ("street
    art."), and its number then stays with it ("Cap. X"). "R." never counts,
    because it is also an initial ("George R. R. Martin"). ``is_foreign``
    is the router's decision for a single word; it decides whether a single
    I, V or X after a marker is its number."""
    if _is_portuguese_abbreviation(words, i, is_foreign, lang):
        return True
    previous = _abbreviation_edges(words[i - 1])[1].lower() if i > 0 else None
    return (previous in _REFERENCE_MARKERS
            and _is_portuguese_abbreviation(words, i - 1, is_foreign, lang))


def expand_abbreviations(text: str, lang: str = "pt-PT") -> str:
    """"Sr. Silva" -> "Senhor Silva"; "D. Maria" -> "Dona Maria"; "n.º 4" ->
    "número 4"; "Av." and "R." -> "Avenida" and "Rua" before any word or at a
    sentence end; "Cap. 3" -> "Capítulo 3"; "(art. 5.º)" -> "(artigo 5.º)".
    pt-BR also expands the forms of ``_BR_ABBREVIATIONS``: "Ltda." -> "limitada"."""
    words = _GLUED_POSSESSIVE.sub(r"\1. ", text).split()
    # The first word after a line break starts a line, as the text start does.
    line_starts = frozenset(i for i, m in enumerate(re.finditer(r"\s*\S+", text)) if "\n" in m.group()[:len(m.group()) - len(m.group().lstrip())])
    brazilian = text2spoken_tag(lang) == "pt-BR"
    edges = [_split_edges(w) for w in words]
    spelled = _spelled_letter_indices([e[1] for e in edges], [e[2] for e in edges])
    # "Bloco A R. das Flores": the period before a lower-case word or a digit ends a street name.
    spelled = {j for j in spelled if not ("." in edges[j][2] and j + 1 < len(words)
                                          and (words[j + 1][0].islower() or words[j + 1][0].isdigit()))}
    out = []
    for i, w in enumerate(words):
        expansion = None if i in spelled else _expansion(words, i, lang, line_starts)
        if expansion is None:
            out.append(w)
            continue
        lead, core, trail = _abbreviation_edges(w)
        if (i == len(words) - 1 and not trail and brazilian
                and (core == _BR_LETTER_ABBREVIATION or core.lower() in _BR_ABBREVIATIONS)):
            trail = "."  # the abbreviation's period also ends the sentence
        if core.lower() in _WEEKDAYS and not trail and i == len(words) - 1:
            trail = "."  # the abbreviation's period also ends the sentence
        out.append(lead + expansion + trail)
    return " ".join(out)


# ---------------------------------------------------------------------------
# Roman numerals after centuries, rulers, popes and parts of a work. After
# its noun, a numeral up to ten reads as an ordinal and above ten as a
# cardinal: "até 10 (Celso Cunha e Lindley Cintra) inclusive, usam-se os
# ordinais e depois os cardinais, sempre que o numeral vier depois do
# substantivo" (Ciberdúvidas 14284) -- "D. João V (quinto)", "Luís XIV é
# «catorze»", "o século XV é o século «quinze»" (Ciberdúvidas 14167). The
# Nova Gramática applies the rule to every part of a work, and a numeral
# before its noun keeps the ordinal above ten (Ciberdúvidas 11716).
#
# An ordinal agrees with its noun or name: "D. Maria II" is "Dona Maria
# Segunda", "a parte V" is "a parte quinta". A cardinal above ten is a label
# and stays masculine, "sente-se a omissão da palavra número" (Cunha &
# Cintra, quoted by Ciberdúvidas 33468).
#
# When a numeral converts:
# * after a part-of-work noun, matched case-insensitively ("O SÉCULO XIX");
# * never inside a run of all-caps words ("EU VI O FILME"), or after the
#   word of a fixed expression in data/letter_expressions.json ("raio X");
# * a multi-letter numeral of I, V and X converts anywhere else;
# * a single I, V or X converts only after a given name ("Isabel I"), so
#   "eu vi X" and "Raio X" stay untouched;
# * a numeral with L, C, D or M converts only after a part-of-work noun, so
#   "tamanho XL" and "o CD" stay untouched.
#
# text2spoken reads a numeral after a title ("D. João V"), a part of a
# work ("século XIX") or a pope's name ("Pio XII"). It leaves a numeral
# after a name with no title ("Afonso I") and one before its noun ("a II
# Guerra Mundial") as written: https://github.com/TigreGotico/text2spoken/issues/248
# ---------------------------------------------------------------------------
_ROMAN = re.compile(r"M{0,3}(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3})")
_ROMAN_VALUES = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
_WORK_PARTS = {
    "século": "masculine", "capítulo": "masculine", "tomo": "masculine",
    "volume": "masculine", "livro": "masculine", "canto": "masculine",
    "ato": "masculine", "título": "masculine",
    "parte": "feminine", "secção": "feminine", "seção": "feminine",
}
# Articles and contractions before a numeral that precedes its noun, and the
# gender of the noun they announce.
_PRENOMINAL = {
    "o": "masculine", "os": "masculine", "do": "masculine", "dos": "masculine",
    "no": "masculine", "nos": "masculine", "ao": "masculine", "aos": "masculine",
    "pelo": "masculine", "pelos": "masculine",
    "a": "feminine", "as": "feminine", "da": "feminine", "das": "feminine",
    "na": "feminine", "nas": "feminine", "à": "feminine", "às": "feminine",
    "pela": "feminine", "pelas": "feminine",
}
_TRAIL_PUNCT = ".,;:!?)\"”»"


@functools.lru_cache(maxsize=1)
def _letter_expressions() -> frozenset[tuple[str, str]]:
    """(lowercase word, letter) pairs of data/letter_expressions.json."""
    data = json.loads((_DATA / "letter_expressions.json").read_text(encoding="utf-8"))
    pairs = (phrase.rsplit(" ", 1) for phrase in data["expressions"])
    return frozenset((word.lower(), letter) for word, letter in pairs)


def _split_trailing_punct(w: str) -> tuple[str, str]:
    i = len(w)
    while i > 0 and w[i - 1] in _TRAIL_PUNCT:
        i -= 1
    return w[:i], w[i:]


def _roman_value(numeral: str) -> int | None:
    if not numeral or not _ROMAN.fullmatch(numeral):
        return None
    values = [_ROMAN_VALUES[c] for c in numeral]
    return sum(-v if v < nxt else v for v, nxt in zip(values, values[1:] + [0]))


def _is_caps_word(core: str) -> bool:
    return any(c.isalpha() for c in core) and core == core.upper()


def _caps_run(cores: list[str], i: int, trails: list[str] | None = None) -> range:
    """The indices of the run of all-caps words around cores[i]. With
    ``trails``, a comma, semicolon or colon after a word ends the run."""
    def joined(j: int) -> bool:
        return trails is None or not trails[j].startswith((",", ";", ":"))
    start, end = i, i
    while start > 0 and _is_caps_word(cores[start - 1]) and joined(start - 1):
        start -= 1
    while end + 1 < len(cores) and _is_caps_word(cores[end + 1]) and joined(end):
        end += 1
    return range(start, end + 1)


def _in_caps_run(cores: list[str], i: int) -> bool:
    """Whether cores[i] stands in a run of all-caps words that holds a word
    of two or more letters other than a Roman numeral ("EU VI O FILME").
    "O XIX Congresso" is not such a run."""
    return any(sum(c.isalpha() for c in cores[j]) >= 2 and _roman_value(cores[j]) is None
               for j in _caps_run(cores, i))


def _converts(numeral: str, prev_word: str | None, cores: list[str], i: int) -> bool:
    if prev_word is not None and (prev_word.lower(), numeral) in _letter_expressions():
        return False
    if prev_word is not None and prev_word.lower() in _WORK_PARTS:
        return True
    if _in_caps_run(cores, i) or not set(numeral) <= set("IVX"):
        return False
    return len(numeral) >= 2 or (prev_word is not None and TugaLexicon.get_given_name_gender(prev_word) is not None)


def _head_gender(word: str) -> str:
    """The gender of the name or noun a numeral follows: "Isabel II" and
    "a figura II" take the feminine ordinal. A word of both genders, or one
    tugalex does not know, gives masculine."""
    if TugaLexicon.get_given_name_gender(word) is not None:
        return _name_gender(word)
    return "feminine" if TugaLexicon.get_noun_gender(word.lower()) == "f" else "masculine"


def _read_roman(value: int, prev_word: str | None, lang: str) -> str:
    article = _PRENOMINAL.get(prev_word.lower()) if prev_word else "masculine"
    if article is not None:
        gender, as_ordinal = article, True
    elif value <= 10:
        gender = _WORK_PARTS.get(prev_word.lower()) or _head_gender(prev_word)
        as_ordinal = True
    else:
        gender, as_ordinal = "masculine", False
    if as_ordinal:
        return text2spoken_reading(f"{value}{'ª' if gender == 'feminine' else 'º'}", lang)
    return text2spoken_reading(str(value), lang, gender=gender)


def expand_regnal_numerals(text: str, lang: str = "pt-PT") -> str:
    """"Afonso I" -> "Afonso Primeiro"; "Isabel II" -> "Isabel Segunda";
    "o século XIX" -> "o século dezanove"; "a II Guerra Mundial" -> "a
    Segunda Guerra Mundial"; "eu vi X", "Raio X" and "EU VI O FILME" are
    untouched."""
    words = text.split()
    cores = [_split_edges(w)[1] for w in words]
    out = []
    for i, w in enumerate(words):
        core, trail = _split_trailing_punct(w)
        value = _roman_value(core)
        prev_core = _split_edges(words[i - 1])[1] if i > 0 else None
        if value is None or not _converts(core, prev_core, cores, i):
            out.append(w)
            continue
        reading = _read_roman(value, prev_core, lang)
        # The numeral takes the case of the name it belongs to: the name
        # before it ("Pio Doze") or, before its noun, the name after it ("a
        # Segunda Guerra Mundial"). After a common noun it is lowercase ("o
        # século dezanove").
        if prev_core is None or prev_core.lower() in _PRENOMINAL:
            name = words[i + 1] if i + 1 < len(words) else None
            capitalised = name is None or _is_capitalised(name)
        else:
            capitalised = prev_core[:1].isupper()
        if capitalised:
            reading = " ".join(w if w == "e" else w.capitalize() for w in reading.split())
        out.append(reading + trail)
    return " ".join(out)


# ---------------------------------------------------------------------------
# Acronyms spoken as Portuguese letter names, matched case-SENSITIVELY so
# ordinary lowercase words ("ia", "eu") are never touched.
#
# A table holds the acronyms that spell a Portuguese word or need a fixed
# reading. Any other capitalised token with no vowel letter is spelled by its
# letters ("CTT", "BMW"). An acronym read as a word (NASA, UNESCO, FIFA, NATO,
# OTAN, SIDA, OVNI) has a vowel, so it passes through unspelled.
# ---------------------------------------------------------------------------
# pt-BR names that differ from pt-PT: Michaelis (michaelis.uol.com.br) lists
# "cá" (K), "dáblio" (W), "eme" (M) and "ene" (N). Its "éle", "efe", "erre"
# and "esse" (S) entries give the pt-PT names, so F, L, R and S stay.
_LETTER_NAMES = {
    "A": "á", "B": "bê", "C": "cê", "D": "dê", "E": "é", "F": "éfe", "G": "gê",
    "H": "agá", "I": "i", "J": "jota", "K": "capa", "L": "éle", "M": "éme",
    "N": "éne", "O": "ó", "P": "pê", "Q": "quê", "R": "érre", "S": "ésse",
    "T": "tê", "U": "u", "V": "vê", "W": "dâblio", "X": "xis", "Y": "ípsilon",
    "Z": "zê",
}


_BR_LETTER_NAMES = {**_LETTER_NAMES, "K": "cá", "M": "eme", "N": "ene", "W": "dáblio"}


def _spell_letters(acronym: str, lang: str = "pt-PT") -> str:
    names = _BR_LETTER_NAMES if text2spoken_tag(lang) == "pt-BR" else _LETTER_NAMES
    return " ".join(names[c] for c in acronym)


_FIXED_ACRONYMS = {"IA": "i á", "EU": "e u"}
_SPELLED_ACRONYMS = frozenset((
    "LLM UTC TTS PT GPS USB PDF SMS CPU URL API IRS NIF SNS PS PSD UE EUA IUC "
    "TSE URSS IPMF INSS ICMS MNE PSA ICNF").split())
# Brazilians spell these, and each has a vowel letter. No source lists them;
# they are the common ones in Brazilian text. Acronyms that Brazilians read as
# words (CEP, ONU, SUS, RAM, LED, NASA) stay out.
_BR_SPELLED_ACRONYMS = frozenset("TI HDMI IPVA IP INSS IPTU IBGE OAB".split())
# Acronyms whose letters also spell a Portuguese word ("IA" and the verb
# form "ia", "EU" and the pronoun "eu", "TI" and "ti"): inside all-caps text
# ("ELE IA SAIR", "EU VI O FILME") they are the word.
_WORD_ACRONYMS = frozenset({"IA", "EU", "TI"})

_TRAIL_PUNCT_WIDE = ".,;:!?)\"”»…"


def _split_edges(w: str) -> tuple[str, str, str]:
    """(leading punctuation, core, trailing punctuation) of a token."""
    i, j = 0, len(w)
    while i < j and w[i] in _LEAD_PUNCT:
        i += 1
    while j > i and w[j - 1] in _TRAIL_PUNCT_WIDE:
        j -= 1
    return w[:i], w[i:j], w[j:]


def _in_caps_text(cores: list[str], i: int, trails: list[str] | None = None) -> bool:
    """Whether cores[i] stands in a run of all-caps words that holds another
    word of two or more letters ("ELA E EU"), so the run is all-caps text and
    not one acronym in mixed-case text ("A IA aprende")."""
    return any(j != i and sum(c.isalpha() for c in cores[j]) >= 2
               for j in _caps_run(cores, i, trails))


_CONSONANT_ONLY = re.compile(r"[BCDFGHJKLMNPQRSTVWXZ]{2,}")
# A token of 2 to 5 capitals with a vowel letter is spelled when no Portuguese
# word or common loan word has its shape. A token of 3 letters that ends in two
# consonants is spelled ("EDP", "OMS"), except English words ("ART"). A longer
# token is spelled when its last two consonants end no word ("ISBN"), or when it
# starts with two consonants that start no word ("BPI", "TVI"). An initial S is
# never counted, and Y counts as a vowel.
_CONSONANTS = frozenset("BCDFGHJKLMNPQRSTVWXZ")
_ONSETS = frozenset(
    "BR BL CR CL DR FR FL GR GL PR PL TR VR CH LH NH PN PS GN PT MN CZ TS KN PH TH WH RH".split())
_WORD_ENDINGS = frozenset("CK NG TH SH CH GH CT PT FT XT".split())
_ENGLISH_WORDS = frozenset("ALL ADD AND ANT ARC ARK ARM ART ASH ASK ACT EGG ELF ELM END "
                           "ILL INK INN ODD OFF OLD".split())
# Words and names that the shape test would spell. They are read as words.
_WORD_SHAPES = frozenset("JOHN ONG FNAC LIDL XBOX".split())


def _ends_like_a_word(core: str) -> bool:
    first, last = core[-2:]
    return (last == "S" or first == last and first in "LSFZT" or core[-2:] in _WORD_ENDINGS
            or first in "LMNR" or first == "S" and last in "TKP")


def _has_unreadable_shape(core: str) -> bool:
    if (not (2 <= len(core) <= 5 and core.isascii() and core.isalpha() and core.isupper())
            or core in _WORD_SHAPES):
        return False
    if core[-1] in _CONSONANTS and core[-2] in _CONSONANTS:
        if len(core) == 3:
            return core not in _ENGLISH_WORDS and core[-2:] != "NS"
        if not _ends_like_a_word(core):
            return True
    return (core[0] in _CONSONANTS and core[0] != "S" and core[1] in _CONSONANTS
            and core[:2] not in _ONSETS)


def _is_consonant_acronym(core: str, prev_core: str, cores: list[str], i: int) -> bool:
    """Whether an all-caps token is spelled although it is no table entry: it
    has no vowel letter, or it has the shape of no Portuguese word. A Roman
    numeral ("CD", "MM") keeps its reading, and so does a unit symbol after a
    number ("100 KM"). Headline text in capitals is not spelled."""
    return (_roman_value(core) is None
            and (_CONSONANT_ONLY.fullmatch(core) is not None or _has_unreadable_shape(core))
            and _SIGNED_NUMBER.fullmatch(prev_core) is None
            and not _in_caps_text(cores, i))


_ACCENTED_CAPITALS = frozenset("ÁÉÍÓÚÂÊÔÃÕÀÇ")


def _is_run_letter(core: str) -> bool:
    return len(core) == 1 and ((core.isascii() and core.isupper()) or core in _ACCENTED_CAPITALS)


def _letter_run(cores: list[str], trails: list[str], start: int) -> range:
    """The run of single capital letters that starts at ``start``. Only the
    last letter of a run has trailing punctuation ("P H D."). A leading A, E
    or O may be the article or the conjunction: at a sentence start one of
    them is, and in all-caps text all of them are. Elsewhere they are letters.
    A run needs two letters with a name, and an accented capital belongs to
    the run without one."""
    end = start
    while end < len(cores) and _is_run_letter(cores[end]):
        end += 1
        if trails[end - 1]:
            break
    if (end - start >= 2 and cores[end - 1] == "R" and "." in trails[end - 1]
            and end < len(cores) and cores[end][:1].isupper()):
        end -= 1  # "Quadra B R. Sete": "R." before a name is "Rua"
    before = start - 1
    while before >= 0 and (not any(c.isalpha() for c in cores[before]) or cores[before] == "R$"):
        before -= 1  # numbers, "10%", "R$" and dashes do not end an all-caps text
    previous = cores[before] if before >= 0 else None
    if start == 0 or any(c in trails[start - 1] for c in ".!?…"):
        if start < end and cores[start] in "AEO":
            start += 1
    elif previous is not None and sum(c.isalpha() for c in previous) >= 2 and previous.isupper():
        while start < end and cores[start] in "AEO":
            start += 1
    named = [c for c in cores[start:end] if c.isascii()]
    if len(named) < 2 or all(c in "AEO" for c in named):
        return range(end, end)
    return range(start, end)


def _spelled_letter_indices(cores: list[str], trails: list[str]) -> set[int]:
    """Indices of the single letters that a run spells by name."""
    spelled = set()
    i = 0
    while i < len(cores):
        run = _letter_run(cores, trails, i)
        spelled.update(j for j in run if cores[j].isascii())
        i = max(run.stop, i + 1)
    return spelled


def expand_acronyms(text: str, lang: str = "pt-PT") -> str:
    """"IA" -> "i á"; lowercase "ia"/"eu" (ordinary words) are untouched;
    "CTT" -> "cê tê tê"; a run of two or more single capital letters is
    spelled ("H Q" -> "agá quê"). pt-BR also spells "TI" and the acronyms of
    ``_BR_SPELLED_ACRONYMS``."""
    brazilian = text2spoken_tag(lang) == "pt-BR"
    words = text.split()
    edges = [_split_edges(w) for w in words]
    cores = [e[1] for e in edges]
    trails = [e[2] for e in edges]
    spelled_letters = _spelled_letter_indices(cores, trails)
    out = []
    for i, w in enumerate(words):
        lead, core, trail = edges[i]
        repl = _FIXED_ACRONYMS.get(core)
        if core in _SPELLED_ACRONYMS or (brazilian and core in _BR_SPELLED_ACRONYMS):
            repl = _spell_letters(core, lang)
        if core in _WORD_ACRONYMS and _in_caps_text(cores, i, trails if core == "TI" else None):
            repl = None
        if repl is None and (i in spelled_letters
                             or _is_consonant_acronym(core, cores[i - 1] if i > 0 else "", cores, i)):
            repl = _spell_letters(core, lang)
        out.append(lead + (repl if repl is not None else core) + trail)
    return " ".join(out)


# ---------------------------------------------------------------------------
# Letter-digit codes ("T2" housing typology, "A3" motorway, "RTP2", "mp3"):
# the letters by their names, then the number as a cardinal. A number that
# labels something is invariable, "sente-se a omissão da palavra número"
# (Cunha & Cintra, quoted by Ciberdúvidas 33468), so it is masculine even
# before a feminine word ("o T2 na cidade" -> "tê dois"). The reading is the
# same whatever the code stands for, so no context is needed. Codes take
# one to three capitals or one or two lowercase letters, so longer
# capitalised words ("COVID19") and ordinary lowercase words are left alone.
# A known unit symbol that contains a digit ("m2", "km2", "cm3") right after a
# number in digits is left for the unit reader ("10 m2"). Anywhere else it is
# spelled, because the unit reader reads a symbol only after digits.
# ---------------------------------------------------------------------------
_LETTER_DIGIT_CODE = re.compile(r"([A-Z]{1,3}|[a-z]{1,2})(\d+)")
# pt-BR labels of a digit and a capital letter ("4K" -> "quatro cá"). A
# general digit-capital rule would catch the units "220V" and "65W". No
# dictionary lists these labels.
_BR_DIGIT_LABELS = frozenset("2D 3D 4D 3G 4G 5G 4K 8K".split())


def expand_letter_digit_codes(text: str, lang: str = "pt-PT") -> str:
    """"T2" -> "tê dois"; "RTP2" -> "érre tê pê dois"; "10 m2" is untouched.
    pt-BR also reads the labels of ``_BR_DIGIT_LABELS``: "4K" -> "quatro cá"."""
    brazilian = text2spoken_tag(lang) == "pt-BR"
    words = text.split()
    out = []
    for i, w in enumerate(words):
        lead, core, trail = _split_edges(w)
        if brazilian and core in _BR_DIGIT_LABELS:
            number = text2spoken_reading(core[0], lang, gender="masculine")
            out.append(f"{lead}{number} {_spell_letters(core[1], lang)}{trail}")
            continue
        match = _LETTER_DIGIT_CODE.fullmatch(core)
        previous = _split_edges(words[i - 1])[1] if i > 0 else ""
        after_number = _SIGNED_NUMBER.fullmatch(previous) is not None
        if match is None or (after_number and core in UNIT_NAMES):
            out.append(w)
            continue
        letters, digits = match.groups()
        number = text2spoken_reading(digits, lang, gender="masculine")
        out.append(f"{lead}{_spell_letters(letters.upper(), lang)} {number}{trail}")
    return " ".join(out)


# ---------------------------------------------------------------------------
# Last-resort readings. They run after every other step, so a form that an
# earlier step reads keeps its reading. A digit that no reader owns, and a
# token with no vowel letter, would otherwise vanish or come out as a bare
# consonant cluster in the IPA.
# ---------------------------------------------------------------------------
_JUNIOR = re.compile(r"[Jj]r\.")
_AMPERSAND_PAIR = re.compile(r"([A-Z]+)&([A-Z]+)")
_ENGLISH_ORDINALS = frozenset({"st", "nd", "rd", "th"})
_VOWELS = frozenset("aeiouyáàâãäéèêëíìîïóòôõöúùûüÿ")
# Interjections written with no vowel: the lexicon and the lattice read them.
_NO_VOWEL_INTERJECTIONS = frozenset("hm hmm shh psst pff tsc brr zzz".split())
# "bl." reads "bloco" only before a label: elsewhere it stays as written.
_KEPT_WITHOUT_VOWEL = _NO_VOWEL_INTERJECTIONS | {"bl"}
_DIGIT_PIECES = re.compile(r"\d+(?:[.,]\d+)*|[^\W\d_]+|[^\w\s]")
_PLAIN_CAPITALS = re.compile(r"[A-Z]{2,}")
_INITIALS = re.compile(r"(?:[A-Za-z]\.)+[A-Za-z]")
_LETTER_RUN = re.compile(r"[^\W\d_]+")
_SLASH_NUMBER = re.compile(r"(\d+)/(\d+k?[VA])")
_DIGIT_LETTER = re.compile(r"\d[^\W\d_]|[^\W\d_]\d")
_CLOCK_LIKE = re.compile(r"\d+:\d+")
_FRACTION_UNIT = re.compile(r"\d+/\d+(?!k?[VA]$)\D")


def expand_short_abbreviations(text: str, lang: str = "pt-PT") -> str:
    """"Silva Jr. chegou" -> "Silva Júnior chegou"; "n. 5" -> "número 5";
    "AT&T" -> "A T e T" by letters; "p. ex." -> "por exemplo"; "São Paulo x Red
    Bull" -> "São Paulo versus Red Bull". "Jr." reads "Júnior" after a capitalised name, "n." only
    before a number, "&" between two groups of capitals, and a lowercase "x"
    only between two capitalised words."""
    words = text.split()
    for i, w in enumerate(words):
        lead, core, trail = _split_edges(w)
        previous = _split_edges(words[i - 1])[1] if i else ""
        following = _split_edges(words[i + 1])[1] if i + 1 < len(words) else ""
        if core in ("Jr", "jr") and trail.startswith(".") and previous[:1].isupper():
            words[i] = lead + "Júnior" + (trail if i == len(words) - 1 else trail[1:])
        elif core == "n" and trail == "." and following[:1].isdigit():
            words[i] = lead + "número"
        elif core == "p" and trail == "." and i + 1 < len(words) and words[i + 1].startswith("ex."):
            words[i] = lead + "por"
            words[i + 1] = words[i + 1].replace("ex.", "exemplo", 1)
        elif core == "x" and not trail and previous[:1].isupper() and following[:1].isupper():
            words[i] = lead + "versus"
        elif (pair := _AMPERSAND_PAIR.fullmatch(core)):
            left, right = pair.groups()
            words[i] = f"{lead}{_spell_letters(left, lang)} e {_spell_letters(right, lang)}{trail}"
    return " ".join(words)


def _read_digit_token(token: str, lang: str) -> str:
    """Read the digit runs of a token that no reader owns, and its letter
    runs by name or as words."""
    slash = _SLASH_NUMBER.fullmatch(token)
    if slash:
        tail = read_numbers(slash[2], lang)
        if re.search(r"\d", tail):
            tail = _read_digit_token(tail, lang)
        return f"{text2spoken_reading(slash[1], lang, gender='masculine')} {tail}"
    out = []
    after_digits = False
    for k, piece in enumerate(_DIGIT_PIECES.findall(token)):
        if piece[0].isdigit():
            number = text2spoken_reading(piece, lang, gender="masculine")
            negative = k == 1 and out == ["-"]
            out = [f"menos {number}"] if negative else out + [number]
            after_digits = True
            continue
        letters = piece.lower()
        if piece.isalpha():
            if not (after_digits and letters in _ENGLISH_ORDINALS):
                spelled = (piece.isupper() or not _VOWELS & set(letters) or len(piece) <= 3) \
                    and piece.isascii()
                out.append(_spell_letters(piece.upper(), lang) if spelled else piece)
        else:
            out.append(piece)
        after_digits = False
    return " ".join(out)


def read_unowned_digits(text: str, lang: str = "pt-PT") -> str:
    """Read each token that still holds a digit after every other step, so no
    digit is dropped: "12ha" -> "doze agá á"; "4000k" -> "quatro mil cá";
    "40th" -> "quarenta"; "-13dBm" -> "menos treze dê bê eme"; "3anos" ->
    "três anos"; "380/220V" -> "trezentos e oitenta" and the reading of
    "220V". A digit run is a masculine cardinal. After digits an English
    ordinal suffix is dropped. A run of letters is spelled when it is in
    capitals, has no vowel letter or has three letters or fewer, and is a
    word otherwise."""
    def read(match: re.Match) -> str:
        lead, core, trail = _split_edges(match.group())
        if not _DIGIT_LETTER.search(core) or _CLOCK_LIKE.fullmatch(core) or _FRACTION_UNIT.match(core):
            return match.group()
        return lead + _read_digit_token(core, lang) + trail
    if text2spoken_tag(lang) != "pt-BR":
        return text
    return re.sub(r"\S*\d\S*", read, text)


def _spell_no_vowel(part: str, lang: str) -> str | None:
    """The letter names of a word of one to five letters with no vowel letter,
    or None when the word is read as it stands."""
    if (not 1 <= len(part) <= 5 or not part.isascii() or not part.isalpha()
            or _VOWELS & set(part.lower()) or part.lower() in _KEPT_WITHOUT_VOWEL
            or part in UNIT_NAMES):
        return None
    return _spell_letters(part.upper(), lang)


def _is_initial(cores: list[str], trails: list[str], i: int) -> bool:
    """Whether the single letter cores[i] is spelled. A lowercase letter with a
    period ("n.", "j.") is. A capital is when it has a period and a capitalised
    word follows, when a dash follows ("R — Vá"), or when a given name comes
    before it ("Clara C"). A noun that a letter labels before it ("vitamina
    D. Depois") rules this out."""
    core, previous = cores[i], cores[i - 1] if i else ""
    if previous.lower() in _LETTER_LABEL_NOUNS:
        return False
    following = cores[i + 1] if i + 1 < len(cores) else ""
    if core.islower():
        return trails[i].startswith(".")
    return ((trails[i].startswith(".") and following[:1].isupper())
            or (following in _DASHES and not trails[i])
            or (previous[:1].isupper() and TugaLexicon.get_given_name_gender(previous) is not None))


def _is_kept_numeral(core: str, trail: str) -> bool:
    """A Roman numeral that the regnal step leaves ("XL", "CD", "eu vi X")
    keeps its form. A single V or X with a period is an initial."""
    if _roman_value(core) is None:
        return False
    return len(core) > 1 or core in ("V", "X") and not trail.startswith(".")


def spell_vowelless_words(text: str, lang: str = "pt-PT") -> str:
    """"V. N. Conceição" -> "vê. ene. Conceição"; "Mr" -> "eme érre";
    "Atlético-MG" -> "Atlético eme gê"; "RJ/SP" -> "érre jota/ésse pê";
    "S.B.C.R." -> "ésse bê cê érre". A single letter is spelled only as an
    initial: with its period, before a capitalised word. Each run of letters
    in a token is read alone. Text in capitals, a unit symbol, an
    interjection such as "hmm", a plain token of capitals (the acronym step
    decides it), a token with digits, an address and an e-mail
    stay as written."""
    if text2spoken_tag(lang) != "pt-BR":
        return text
    words = text.split()
    edges = [_split_edges(w) for w in words]
    cores = [e[1] for e in edges]
    trails = [e[2] for e in edges]
    out = []
    for i, (lead, core, trail) in enumerate(edges):
        if (any(m in core for m in ("@", "://", "www", "'", "’")) or any(c.isdigit() for c in core)
                or (_is_caps_word(core) and _in_caps_text(cores, i, trails))
                or _is_kept_numeral(core, trail) or _PLAIN_CAPITALS.fullmatch(core)
                or (len(core) == 1 and not _is_initial(cores, trails, i))):
            out.append(words[i])
            continue
        initials = _INITIALS.fullmatch(core) is not None
        if initials:
            out.append(lead + " ".join(_spell_letters(c.upper(), lang) for c in core if c != ".") + trail)
            continue
        parts = core.split("-")
        read = [_LETTER_RUN.sub(
            lambda m: m.group() if len(m.group()) == 1 and len(core) > 1
            else _spell_no_vowel(m.group(), lang) or m.group(), p) for p in parts]
        out.append(lead + (" ".join(read) if read != parts else core) + trail)
    return " ".join(out)


def normalize_text(text: str, lang: str = "pt-PT") -> str:
    """The words a speaker of ``lang`` says for ``text``.

    The rewrites before text2spoken run first, then text2spoken, then the
    fallback rewrites of the forms that it left as written.
    "Nasceu a 25/12/2023." reads "Nasceu a vinte e cinco de dezembro de dois
    mil e vinte e três.", "São 16:30." reads "São dezasseis e trinta.", and
    "falei com o Dr." reads "falei com o Doutor". Text that is already
    spelled out comes back unchanged. A form with digits that is still
    unread gives an :class:`tugaphone.number_utils.UnreadFormWarning`.
    """
    spoken = expand_short_abbreviations(expand_abbreviations(text, lang), lang)
    spoken = expand_acronyms(spoken, lang)
    spoken = expand_letter_digit_codes(spoken, lang)
    spoken = expand_regnal_numerals(read_numbers(spoken, lang), lang)
    spoken = spell_vowelless_words(read_unowned_digits(spoken, lang), lang)
    warn_unread_digits(spoken, text, lang)
    return spoken
