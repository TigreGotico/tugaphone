"""Numbers, dates, times, money and measures, read by text2spoken.

text2spoken reads first, so where it reads a form, its reading stands. The
lects that write the European AO1990 norm read ``pt-PT``, and the lects that
write the Brazilian norm read ``pt-BR``. For a form that text2spoken leaves as
written, a fallback rewrite below reads it, and text2spoken reads the digits
that the rewrite leaves. Each fallback names the text2spoken issue for its
form, and goes when text2spoken reads the form.
"""
import functools
import re
import unicodedata
import warnings
from typing import Optional

from text2spoken import FrozenMap, GrammaticalGender, NormalizationParams, normalize
from text2spoken.lang.pt import DATA as PT_DATA
from tugalex import TugaLexicon

from tugaphone.registry import resolve_lect, spelling_norm



class UnreadFormWarning(UserWarning):
    """A written form with digits that tugaphone has no reading for.

    The phoneme lattice has no reading for a digit and drops it, so the
    warning names the form and the text it came from.
    """


#: The text2spoken variety of each AO1990 norm (``registry.spelling_norm``).
TEXT2SPOKEN_TAGS = {"ao1990-pt": "pt-PT", "ao1990-br": "pt-BR"}


def text2spoken_tag(lang: str) -> str:
    """The text2spoken variety that ``lang`` reads: ``pt-PT`` or ``pt-BR``.

    "19" is "dezanove" in ``pt-PT`` and "dezenove" in ``pt-BR``. The European
    sub-lects and the African and Asian lects read ``pt-PT``. The Brazilian
    sub-lects and ``pt-UY`` read ``pt-BR``.
    """
    return TEXT2SPOKEN_TAGS[spelling_norm(resolve_lect(lang))]


def text2spoken_reading(text: str, lang: str, scale: Optional[str] = None,
                        gender: Optional[str] = None) -> str:
    """``text`` read by text2spoken in the variety of ``lang``. ``gender``
    ("masculine" or "feminine") is the gender of a number that no word in the
    text decides."""
    default_gender = FrozenMap({"pt": GrammaticalGender(gender)}) if gender else FrozenMap()
    return normalize(text, text2spoken_tag(lang),
                     NormalizationParams(scale=scale, default_gender=default_gender,
                                         noun_gender=noun_genders(text)))


_TOKEN = re.compile(r"\S*\d\S*|[^\W\d_]+")
_ROMAN = re.compile(r"[IVXLCDM]+\.?")
_NUMBER_LINKS = frozenset(PT_DATA["number_links"])
_NOUN_GENDERS = {"m": GrammaticalGender.MASCULINE, "f": GrammaticalGender.FEMININE}


def noun_genders(text: str) -> FrozenMap:
    """The tugalex gender of each word that text2spoken reads a gender from, as
    its ``noun_gender`` map: the word after a number ("2 casas", "2,5 horas",
    "2 mil pessoas"), and the word next to a Roman numeral ("Isabel II",
    "D. Maria"). In "N vezes M X", with a word of text2spoken's
    ``number_links`` between the numbers, text2spoken reads "vezes" as a counted
    noun when X has a gender, so X gets no gender when a number that counts
    no noun follows it ("2 vezes 2 são 4")."""
    tokens = _TOKEN.findall(text)
    words = [token.lower() for token in tokens]
    digits = [any(c.isdigit() for c in token) for token in tokens]
    roman = [bool(_ROMAN.fullmatch(token)) for token in tokens]

    def gender(i):
        return _NOUN_GENDERS.get(TugaLexicon.get_noun_gender(words[i])) if 0 <= i < len(words) else None

    genders = {}
    for i, word in enumerate(words):
        if digits[i]:
            continue
        after_number = i >= 1 and (digits[i - 1] or roman[i - 1]) \
            or i >= 2 and word != "mil" and words[i - 1] == "mil" and digits[i - 2]
        next_to_roman = i + 1 < len(words) and roman[i + 1]
        if not (after_number or next_to_roman):
            continue
        third_of_product = i >= 3 and digits[i - 1] and words[i - 2] in _NUMBER_LINKS and digits[i - 3]
        if third_of_product and i + 1 < len(words) and digits[i + 1] and (i + 2 >= len(words) or digits[i + 2] or not gender(i + 2)):
            continue
        if gender(i):
            genders[word] = gender(i)
    return FrozenMap({"pt": FrozenMap(genders)})


def warn_unread_digits(spoken: str, text: str, lang: str) -> None:
    """Give an :class:`UnreadFormWarning` for each form with digits left in
    ``spoken``, the reading of ``text``."""
    for form in re.findall(r"\S*\d\S*", spoken):
        warnings.warn(f"{text2spoken_tag(lang)}: no reading for {form!r} in {text!r}; "
                      "its digits are dropped", UnreadFormWarning, stacklevel=3)


# Unit symbols read after a number, as (singular, plural) names. Symbols
# and names follow the SI brochure ("Sistema Internacional de Unidades
# (SI)", Inmetro/IPQ, 2021, ISBN 978-85-86920-28-8, §5.2-5.3): the symbol
# is invariable, "l" and "L" are both the litre, "%" reads "por cento". The
# names are the dictionary forms ("quilómetro", "quilograma"); pt-BR writes
# "quilômetro". Every name is masculine -- "o grama", "duzentos gramas"
# (Inmetro, "Unidades Legais de Medida") -- so the number before a symbol is
# masculine.
UNIT_NAMES = {
    "%": ("por cento", "por cento"),
    "€": ("euro", "euros"),
    "mm": ("milímetro", "milímetros"),
    "cm": ("centímetro", "centímetros"),
    "m": ("metro", "metros"),
    "km": ("quilómetro", "quilómetros"),
    "km/h": ("quilómetro por hora", "quilómetros por hora"),
    "mm2": ("milímetro quadrado", "milímetros quadrados"),
    "cm2": ("centímetro quadrado", "centímetros quadrados"),
    "cm²": ("centímetro quadrado", "centímetros quadrados"),
    "m2": ("metro quadrado", "metros quadrados"),
    "m²": ("metro quadrado", "metros quadrados"),
    "km2": ("quilómetro quadrado", "quilómetros quadrados"),
    "km²": ("quilómetro quadrado", "quilómetros quadrados"),
    "cm3": ("centímetro cúbico", "centímetros cúbicos"),
    "cm³": ("centímetro cúbico", "centímetros cúbicos"),
    "m3": ("metro cúbico", "metros cúbicos"),
    "m³": ("metro cúbico", "metros cúbicos"),
    "mg": ("miligrama", "miligramas"),
    "g": ("grama", "gramas"),
    "kg": ("quilograma", "quilogramas"),
    "ml": ("mililitro", "mililitros"),
    "mL": ("mililitro", "mililitros"),
    "cl": ("centilitro", "centilitros"),
    "cL": ("centilitro", "centilitros"),
    "dl": ("decilitro", "decilitros"),
    "dL": ("decilitro", "decilitros"),
    "l": ("litro", "litros"),
    "L": ("litro", "litros"),
}

# Units that pt-BR reads after a number, with the names of Michaelis
# (michaelis.uol.com.br): "gigabyte", "megabyte", "terabyte", "quilobyte",
# "megabit", "gigabit", "quilobit" ("Símbolo: GB" and so on), "giga-hertz",
# "mega-hertz" and "quilo-hertz" ("sing e pl": no plural form), "hertz",
# "miliampère", "watt" and "volt" (plural "watts", "volts"); ABL, Vocabulário
# Ortográfico, list of reductions: "w" watt, "W" watt internacional, "v" and
# "V" volt(s), "pol." polegada(s). The names of "mAh", "Mbps", "Gbps" and
# "kbps" are compounds of these names, and no dictionary lists them.
#
# text2spoken leaves "KB", "MB", "GB", "TB", "Hz", "MHz", "GHz", "kbps",
# "Mbps", "Gbps", "mAh", "W", "V" and "pol" unread after a number written
# with a space, and reads the glued "2MB", "2GB" and "2TB". It reads "kB",
# "kHz" and "mA" as "kilobyte", "kilohertz" and "miliampere", which are not
# the Michaelis spellings, so the table replaces them. It reads "kW" and
# "kWh" as Michaelis spells them, so they are not in the table.
BR_UNIT_NAMES = {
    "KB": ("quilobyte", "quilobytes"),
    "kB": ("quilobyte", "quilobytes"),
    "MB": ("megabyte", "megabytes"),
    "GB": ("gigabyte", "gigabytes"),
    "TB": ("terabyte", "terabytes"),
    "kbps": ("quilobit por segundo", "quilobits por segundo"),
    "Mbps": ("megabit por segundo", "megabits por segundo"),
    "Gbps": ("gigabit por segundo", "gigabits por segundo"),
    "Hz": ("hertz", "hertz"),
    "kHz": ("quilo-hertz", "quilo-hertz"),
    "MHz": ("mega-hertz", "mega-hertz"),
    "GHz": ("giga-hertz", "giga-hertz"),
    "mA": ("miliampère", "miliampères"),
    "mAh": ("miliampère-hora", "miliampères-hora"),
    "W": ("watt", "watts"),
    "V": ("volt", "volts"),
    "pol": ("polegada", "polegadas"),
}


# ---------------------------------------------------------------------------
# Number ranges: a dash BETWEEN two digits is a numeric range, read " a ".
# text2spoken leaves a score ("3-2") and a range with an em dash ("10—20")
# as written: https://github.com/TigreGotico/text2spoken/issues/250
# Word hyphens ("chamo-me", "guarda-chuva") have letters on at least one side
# and are untouched.
# ---------------------------------------------------------------------------
_RANGE_DASH = re.compile(r"(?<=\d)[-–—−](?=\d)")


def split_number_ranges(text: str) -> str:
    """"1139-1185" -> "1139 a 1185"."""
    return _RANGE_DASH.sub(" a ", text)


# ---------------------------------------------------------------------------
# Unit symbols. The SI writes a space between a number and its unit symbol
# (SI brochure, Inmetro/IPQ 2021, §5.4.3) and between a number and "%"
# (same brochure, p. 28). Text often glues them ("7kg", "20%") or puts the
# euro sign first ("€20"). These rules restore "<number> <symbol>", which
# normalize_numbers then reads with the unit name and number agreement.
# A symbol counts only right after digits, so the letter "m" or a word
# such as "kg" in running text is never touched. text2spoken leaves a glued
# litre symbol with a capital L ("10mL", "2L") as written:
# https://github.com/TigreGotico/text2spoken/issues/249
# ---------------------------------------------------------------------------
_NUMBER = r"\d+(?:[.,]\d+)*"
_SYMBOLS = "|".join(re.escape(s) for s in
                    sorted(UNIT_NAMES, key=len, reverse=True))
_GLUED_UNIT = re.compile(rf"(?<![\w.,])({_NUMBER})({_SYMBOLS})(?![\w/²³])")
_BR_SYMBOLS = "|".join(re.escape(s) for s in sorted(BR_UNIT_NAMES, key=len, reverse=True))
_BR_UNIT = re.compile(rf"(?<![\w.,])({_NUMBER}) ?({_BR_SYMBOLS})(?![\w²³]|/[A-Za-z])(\.)?")
_SINGULAR_NUMBER = re.compile(r"[01](?:,\d+)?")
_EURO_FIRST = re.compile(rf"€ ?({_NUMBER})(?!\w)")
# A "x" or "×" between two numbers is multiplication, read "vezes": "dois
# vezes dois são quatro" (Priberam DLPO, "vezes"). Hex literals ("0x1F")
# and words ("o x da questão") have a letter on one side and are untouched.
_TIMES = re.compile(r"(?<![\w.,])(\d+(?:,\d+)?) ?[x×] ?(?=\d+(?:,\d+)?(?:[x×]\d|(?!\w)))")


def separate_unit_symbols(text: str) -> str:
    """"7kg" -> "7 kg"; "20%" -> "20 %"; "€20" -> "20 €"; "15x8" -> "15 vezes 8"."""
    text = _GLUED_UNIT.sub(r"\1 \2", text)
    text = _EURO_FIRST.sub(r"\1 €", text)
    while True:
        expanded = _TIMES.sub(r"\1 vezes ", text)
        if expanded == text:
            return text
        text = expanded


# ---------------------------------------------------------------------------
# Clock times. "HH:00" is read "<hora> hora(s)", and the reader of the digits
# takes the feminine ("uma", "duas") from "hora". Any other "HH:MM" is read
# "<hora> e <minutos>". text2spoken leaves a clock time with no time word
# before it ("Chegou 16:54.", "9:05") and "24:00" as written:
# https://github.com/TigreGotico/text2spoken/issues/251
# A whole hour can be 24 ("24:00" -> "vinte e quatro horas"); other times
# take hours 0-23. The minute loses its leading zero ("9:05" -> "9 e 5"), so
# it does not read as an ordinal or a decimal. Punctuation after the digits
# stays glued to them ("16:54." -> "16 e 54."): the reader of the digits
# splits it off.
# ---------------------------------------------------------------------------
_HOUR = r"(?:[01]?\d|2[0-3])"
_HOUR_OR_24 = r"(?:[01]?\d|2[0-4])"
_PUNCT = r"[.,;:!?)\"”…]?"
_WHOLE_HOUR = re.compile(rf"\b({_HOUR_OR_24}):00(?:(\s+horas?\b)|({_PUNCT}))")
_CLOCK_TIME = re.compile(rf"\b({_HOUR}):([0-5]\d)({_PUNCT})")


def _whole_hour_repl(match: "re.Match[str]") -> str:
    hh, noun, punct = match.groups()
    if noun:  # "12:00 horas" already names the hour
        return hh + noun
    unit = "hora" if int(hh) == 1 else "horas"
    return f"{hh} {unit}{punct}"


def _clock_time_repl(match: "re.Match[str]") -> str:
    hh, mm, punct = match.groups()
    return f"{hh} e {int(mm)}{punct}"


def expand_clock_times(text: str) -> str:
    """"16:00" -> "16 horas"; "12:00 horas" -> "12 horas"; "16:54" -> "16 e 54".
    Whole hours must be expanded first, so the ":00" case doesn't fall
    through to "16 e 0"."""
    text = _WHOLE_HOUR.sub(_whole_hour_repl, text)
    return _CLOCK_TIME.sub(_clock_time_repl, text)


# ---------------------------------------------------------------------------
# Number words, so a rule can tell that a word ends a spoken number ("oitenta
# m2" after text2spoken). A spoken number joins its words with "e" and its
# decimal part with "vírgula".
# ---------------------------------------------------------------------------
_NUMBER_WORDS = frozenset("""
    zero um uma dois duas três quatro cinco seis sete oito nove dez onze doze
    treze catorze quatorze quinze dezasseis dezesseis dezassete dezessete
    dezoito dezanove dezenove vinte trinta quarenta cinquenta sessenta setenta
    oitenta noventa cem cento duzentos duzentas trezentos trezentas
    quatrocentos quatrocentas quinhentos quinhentas seiscentos seiscentas
    setecentos setecentas oitocentos oitocentas novecentos novecentas mil
    milhão milhões bilião biliões bilhão bilhões trilião triliões trilhão
    trilhões
""".split())
_NUMBER_JOINERS = frozenset({"e", "vírgula"})


def is_number_word(core: str) -> bool:
    return core.isdigit() or core.lower() in _NUMBER_WORDS


def _is_mark(ch: str) -> bool:
    category = unicodedata.category(ch)
    return category[0] == "P" or category in ("Sm", "Sk")


_SIGNED_NUMBER = re.compile(r"[-−]?\d+(?:[.,]\d+)*")


def _split_trailing_marks(word: str) -> tuple[str, str]:
    i = len(word)
    while i > 0 and _is_mark(word[i - 1]):
        i -= 1
    return word[:i], word[i:]


# ---------------------------------------------------------------------------
# A "x" between two numbers is multiplication, read "vezes": "dois vezes dois
# são quatro" (Priberam DLPO, "vezes"). Each factor reads alone, as a
# masculine cardinal. text2spoken reads "2×2". It leaves "15x8" as written,
# and reads "2 x 2" as "dois x dois", leaving the "x":
# https://github.com/TigreGotico/text2spoken/issues/240
# ---------------------------------------------------------------------------
_FACTOR = r"\d+(?:,\d+)?"
_PRODUCT_X = re.compile(rf"(?<![\w.,]){_FACTOR}(?: ?x ?{_FACTOR})+(?!\w)")


# A number with a "x" after it and no second factor counts times: "10x sem
# juros", "zoom de 3x". A capital "X" after a number is a model label ("Honor
# 9X"), so it counts times only before "de" or "sem juros", and a capitalised
# word after the "x" marks a label too ("5x Pro"). A sign before the number
# ("$10x", "-10x") leaves the form unread. No dictionary lists the written form.
_TIMES_MARK = re.compile(r"(?<![\w.,$€#@+/-])(\d+(?:,\d+)?)(?:x| ?[xX](?= de\b| sem juros\b))(?!\w| ?\d| [A-ZÀ-Ý])")


_AFTER_MARK_SIGN = re.compile(r"\s*(?:[+*/=×÷^]|[-−–]\s*\d)")
_BEFORE_MARK_NUMBER = re.compile(r"(?:^|\s)[\d.,]*\d%?(?:\s+ou)?\s+\Z")
_BEFORE_MARK_WORD = re.compile(r"(?<!\S)[A-ZÀ-Ý]\w*\s+\Z")


def read_times_marks(text: str) -> str:
    """"10x de 50" -> "10 vezes de 50"; "1x" -> "1 vez"; "10x15" is untouched.
    After a number ("Ryzen 5 5600x"), after a capitalised word inside a
    sentence ("Redmi 9x") or before an arithmetic sign ("2x + 3") the mark is
    a label or an unknown, and "2 ou 3x" is left to the pair reader."""
    def is_label(m: "re.Match[str]") -> bool:
        before = text[:m.start()]
        word = _BEFORE_MARK_WORD.search(before)
        head = before[:word.start()].rstrip() if word else ""
        inside_sentence = head != "" and head[-1] not in ".!?…"
        return bool(_BEFORE_MARK_NUMBER.search(before) or _AFTER_MARK_SIGN.match(text, m.end())
                    or inside_sentence)

    def read(m: "re.Match[str]") -> str:
        if is_label(m):
            return m[0]
        return f"{m[1]} {'vez' if m[1] == '1' else 'vezes'}"

    return _TIMES_MARK.sub(read, text)


def read_multiplication_signs(text: str, lang: str = "pt-PT") -> str:
    """"15x8" -> "quinze vezes oito"; "2 x 3 x 4" -> "dois vezes três vezes quatro"."""
    def read(match: "re.Match[str]") -> str:
        factors = re.split(r" ?x ?", match.group())
        return " vezes ".join(text2spoken_reading(f, lang, gender="masculine") for f in factors)
    return _PRODUCT_X.sub(read, text)


def _written_after_digits(text: str, symbols: frozenset[str]) -> list[bool]:
    """For each word of ``text`` in ``symbols``, in order: whether a number in
    digits comes before it."""
    words = text.split()
    return [i > 0 and _SIGNED_NUMBER.fullmatch(words[i - 1]) is not None
            for i, w in enumerate(words) if _split_trailing_marks(w)[0] in symbols]


def _read_flagged(text: str, symbols: frozenset[str], flags: list[bool], read) -> str:
    """Rewrite the words of ``text`` in ``symbols`` whose flag is set, with
    ``read(words, i)``. text2spoken leaves these words as written, so they come
    in the same order as in the input; if their count differs, none is read."""
    words = text.split()
    positions = [i for i, w in enumerate(words) if _split_trailing_marks(w)[0] in symbols]
    if len(positions) != len(flags):
        return text
    for i, flag in zip(positions, flags):
        if flag:
            words[i] = read(words, i)
    return " ".join(words)


_SPACED_PRODUCT = re.compile(rf"(?<![\w.,]){_NUMBER}(?: x {_NUMBER})+(?!\w)")


def read_spoken_times(spoken: str, written: str, lang: str = "pt-PT") -> str:
    """The "x" that text2spoken leaves in a product written in digits: "2 x 2",
    read "dois x dois", gives "dois vezes dois". Each product of ``written`` is
    found in ``spoken`` by the readings of its factors, in either gender, so a
    product that text2spoken read ("4 x 5 m", "quatro por cinco metros") does
    not stop the next one. A product that the author wrote in words reads the
    same and keeps its "x": as many matches as ``written`` has between this
    product and the one before are skipped."""
    start = written_start = 0
    for product in _SPACED_PRODUCT.finditer(written):
        factors = ["|".join(re.escape(text2spoken_reading(factor, lang, gender=gender))
                            for gender in ("masculine", "feminine"))
                   for factor in product.group().split(" x ")]
        spoken_product = re.compile(r"(?<!\w)" + " x ".join(f"(?:{f})" for f in factors) + r"(?!\w)")
        in_words = len(spoken_product.findall(written, written_start, product.start()))
        written_start = product.end()
        match = spoken_product.search(spoken, start)
        for _ in range(in_words):
            match = match and spoken_product.search(spoken, match.end())
        if match:
            reading = match.group().replace(" x ", " vezes ")
            spoken = spoken[:match.start()] + reading + spoken[match.end():]
            start = match.start() + len(reading)
    return spoken


# ---------------------------------------------------------------------------
# Scientific notation: "1e6" is "um vezes dez elevado a seis". Mantissa and
# exponent read alone. text2spoken leaves the notation as written:
# https://github.com/TigreGotico/text2spoken/issues/249
# ---------------------------------------------------------------------------
_SCIENTIFIC = re.compile(r"(?<![\w.,])(\d+(?:[.,]\d+)?)[eE]([+\-−]?\d+)(?!\w)")


def read_scientific_notation(text: str, lang: str = "pt-PT") -> str:
    """"1e6" -> "um vezes dez elevado a seis"; "2,5e3" -> "dois vírgula cinco
    vezes dez elevado a três"."""
    def read(match: "re.Match[str]") -> str:
        mantissa = text2spoken_reading(match.group(1).replace(".", ","), lang, gender="masculine")
        exponent = text2spoken_reading(match.group(2).replace("−", "-"), lang, gender="masculine")
        return f"{mantissa} vezes dez elevado a {exponent}"
    return _SCIENTIFIC.sub(read, text)


# ---------------------------------------------------------------------------
# Unit symbols after a number that text2spoken reads but whose symbol it leaves
# as written ("dez m2"): https://github.com/TigreGotico/text2spoken/issues/249
# The names follow the SI brochure (Inmetro/IPQ 2021) in UNIT_NAMES. The
# number takes the singular as in the CLDR 49 plural rules, which text2spoken
# follows for "metro": pt-PT only for "um" ("one: i = 1 and v = 0"), pt-BR
# for an integer part of zero or one ("one: i = 0..1"), so "um vírgula oito
# litro" in pt-BR.
# ---------------------------------------------------------------------------
_UNREAD_UNITS = frozenset({"mm2", "cm2", "m2", "km2", "cm3", "m3", "mg", "mL", "cl", "cL", "dl", "dL", "L"})


def _number_before(words: list[str], i: int) -> list[str]:
    """The words of the spoken number that ends at words[i - 1]."""
    j = i
    while j > 0 and (is_number_word(words[j - 1])
                     or (words[j - 1].lower() in _NUMBER_JOINERS and j > 1
                         and is_number_word(words[j - 2]))):
        j -= 1
    return [w.lower() for w in words[j:i]]


def read_unit_symbols(spoken: str, written: str, lang: str = "pt-PT") -> str:
    """The unit symbols of ``spoken`` that follow a number written in digits in
    ``written``: "10 mg", read "dez mg", gives "dez miligramas". In "dois L"
    the "L" is a letter and stays."""
    brazilian = text2spoken_tag(lang) == "pt-BR"
    flags = _written_after_digits(separate_unit_symbols(written), _UNREAD_UNITS)

    def read(words: list[str], i: int) -> str:
        symbol, trail = _split_trailing_marks(words[i])
        number = _number_before(words, i)
        if brazilian:
            integer = number[:number.index("vírgula")] if "vírgula" in number else number
            plural = integer not in (["zero"], ["um"], ["uma"])
        else:
            plural = number not in (["um"], ["uma"])
        name = UNIT_NAMES[symbol][plural]
        return (name.replace("quilómetro", "quilômetro") if brazilian else name) + trail
    return _read_flagged(spoken, _UNREAD_UNITS, flags, read)


# ---------------------------------------------------------------------------
# A number between marks ("/7/", ":7:") reads alone, as a masculine cardinal.
# A mark is punctuation or a math or modifier symbol. text2spoken reads it
# wrong or leaves it as written: https://github.com/TigreGotico/text2spoken/issues/250
# ---------------------------------------------------------------------------
def read_joined_numbers(text: str, lang: str = "pt-PT") -> str:
    """"casa /7/ casa" -> "casa /sete/ casa"; "25:00" is untouched."""
    out = []
    for w in text.split():
        i, j = 0, len(w)
        while i < j and _is_mark(w[i]):
            i += 1
        while j > i and _is_mark(w[j - 1]):
            j -= 1
        core = w[i:j]
        if core.isdecimal() and (i or j < len(w)):
            w = w[:i] + text2spoken_reading(core, lang, gender="masculine") + w[j:]
        out.append(w)
    return " ".join(out)


# ---------------------------------------------------------------------------
# text2spoken leaves a bare dot number as written: a section ("secção 3.2"),
# which it keeps as a label (text2spoken#429), a version or name
# ("Indústria 4.0", "Romanos 13.8") or a decimal before an amount word
# ("10.4 euros", https://github.com/TigreGotico/text2spoken/issues/542). Most are labels, so
# this rewrite reads them with "ponto", as text2spoken reads a version, and
# masculine, as a label (tugaphone#324). After "às", "das" or "pelas"
# (text2spoken#522), or "as" after até, desde, após, para or entre
# (text2spoken#543), text2spoken reads every time and leaves only an amount,
# so that number reads as a decimal. "à" and "e as" are not in this list:
# text2spoken leaves a label after them ("quanto à 8.14"). "92.073" is a
# thousands group.
# ---------------------------------------------------------------------------
_DOT_NUMBER = re.compile(r"(?<![\w.,])(\d+)\.(\d+)(?![\w,]|\.\w)")
_CLOCK_WORD_BEFORE = re.compile(r"\b(?:às|das|pelas|(?:até|desde|após|para|entre)\s+as)\s+$", re.IGNORECASE)


@functools.lru_cache(maxsize=1024)
def _say_label_digits(digits: str, lang: str) -> str:
    rest = digits.lstrip("0") or "0"
    return "zero " * (len(digits) - len(rest)) + text2spoken_reading(rest, lang, gender="masculine")


def read_dot_numbers(text: str, lang: str) -> str:
    """"secção 3.2" -> "secção três ponto dois"; "das 4.25 por cento" -> "das 4,25 por cento"."""
    def read(m):
        whole, part = m.groups()
        if len(part) == 3:
            return m.group()
        if _CLOCK_WORD_BEFORE.search(text, max(0, m.start() - 16), m.start()):
            return f"{whole},{part}"
        return f"{_say_label_digits(whole, lang)} ponto {_say_label_digits(part, lang)}"
    return _DOT_NUMBER.sub(read, text)


# ---------------------------------------------------------------------------
# A pair of numbers in digits, "de 1 a 2 casas" or "entre 1 e 2 casas", whose
# noun may give the first number another gender. text2spoken leaves the pair
# as written: https://github.com/TigreGotico/text2spoken/issues/134
# No source gives the gender of the first number, so it reads in the
# masculine, and text2spoken then reads the second number with its noun.
# text2spoken also leaves a pair that it should read when a comma or a closing
# bracket follows the second number ("de 1 a 2, casas", "o valor (de 2 a 3)
# varia muito"): the mark does not end the pair, and a verb that ends in -a
# ("varia", "ajuda") reads as a feminine noun.
# https://github.com/TigreGotico/text2spoken/issues/272
# When a comma or a stop follows the second number, no noun counts the pair,
# and both numbers read in the masculine: "Venceu por 2 a 0, nesta
# terça-feira" -> "dois a zero" (text2spoken#272 and its pt-512 row).
# This rewrite runs on what text2spoken read, so a pair that text2spoken reads
# keeps its reading.
# ---------------------------------------------------------------------------
_OPENING_MARK = r"[(«\"“']?"
_PAUSE = r"[)»\"”']?[,;.!?](?![\dºª])"
_PAIR = re.compile(
    rf"(?<![\w.,])(?:(?<=\b[Ee]ntre\s)|(?<=\bENTRE\s))(?P<first>{_NUMBER})"
    rf"(?P<link>\s+[eE]\s+{_OPENING_MARK})(?P<second>{_NUMBER})(?P<pause>{_PAUSE})?"
    rf"|(?<![\w.,])(?P<first2>{_NUMBER})"
    rf"(?P<link2>\s+(?i:a|à|às|ao|aos)\s+{_OPENING_MARK})(?P<second2>{_NUMBER})"
    rf"(?P<pause2>{_PAUSE})?")


def read_number_pairs(text: str, lang: str = "pt-PT", scale: Optional[str] = None) -> str:
    """The pairs of numbers that text2spoken leaves as written, read: "de 1 a 2
    casas" -> "de um a duas casas"; "entre 1 e 2 casas" -> "entre um e duas
    casas"."""
    def read(m):
        first, link, second, pause = (m.group("first", "link", "second", "pause") if m.group("first")
                                      else m.group("first2", "link2", "second2", "pause2"))
        if pause:
            second = text2spoken_reading(second, lang, scale, gender="masculine")
        return text2spoken_reading(first, lang, scale, gender="masculine") + link + second + (pause or "")

    first_read = _PAIR.sub(read, text)
    return text2spoken_reading(first_read, lang, scale) if first_read != text else text


# ---------------------------------------------------------------------------
# Forms of digits that text2spoken leaves as written.
#
# * A month and a year, "03/2028": the month is two digits, 01 to 12, so that
#   "1/2023" stays a fraction. Both lects read it only after a word that
#   announces a date ("vence em 03/2028", "fatura de 11/2026", "até 12/2030"),
#   because "n.º 12/2020", "Edital 01/2025" and "10/2000" name a document or
#   a ratio. The year is 1900 to 2100.
# * pt-BR only: the postal code CEP ("01310-100", five digits, a hyphen and
#   three digits) reads digit by digit. The toll-free prefix "0800" reads "zero
#   oitocentos", and the digits after it read one by one. The inch mark right
#   after digits ('55"') is the unit "pol" ("polegada"), unless a double quote
#   is open or a prime ("15' 20\"") comes before the number. The CEP format is
#   the Correios format; the readings are common usage that no dictionary or
#   standard lists.
# ---------------------------------------------------------------------------
_MONTHS = ("janeiro fevereiro março abril maio junho julho agosto setembro "
           "outubro novembro dezembro").split()
_MONTH_YEAR = re.compile(r"(?<![\w/.,-])(0[1-9]|1[0-2])/((?:19|20)\d\d|2100)(?![\w/])")
_DATE_WORDS = frozenset("em desde até para mês competência referência vencimento validade".split())
_DATE_NOUNS = frozenset("""fatura garantia vence vencimento válido validade mês competência
    referência data emissão nascimento pagamento expira entrega partir""".split())
_DIGIT_NAMES = "zero um dois três quatro cinco seis sete oito nove".split()
_CEP = re.compile(r"(?<![\w.,-])\d{5}-\d{3}(?![\w-]|[.,]\d)")
_TOLL_FREE = re.compile(r"(?<![\w.,$€-])(?<!\$ )(?<!€ )\(?0800\)?(?:[ .-](\d+(?:[ .-]\d+)*))?(?![\w-]|[.,]\d)")
_INCH_NUMBER = re.compile(r"(?<![\w.,/'’′\"“-])\d+(?:[.,]\d+)?\Z")
_PRIMES = ("'", "’", "′")
_ZERO_OITO_ZERO_ZERO = re.compile(r"\b[Zz]ero oito zero zero\b")
_DECIMAL_DOT = re.compile(r"(\d+)\.(\d{1,2})")


def _announces_date(tokens: list[str]) -> bool:
    """Whether the words before a month/year say that it is a date. A second
    form after "a" or "e" counts only when the form before it is a date."""
    words = [w.strip(":,;(\"'").lower() for w in tokens[-2:]]
    if not words:
        return False
    last = words[-1]
    if last in _DATE_WORDS:
        return True
    if last == "de":
        return len(words) == 1 or words[-2] in _DATE_NOUNS
    return (last in ("a", "e", "ao") and len(words) > 1 and _MONTH_YEAR.fullmatch(words[-2]) is not None
            and _announces_date(tokens[:-2]))


def _read_month_year(match: "re.Match[str]") -> str:
    if not _announces_date(match.string[:match.start()].split()):
        return match.group()
    return f"{_MONTHS[int(match[1]) - 1]} de {match[2]}"


def _toll_free_digits(match: "re.Match[str]") -> str:
    return re.sub(r"\D", "", match[1] or "")


def _read_toll_free(match: "re.Match[str]") -> str:
    """"0800" reads "zero oitocentos". A number with six digits or more after
    it stays as it is: text2spoken reads it as a phone number, and
    :func:`_say_toll_free_prefix` then reads its "0800". A group of one or
    two digits, with no other group and no leading 0, is a number of its own
    ("0800 24 horas"). Anything else, such as "0800 1234", "0800 12 34",
    "0800 24-7" or "(11) 0800-1234", is a phone shape and keeps the reading
    of text2spoken."""
    digits = _toll_free_digits(match)
    if len(digits) >= 6:
        return match.group()
    if match.string[:match.start()].rstrip().endswith(")"):
        return match.group()
    if not digits:
        return "zero oitocentos"
    separator = match.group()[match.start(1) - match.start() - 1]
    if len(digits) > 2 or digits[0] == "0" or separator == "-":
        return match.group()
    return "zero oitocentos" + match.group()[match.start(1) - match.start() - 1:]


def _say_toll_free_prefix(spoken: str, text: str) -> str:
    """The "zero oito zero zero" that text2spoken reads for each "0800" phone
    number of ``text`` becomes "zero oitocentos". If the counts differ, a
    phone number of another origin is among them, and none changes."""
    count = sum(len(_toll_free_digits(m)) >= 6 for m in _TOLL_FREE.finditer(text))
    if len(_ZERO_OITO_ZERO_ZERO.findall(spoken)) != count:
        return spoken
    return _ZERO_OITO_ZERO_ZERO.sub(lambda m: m[0][:4] + " oitocentos", spoken)


def _read_inch_marks(text: str) -> str:
    """'55"' -> "55 pol", except where the mark closes a quotation or ends
    a seconds value: 'Vi "Apollo 13" ontem.' and "Ângulo de 15' 20"." stay."""
    pieces, last, opened = [], 0, False
    for quote in re.finditer('"', text):
        before = text[:quote.start()]
        number = _INCH_NUMBER.search(before)
        after_prime = number is not None and before[:number.start()].rstrip().endswith(_PRIMES)
        if number and not opened and not after_prime and not text[quote.end():quote.end() + 1].isalnum():
            pieces.append(text[last:quote.start()] + " pol")
            last = quote.end()
        else:
            opened = not opened
    return "".join(pieces) + text[last:]


_PLAIN_NUMBER = re.compile(r"\d+(?:,\d+)?|\d{1,3}(?:\.\d{3})+")
_JOINED_BEFORE = re.compile(r"(?:\d\s*[x×/–—−-]\s*|[+−-])\Z")
_SCALE_WORDS = frozenset("milhão milhões bilhão bilhões trilhão trilhões".split())


def _br_unit_name(match: "re.Match[str]") -> str:
    """The unit symbol after a number in its name, with the number as it
    stands: text2spoken reads it in its context ("2 x 10 W", "100–240 V").
    The number of "mAh" reads here, because the feminine "hora" at the end of
    the name would give it the feminine. A number that is joined to another
    ("2 x 2000 mAh") or signed keeps its symbol, as text2spoken reads it. A
    unit after a fraction ("50/60Hz", "3/4 pol") keeps the reading that
    text2spoken gives. A period after "pol" ends the abbreviation, and stays
    only at a sentence end."""
    number, symbol, period = match.groups()
    before = match.string[:match.start()]
    if before.endswith("/") and before[-2:-1].isdigit():
        return match.group()
    number = _DECIMAL_DOT.fullmatch(number) and number.replace(".", ",") or number
    plural = _SINGULAR_NUMBER.fullmatch(number) is None
    if symbol == "mAh":
        if not _PLAIN_NUMBER.fullmatch(number) or _JOINED_BEFORE.search(before):
            return match.group()
        number = text2spoken_reading(number, "pt-BR", gender="masculine")
        if number.split()[-1] in _SCALE_WORDS:
            number += " de"
    rest = match.string[match.end():].lstrip()
    keep_period = period and (symbol != "pol" or not rest or not rest[0].islower())
    return f"{number} {BR_UNIT_NAMES[symbol][plural]}" + ("." if keep_period else "")


def read_digit_forms(text: str, lang: str) -> str:
    """"vence em 03/2028" -> "vence em março de 2028"; "10x" -> "10 vezes";
    pt-BR also "01310-100"
    -> "zero um três um zero um zero zero", "0800" -> "zero oitocentos", '55"'
    -> "cinquenta e cinco polegadas" and "16GB" -> "dezesseis gigabytes". The
    unit takes the singular for a number of 0 or 1, as in CLDR 49 ("one: i =
    0..1")."""
    text = read_times_marks(_MONTH_YEAR.sub(_read_month_year, text))
    if text2spoken_tag(lang) == "pt-BR":
        text = _CEP.sub(lambda m: " ".join(_DIGIT_NAMES[int(d)] for d in m[0] if d != "-"), text)
        text = _TOLL_FREE.sub(_read_toll_free, text)
        text = _read_inch_marks(text)
        text = _BR_UNIT.sub(_br_unit_name, text)
    return text


def read_numbers(text: str, lang: str = "pt-PT", scale: Optional[str] = None) -> str:
    """:func:`normalize_numbers` with no warning: text2spoken reads ``text``,
    the fallback rewrites above read the forms that it leaves as written, and
    text2spoken reads the digits that they leave."""
    text = read_digit_forms(text, lang)
    spoken = text2spoken_reading(text, lang, scale)
    if text2spoken_tag(lang) == "pt-BR":
        spoken = _say_toll_free_prefix(spoken, text)
    exposed = read_spoken_times(read_multiplication_signs(spoken, lang), text, lang)
    exposed = read_scientific_notation(exposed, lang)
    exposed = read_dot_numbers(exposed, lang)
    exposed = separate_unit_symbols(exposed)
    exposed = split_number_ranges(exposed)
    exposed = expand_clock_times(exposed)
    if exposed != spoken:
        exposed = text2spoken_reading(exposed, lang, scale)
    exposed = read_number_pairs(exposed, lang, scale)
    exposed = read_unit_symbols(exposed, text, lang)
    return read_joined_numbers(exposed, lang)


def normalize_numbers(text: str, lang: str = "pt-PT", strict: bool = True,
                      scale: Optional[str] = None) -> str:
    """Rewrite the numbers, dates, times, money, measures and abbreviations of
    ``text`` as the words a speaker of ``lang`` says.

    "Nasceu a 25/12/2023." reads "Nasceu a vinte e cinco de dezembro de dois
    mil e vinte e três.". The rest of the text stays as written, so text that
    is already spelled out comes back unchanged.

    ``scale`` is ``"long"`` or ``"short"``. It overrides the scale of the
    variety: ``10^9`` is "mil milhões" in ``pt-PT`` and "um bilhão" in
    ``pt-BR``. A form that text2spoken leaves as written stays as written,
    and a form with digits gives an :class:`UnreadFormWarning`. With
    ``strict``, an error in text2spoken raises; without it, ``text`` comes
    back as written.
    """
    try:
        spoken = read_numbers(text, lang, scale)
    except Exception:
        if strict:
            raise
        return text
    warn_unread_digits(spoken, text, lang)
    return spoken
