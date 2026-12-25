"""Code-switch handling: embedded Spanish / French / English routed and nativized.

Portuguese text embeds English loans (``download``, ``site``, ``feedback``),
Spanish on the Uruguayan border (``pt-UY``, *portunhol*) and French fragments.
The Portuguese lattice mispronounces such a word, and the raw contact lattice
can emit phones outside the Portuguese inventory the voice was trained on.

So a word-level decision (the char-Markov detector in :mod:`tugaphone.langdetect`,
with an orthographic heuristic as fallback) routes each token to Portuguese or
to one of es/fr/en. A contact word is transcribed through the orthography2ipa
``es-ES`` / ``fr-FR`` / ``en-GB`` lattice, and each phone of the result is
projected onto the Portuguese inventory (arbtok's total nativization: never
drop a segment). There is no sub-word alignment. Portuguese already has
``/v z ʃ ʒ ʁ ɲ ʎ w j/`` and the nasal vowels, so only the interdentals
``/θ ð/``, French ``/y ø œ/``, English ``/ɹ/`` and ``/ŋ/`` move.

The ``contact`` parameter selects the contact language:

* ``"none"`` (default) — every token is Portuguese. Portuguese shares the
  Romance character-shape with Spanish and French too tightly for statistical
  routing to be safe unattended, so code-switching is opt-in;
* ``"auto"`` — classify each contact word as English, French or Spanish; an
  unclassified contact word falls to the dialect's default side
  (:func:`tugaphone.registry.default_contact`);
* ``"es"`` / ``"fr"`` / ``"en"`` — force that contact lattice for detected
  contact words.

Loanword-adaptation conventions
-------------------------------
Where the phonological-adaptation literature on Portuguese anglicisms and
borrowings documents a substitution it is followed (interdental stopping to
``/t d/``, English rhotic to the Portuguese tap ``/ɾ/``, five-/seven-vowel
mapping, denasalised-then-renasalised French vowels onto Portuguese nasals);
where the literature is silent the mapping is stated as a **convention**, not a
claim. The per-table comments mark which is which.

Curated loanword lexicon
-------------------------
``tugaphone/data/loanwords.json`` holds common-noun English loans (``online``,
``software``, ``airbag``, ...) that a Portuguese speaker says close to English
but that the heuristic and the detector's margin miss, because they use only
Portuguese letters. A whole-word, case-insensitive hit routes the word onto the
``en`` path (:func:`is_known_loanword`); the ``en-GB`` lattice and
:func:`_nativize` still give its pronunciation.

The word list is ported from `logus2k/tts_eu_pt
<https://github.com/logus2k/tts_eu_pt>`_ (Antonio Cruz, Apache-2.0), which
curated it to common nouns only. Its ``en-GB`` IPA (generated offline with
espeak) stays in the data file as documentation and test gold, and is never
read at phonemization time. About 140 upstream entries are left out: words that
already have a lusophonized ``tugalex`` pronunciation (``cover``, ``face``,
``for``, ``media``, ...) and proper nouns the upstream curation missed
(``aberdeen``, ``batman``, ``google``, ...).
"""
from __future__ import annotations

import functools
import json
import re
from pathlib import Path
from typing import Callable, Container, Dict, FrozenSet, List, Optional, Tuple

from aportuguesador import respell_text
from linguatag import with_default_region
from orthography2ipa import G2P
from orthography2ipa import parse_markup

from tugaphone import langdetect
from tugaphone.registry import foreign_respell_lang
from tugaphone.langdetect import is_keep_word
from tugaphone.text_normalization import stays_portuguese

# ---------------------------------------------------------------------------
# Detection (orthographic fallback — used only when the Markov detector,
# tugaphone.langdetect, is unavailable).
# ---------------------------------------------------------------------------

#: Letters not used natively in Portuguese orthography (loans/proper names only).
#: Portuguese uses ``ç`` and the accented vowels ``á é í ó ú â ê ô à ã õ``
#: natively, so — unlike Basque — those are *not* contact signals. ``k w y`` are.
_NON_PT_LETTERS = set("kwyñ")

#: Letters that point specifically at Spanish.
_SPANISH_LETTERS = set("ñ")

#: Letters/accents that point specifically at French (excluding ``ç``, ``ê``,
#: ``ô``, ``â``, ``à`` which Portuguese also uses). ``è`` is a French cue only
#: through :func:`_has_french_letter`.
_FRENCH_LETTERS = set("ëïîûùœæ")

#: Accents that mark a word with ``è`` as Portuguese spelling. French spelling
#: never uses them (it does use é â ê ô): |pósstèr|, |ècsabáite|.
_PT_STRESS_ACCENTS = set("áíóúãõ")

#: Suffixes after which a grave accent marks the open vowel of the base
#: (Acordo Ortográfico 1945, Base XXIII, portal-acordo-ortografico-1945.md):
#: "sòmente", "sòzinho", "cafèzeiro", "pèzito", "chàzada", "santa-fèzal".
_PT_GRAVE_SUFFIXES = ("mente", "zinho", "zinha", "zinhos", "zinhas",
                      "zito", "zita", "zitos", "zitas", "zeiro", "zada",
                      "zona", "zorro", "zudo", "zal")

#: Portuguese diacritics. English spelling has none of them, so a token that
#: carries one never takes the English path ("karaokê").
_PT_DIACRITICS = set("ãõçâêôáéíóúàò")

#: English orthographic digraphs absent from native Portuguese spelling.
#: Deliberately excludes sequences that occur natively in Portuguese — ``nh``
#: ``lh`` (native digraphs), ``oo`` (``voo``, ``coordenar``) — so the signal
#: never fires on a Portuguese word.
_ENGLISH_DIGRAPHS = ("th", "sh", "wh", "ck", "gh", "ght", "ph", "ww", "yy")

# Portuguese is the matrix language, so it wins every homograph: a token that is
# a Portuguese wordform (:data:`tugaphone.langdetect.PORTUGUESE_KEEP`) stays
# Portuguese no matter which contact list below also claims it. The lists stay
# complete for the language they document — ``por`` really is a Spanish function
# word and ``mais`` a French one — because a whole-word test cannot disambiguate
# a homograph on its own.

#: Very common Spanish function words (no non-Portuguese letter of their own).
_SPANISH_STOPWORDS = {
    "el", "los", "las", "del", "por", "para", "con", "una", "unos", "unas",
    "más", "muy", "pero", "como", "este", "esta", "esto", "y", "su", "sus",
}

#: Very common French function words.
_FRENCH_STOPWORDS = {
    "le", "les", "des", "du", "et", "un", "une", "dans", "pour", "avec",
    "sur", "pas", "plus", "très", "mais", "cette", "au", "aux", "je", "vous",
}

#: Very common English function/register words (tech, music, media).
_ENGLISH_STOPWORDS = {
    "the", "of", "and", "to", "in", "is", "it", "for", "with", "this",
    "that", "on", "at", "as", "by", "live", "new", "best", "feat", "remix",
    "online", "web", "app", "software", "hardware", "streaming", "stream",
    "download", "upload", "email", "startup", "feedback", "password",
    "weekend", "rock", "pop", "jazz", "band", "single", "album", "site",
    "link", "post", "story", "stories", "reels", "gamer", "gaming", "player",
    "smartphone", "notebook", "mouse", "print", "screenshot", "deadline",
}

#: Union of all contact stopwords, for the language-agnostic contact test.
_CONTACT_STOPWORDS = _SPANISH_STOPWORDS | _FRENCH_STOPWORDS | _ENGLISH_STOPWORDS

_LOANWORD_DATA = Path(__file__).parent / "data" / "loanwords.json"


@functools.lru_cache(maxsize=1)
def _loanword_readings() -> Dict[str, str]:
    return json.loads(_LOANWORD_DATA.read_text(encoding="utf-8"))


@functools.lru_cache(maxsize=1)
def _loanwords() -> FrozenSet[str]:
    """The curated English-loanword set (lower-case, whole-word keys)."""
    return frozenset(_loanword_readings())


def is_known_loanword(token: str) -> bool:
    """Whether *token* is a whole-word, case-insensitive hit in the curated
    English loanword lexicon (:func:`_loanwords`). Never matched on a
    substring — a token that merely *contains* a loanword does not count."""
    return _strip(token) in _loanwords()


def _strip(token: str) -> str:
    """Lower-case a token and strip surrounding punctuation for testing."""
    return token.strip("".join(
        c for c in token if not (c.isalpha() or c == "-"))).lower()


def _has_french_letter(core: str) -> bool:
    """Whether *core* has a French letter; ``è`` counts unless the word is
    pre-1973 Portuguese spelling (Base XXIII) or a Priberam respelling."""
    if any(ch in _FRENCH_LETTERS for ch in core):
        return True
    if "è" not in core:
        return False
    return not (any(ch in _PT_STRESS_ACCENTS for ch in core)
                or core.endswith(_PT_GRAVE_SUFFIXES))


def _has_english_signal(core: str) -> bool:
    """Whether *core* (a stripped lower-case token) looks English.

    ``w`` and ``y`` are not native Portuguese letters and point at English/
    Germanic material; the English digraphs (``th sh wh ck gh ph …``) never occur
    in native Portuguese spelling. ``k`` alone is a weaker signal (it also appears
    in Greco-Latin and other loans), so it is not treated as English on its own.
    """
    if core in _ENGLISH_STOPWORDS:
        return True
    if any(dg in core for dg in _ENGLISH_DIGRAPHS):
        return True
    return ("w" in core or core.endswith("y")) and not _has_french_letter(core)


def is_contact_word(token: str) -> bool:
    """Heuristically decide whether *token* is embedded contact-language text."""
    core = _strip(token)
    if not core:
        return False
    if is_keep_word(core):
        return False
    if core in _loanwords():
        return True
    if any(ch in _NON_PT_LETTERS for ch in core) or _has_french_letter(core):
        return True
    if _has_english_signal(core):
        return True
    return core in _CONTACT_STOPWORDS


def contact_language(token: str, default_side: str = "en") -> str:
    """Classify a *contact* token as ``"en"``, ``"fr"`` or ``"es"``.

    Only meaningful for a token that :func:`is_contact_word` already flagged.
    English is checked first (its digraph/function-word signals are the most
    specific), then the Spanish/French accent split; a token with no
    language-specific signal falls back to ``default_side`` (the dialect's
    contact side — English for most lects, Spanish for the Uruguayan border).
    A Portuguese keep-list wordform returns ``"pt"``: it is not contact material,
    whichever contact stopword list also lists it. A token with a Portuguese
    diacritic that would otherwise go to English also returns ``"pt"``.
    """
    core = _strip(token)
    if is_keep_word(core):
        return "pt"
    if core in _loanwords():
        return "en"
    pt_marked = any(ch in _PT_DIACRITICS for ch in core)
    if _has_english_signal(core) and not pt_marked:
        return "en"
    if _has_french_letter(core) or core in _FRENCH_STOPWORDS:
        return "fr"
    if any(ch in _SPANISH_LETTERS for ch in core) or core in _SPANISH_STOPWORDS:
        return "es"
    if default_side == "en" and pt_marked:
        return "pt"
    return default_side


# ---------------------------------------------------------------------------
# Nativization: project a contact-language IPA string onto Portuguese phones.
# ---------------------------------------------------------------------------

#: Combining/length marks dropped before projection (stress, liaison, length).
#: The nasal tilde is *kept* — Portuguese has nasal vowels, so a French nasal
#: vowel projects onto a Portuguese nasal vowel rather than being denasalised.
_DROP = ("ˈ", "ˌ", "‿", "ː", "ˑ")

#: Phones shared by every contact language that Portuguese lacks. Small, because
#: Portuguese already has ``/v z ʃ ʒ/`` and the glides.
_NATIVIZE_COMMON = {
    "ɥ": "j",    # labial-palatal glide → palatal glide
    "ə": "ɐ",    # mid-central vowel → Portuguese /ɐ/
    # Priberam pt-PT respellings: hardware |àrduére|, marketing |márqueting|.
    "ɑ": "a",    # back open → /a/
    "ɜ": "ɛ",
}

#: Romance-specific projection (Spanish + French). Portuguese keeps ``/ʁ/``,
#: ``/ʎ/`` and the nasal vowels, so this is short.
_NATIVIZE_ROMANCE = {
    **_NATIVIZE_COMMON,
    "θ": "s",    # Castilian interdental → seseo /s/ (Portuguese has no /θ/)
    "β": "b", "ð": "d", "ɣ": "ɡ",   # Spanish approximants → their stops
    "ʝ": "ʒ",    # Spanish yeísmo fricative → Portuguese /ʒ/ (convention)
    "ɟʝ": "dʒ",  # affricated /ʝ/ → /dʒ/
    "x": "ʁ",    # Spanish jota / velar fricative → Portuguese uvular
    "ʀ": "ʁ", "r": "ʁ",   # trills → Portuguese uvular /ʁ/ (tap /ɾ/ kept)
    "y": "i",    # French /y/ → /i/
    "ø": "e", "œ": "ɛ",   # French rounded front → /e ɛ/
    # French nasal vowels → Portuguese nasal vowels (gentle: both exist)
    "ɑ̃": "ɐ̃", "ɛ̃": "ẽ", "ɔ̃": "õ", "œ̃": "ẽ", "æ̃": "ẽ",
}

#: English-specific projection. See the module docstring for the convention/
#: literature split.
_NATIVIZE_ENGLISH = {
    **_NATIVIZE_COMMON,
    # diphthongs first (longest-first matching also handles this)
    "eɪ": "ej", "aɪ": "aj", "ɔɪ": "ɔj", "aʊ": "aw", "oʊ": "ow", "əʊ": "ow",
    # interdentals → stops (TH-stopping, the common Portuguese adaptation)
    # θ→t: Assis 2007, p.189–190 §4.3.3: thriller [θrɪlər] → [triler], "a
    # substiuição é feita por /t/". ð→d has no saved source.
    "θ": "t", "ð": "d",
    # rhotic / velar-nasal / dark-l substitutions
    "ɹ": "ɾ", "ɻ": "ɾ", "ɫ": "l", "ŋ": "n", "ʍ": "w",
    # /w j v z dʒ tʃ ʃ ʒ/ are all native Portuguese — kept, not remapped.
    # vowels to the Portuguese inventory (gentle: /ɔ ɛ/ already exist)
    # ʌ→a: Assis 2007, p.192 §4.3.7: /ʌ/ "costuma ser adaptado para /a/".
    # ɒ→ɔ (indirect, the source vowel is American /ɑ/): Assis 2007, p.188
    # §4.3.1: /ɑ/, "grafado por <o>, é substituído pelo som /ɔ/" (pop, rock).
    # ɪ→i: Assis 2007, p.191 §4.3.5: "o fonema /ɪ/ do IA passa a ser
    # realizado como /i/ em PB".
    "æ": "a", "ʌ": "a", "ɒ": "ɔ",
    "ɪ": "i", "ʊ": "u", "ɝ": "ɛ",
}


#: Each projection table as (source, target) pairs, longest source first.
_NATIVIZE_PAIRS = {english: sorted(table.items(), key=lambda pair: len(pair[0]), reverse=True)
                   for english, table in ((False, _NATIVIZE_ROMANCE), (True, _NATIVIZE_ENGLISH))}


def _nativize(ipa: str, english: bool = False) -> str:
    """Project a contact-language IPA string onto the Portuguese inventory,
    with the English table or the Romance (Spanish/French) table."""
    for d in _DROP:
        ipa = ipa.replace(d, "")
    for src, dst in _NATIVIZE_PAIRS[english]:
        ipa = ipa.replace(src, dst)
    return ipa


# ---------------------------------------------------------------------------
# The contact transcriber.
# ---------------------------------------------------------------------------

@functools.lru_cache(maxsize=None)
def _contact_engine(contact: str) -> G2P:
    """A cached orthography2ipa engine for the contact lattice."""
    return G2P(with_default_region(contact))


#: Assis (2007), Adaptações fonológicas de estrangeirismos do inglês no PB,
#: MA dissertation, UNESP: Brazilian speakers read an English word-initial /r/
#: as the native strong r ("optam por [h]", p. 80, ranking and rock), and the
#: final /θ/ of bluetooth as /f/ ("normalmente o substituem por /f/", p. 79).
#: The source has Brazilian data only.
_ENGLISH_ONSET_R = re.compile(r"^(ˈ?)ɹ")
_ENGLISH_FINAL_THETA = re.compile(r"θ$")


@functools.lru_cache(maxsize=None)
def _strong_r(lect: str) -> str:
    """The lect's strong r: the onset of its reading of «rato»."""
    return G2P(lect).transcribe("rato").lstrip("ˈ")[0]


#: Assis (2007), section 4.3.11 "Influência da grafia na leitura", p. 194:
#: "verificou-se a influência da forma ortográfica da palavra original inglesa
#: como fator direcionador da sua pronúncia no contexto de PB". The p. 143 table
#: keeps the written coda r in the adapted forms: marketing /ˈmaR.ke.tɪN/,
#: internet /iN.teR.ˈne.ti/, laser /ˈlej.zeR/. For pt-PT, Priberam respells
#: these loans with the r kept: hardware |àrduére|, software |softuére|,
#: sweater |suétèr|, marketing |márqueting|, airbag |erbegue|
#: (priberam_*.html in the papers library). The en-GB lattice is non-rhotic,
#: so the r is put back after the vowel slot that spells it.
_VOWEL_LETTERS = frozenset("aeiouy")


def _is_coda_r(word: str, i: int) -> bool:
    """Whether the letter ``r`` at *i* closes a syllable: before a consonant
    letter other than ``r``, at the word end, or before a silent final ``e``
    (``hardware``)."""
    rest = word[i + 1:]
    return not rest or rest == "e" or rest[0] not in _VOWEL_LETTERS | {"r"}


#: Assis (2007), p.189 §4.3.2: /æ/ is replaced "pelo som semelhante /ɛ/"
#: (fast food, jazz, rappers). p.192 §4.3.6: /ə/ "é substituído pelo som /e/
#: pelos falantes de PB", but is read /a/ "por influência da letra <a> na forma
#: gráfica" (megabytes, socialites, crystal). Brazilian data only. A schwa is
#: unstressed, so the /a/ reading surfaces as unstressed [ɐ] (gold pt-BR-contact-16
#: gives pizza ˈpitsɐ).
_BR_SCHWA = re.compile(r"ə(?!ʊ)")


def _brazilian_vowels(phone: str, letters: str) -> str:
    """Apply the pt-BR /æ/ and /ə/ adaptations to one vowel slot."""
    return _BR_SCHWA.sub("ɐ" if "a" in letters else "e", phone.replace("æ", "ɛ"))


_NUCLEUS = re.compile(r"[aeiouæɑɒɔəɛɜɪʊʌ]+ː?")


def _full_vowels_from_lexicon(word: str, slots, phones: List[str]) -> List[str]:
    """Replace each [ə] nucleus, in a slot spelled by one vowel letter with no
    vowel letter after it, that
    the curated loanword reading of *word* gives as a full vowel (backup bˈakʌp, laptop lˈaptɒp, smartphone
    smˈɑːtfəʊn). The rule engine reduces the second part of a compound or
    clipping, but speakers keep the full vowel: Assis 2007 p.192 §4.3.7
    maps /ʌ/ to /a/, and p.188 §4.3.1 maps /ɑ/ spelled <o> to /ɔ/.
    The lexicon writes /æ/ as [a]. A lexicon [ɪ] spelled <e> stays [ə]:
    speakers follow the letter (p.192 §4.3.6, /ə/ → /e/). Nothing changes
    when the nucleus counts do not align."""
    reading = _loanword_readings().get(word)
    if reading is None:
        return phones
    full = _NUCLEUS.findall(reading)
    per_slot = [_NUCLEUS.findall(p) for p in phones]
    if sum(map(len, per_slot)) != len(full):
        return phones
    out, k = [], 0
    for slot, phone, nuclei in zip(slots, phones, per_slot):
        start, end = slot.span
        letters = word[start:end]
        one_letter = (sum(c in _VOWEL_LETTERS for c in letters) == 1
                      and word[end:end + 1] not in _VOWEL_LETTERS)
        for nucleus in nuclei:
            if (nucleus == "ə" and full[k] != "ə" and one_letter
                    and not (full[k] == "ɪ" and "e" in letters)):
                phone = phone.replace("ə", "æ" if full[k] == "a" else full[k], 1)
            k += 1
        out.append(phone)
    return out


def _adapt_english(word: str, ipa: str, brazilian: bool) -> str:
    """Put an ``ɹ`` back after each vowel slot whose spelling has a coda ``r``,
    and for pt-BR apply the spelling-aware vowel adaptations.

    The slots come from the lattice of *word*. When the best lattice path
    differs from *ipa* (a lexicon entry or a rescorer chose another reading),
    there is no alignment: no ``r`` is restored and the pt-BR vowels take the
    letter-blind reading (/ə/ → /e/), except a final <a>. A centring diphthong (``ɛə``) loses its
    ``ə`` offglide, which is the non-rhotic reflex of the r.
    """
    lower = word.lower()
    slots = _contact_engine("en").ipa_lattice(word)
    phones = [min(slot.candidates, key=lambda c: c.cost).ipa if slot.candidates else ""
              for slot in slots]
    bare = ipa.replace("ˈ", "").replace("ˌ", "")
    if "".join(phones).replace("ˈ", "").replace("ˌ", "") != bare:
        # A double letter spells one phone (pizza ˈpɪzə): drop the repeat.
        phones = [p if not p or i == 0 or p != phones[i - 1] else ""
                  for i, p in enumerate(phones)]
        if "".join(phones).replace("ˈ", "").replace("ˌ", "") != bare:
            if not brazilian:
                return ipa
            if lower.endswith("a") and ipa.endswith("ə"):
                return _brazilian_vowels(ipa[:-1], "") + _brazilian_vowels("ə", "a")
            return _brazilian_vowels(ipa, "")
    phones = _full_vowels_from_lexicon(lower, slots, phones)
    out = []
    for slot, phone in zip(slots, phones):
        start, end = slot.span
        letters = lower[start:end]
        if ("ɹ" not in phone and phone.rstrip("ː")
                and any(lower[i] == "r" and _is_coda_r(lower, i) for i in range(start, end))):
            phone = (phone[:-1] if len(phone) > 1 and phone.endswith("ə") else phone) + "ɹ"
        if brazilian:
            # After the first vowel, a weak [ɪ] spelled <e> follows the letter:
            # Assis 2007, table p. 143, marketing /ˈmaR.ke.tɪN/. Before the
            # stress it is [i]: §4.3.5, design.
            weak_e = phone == "ɪ" and letters == "e" and any(map(_NUCLEUS.search, out))
            phone = "e" if weak_e else _brazilian_vowels(phone, letters)
        out.append(phone)
    return "".join(out)


#: Per-word Portuguese vowels of a nativised loan, from a dictionary respelling.
#: Each lect key lists the vowel nuclei of the nativised reading in order;
#: ``null`` keeps the computed vowel. Priberam does not label its respellings
#: by variety; they apply to pt-PT, like the coda-r citations above.
_LOANWORD_VOWEL_DATA = Path(__file__).parent / "data" / "loanword_vowels.json"
_PT_NUCLEUS = re.compile(r"[aeiouɐɛɔɨ]\u0303?")


@functools.lru_cache(maxsize=1)
def _loanword_vowels() -> Dict[str, dict]:
    return json.loads(_LOANWORD_VOWEL_DATA.read_text(encoding="utf-8"))


def _override_vowels(word: str, ipa: str, lect: str) -> str:
    """Put the dictionary vowels of *word* into its nativised *ipa*. Nothing
    changes when the nucleus count differs from the entry."""
    entry = _loanword_vowels().get(word.lower(), {})
    vowels = next((v for k, v in entry.items() if k != "source" and lect.startswith(k)), None)
    if vowels is None:
        return ipa
    nuclei = list(_PT_NUCLEUS.finditer(ipa))
    if len(nuclei) != len(vowels):
        return ipa
    for m, v in reversed(list(zip(nuclei, vowels))):
        if v is not None:
            ipa = ipa[:m.start()] + v + ipa[m.end():]
    return ipa


#: The accent of a decomposed final letter (e + U+0301) is not punctuation.
_EDGE_PUNCTUATION = re.compile(r"^[\W_]+|(?:(?![\u0300-\u036f])[\W_])+$")


def transcribe_contact(word: str, contact: str, lect: str = "pt-PT") -> str:
    """Transcribe a contact *word* and nativize it onto the Portuguese inventory
    of *lect*. Punctuation at the edges of *word* has no effect."""
    word = _EDGE_PUNCTUATION.sub("", word) or word
    ipa = _contact_engine(contact).transcribe(word)
    brazilian = lect.startswith("pt-BR")
    if contact == "en":
        ipa = _adapt_english(word, ipa, brazilian)
    if contact == "en" and brazilian:
        ipa = _ENGLISH_ONSET_R.sub(r"\g<1>" + _strong_r(lect), ipa)
        ipa = _ENGLISH_FINAL_THETA.sub("f", ipa)
    ipa = _nativize(ipa, english=(contact == "en"))
    return _override_vowels(word, ipa, lect) if contact == "en" else ipa


# ---------------------------------------------------------------------------
# Per-token routing.
# ---------------------------------------------------------------------------

def _classify(token: str, default_side: str) -> Optional[str]:
    """Route *token*: ``None`` for Portuguese, else the contact language.

    The curated loanword lexicon (:func:`is_known_loanword`) is checked first
    and, on a hit, forces ``"en"`` outright — it exists precisely to catch the
    common loans (``airbag``, ``mainframe``, ``kit``) that sit inside the
    Markov detector's conservative margin and would otherwise stay ``pt``.
    Otherwise prefers the char-Markov detector (:mod:`tugaphone.langdetect`),
    which returns the contact language directly; falls back to the
    orthographic heuristic when the detector's models are unavailable.
    """
    if is_known_loanword(token):
        return "en"
    detector = langdetect.get_detector()
    if detector is not None:
        lang, _ = detector.detect(token, default_side=default_side)
        return None if lang == "pt" else lang
    if not is_contact_word(token):
        return None
    lang = contact_language(token, default_side)
    return None if lang == "pt" else lang


def _is_contact(token: str) -> bool:
    """Whether *token* is contact-language material (lexicon, detector, else
    heuristic)."""
    if is_known_loanword(token):
        return True
    detector = langdetect.get_detector()
    if detector is not None:
        return detector.is_contact(token)
    return is_contact_word(token)


#: A token: a run of non-space characters in which a whole
#: ``<phoneme …>…</phoneme>`` element counts as one unit, spaces and all. The
#: element grammar is the one :func:`orthography2ipa.markup.parse_markup` reads.
_TOKEN = re.compile(
    r"""(?:<phoneme(?=[\s>])(?:[^>"']|"[^"]*"|'[^']*')*>.*?</phoneme\s*>|\S)+""",
    re.DOTALL | re.IGNORECASE)

_PHONEME_TAG = re.compile(r"<phoneme(?=[\s>])", re.IGNORECASE)

_PHONEME_ELEMENT = re.compile(
    r"""<phoneme(?=[\s>])(?:[^>"']|"[^"]*"|'[^']*')*>.*?</phoneme\s*>""",
    re.DOTALL | re.IGNORECASE)


#: A word as aportuguesador reads it: letters, joined by ``-`` or an apostrophe.
_WORD = re.compile(r"[^\W\d_]+(?:[-'\u2019][^\W\d_]+)*")


def _has_dictionary_reading(word: str, lect: str, lexicon: Container[str]) -> bool:
    word = word.lower()
    return word in lexicon or any(
        lect.startswith(k) for k in _loanword_vowels().get(word, ()) if k != "source")


#: A respelling that ends in a consonant letter plus ``e`` (``-que``, ``-gue``
#: included): the ``e`` reads as a final [ɨ].
_RESPELLED_FINAL_E = re.compile(r"(?:[^\W\d_aeiouáàâãéêíóôõúüy]|[qg]u)e$", re.IGNORECASE)
_SOURCE_VOWELS = "aeiouyáàâãéêíóôõúü"


def has_portuguese_entry(token: str, lexicon: Container[str]) -> bool:
    """Whether the Portuguese *lexicon* gives the reading of *token*. A word of
    :data:`loanword_vowels.json` takes the vowels that file cites instead."""
    word = _strip(token)
    return word in lexicon and word not in _loanword_vowels()


def _respell(text: str, lect: str, lexicon: Container[str],
             render: Callable[[str, str], str]) -> str:
    lang = foreign_respell_lang(lect)

    def segment(chunk: str) -> str:
        new = respell_text(chunk, lang)
        if new == chunk:
            return chunk
        old_words, new_words = _WORD.findall(chunk), iter(_WORD.findall(new))
        words = {w: next(new_words) for w in old_words}
        return _WORD.sub(
            lambda m: m.group() if _has_dictionary_reading(m.group(), lect, lexicon)
            else render(m.group(), words[m.group()]),
            chunk)

    out, pos = [], 0
    for m in _PHONEME_ELEMENT.finditer(text):
        out += [segment(text[pos:m.start()]), m.group()]
        pos = m.end()
    out.append(segment(text[pos:]))
    return "".join(out)


def respell_foreign(text: str, lect: str, lexicon: Container[str] = ()) -> str:
    """Replace each foreign word that aportuguesador respells with its
    Portuguese-letter pronunciation for *lect*. Case, punctuation, spacing and
    ``<phoneme>`` elements stay as they are. A word keeps its spelling when the
    lect's packaged *lexicon* holds it, or when :data:`loanword_vowels.json`
    holds dictionary vowels for it: both are readings of a dictionary entry."""
    return _respell(text, lect, lexicon, lambda old, new: new)


def final_vowel_dropped(word: str, respelling: str, lect: str) -> Optional[str]:
    """The phones of *respelling* without the final [ɨ], or ``None`` when the
    rule does not apply: *lect* is not European Portuguese, *word* ends in a
    vowel letter, or *respelling* does not end in consonant plus ``e``.

    The rule is tugaphone's own choice, matched to the optional final vowel of
    Infopédia (chip ˈʃip, blog ˈblɔɡ(ə)). Veloso 2005, p. 624, supports it: he
    describes the final [ɨ] of native words as deletable epenthesis. The phones
    change, not the letters, because removing the letter breaks digraphs:
    "blógue" would become "blógu"."""
    from tugaphone.lattice_core import engine
    if (not lect.startswith("pt-PT") or word[-1].lower() in _SOURCE_VOWELS
            or not _RESPELLED_FINAL_E.search(respelling)):
        return None
    ipa = engine(lect).transcribe(respelling)
    return ipa[:-1] if ipa.endswith("ɨ") else None


def respell_phones(text: str, lect: str, lexicon: Container[str] = ()) -> str:
    """Like :func:`respell_foreign`, but a word for which
    :func:`final_vowel_dropped` gives phones becomes a ``<phoneme>`` element."""
    def render(old: str, new: str) -> str:
        ipa = final_vowel_dropped(old, new, lect)
        return new if ipa is None else f'<phoneme ph="{ipa}">{new}</phoneme>'

    return _respell(text, lect, lexicon, render)


def respell_runs(runs: List[Tuple[Optional[str], str]], text: str, lect: str,
                 lexicon: Container[str] = ()) -> List[Tuple[Optional[str], str]]:
    """Turn each token of *runs* that has a respelling into a Portuguese token.

    *runs* is ``split_runs(text, ...)``. The respelling is Portuguese, so the
    token leaves the contact lattice whatever its route.
    """
    respelled = _TOKEN.findall(respell_phones(text, lect, lexicon))
    return [(lang, token) if new == token else (None, new)
            for (lang, token), new in zip(runs, respelled, strict=True)]


def split_runs(text: str, contact: str, default_side: str = "en",
               lect: str = "pt-PT") -> List[Tuple[Optional[str], str]]:
    """Split *text* into ``(contact_lang, token)`` pairs by the word decision.

    ``contact_lang`` is ``None`` for a Portuguese token, or the contact language
    (``"es"`` / ``"fr"`` / ``"en"``) to route the token through. For
    ``contact == "auto"`` each token is classified individually; for a forced
    ``"es"`` / ``"fr"`` / ``"en"`` every detected contact token routes through
    that language. ``contact == "none"`` marks every token as Portuguese.
    *lect* decides which abbreviations only Portuguese reads.

    A ``<phoneme ph="…">…</phoneme>`` element is one token, and it is always
    Portuguese: the Portuguese engine reads its markup, so the forced word is
    never language-detected. Malformed markup raises the
    :class:`orthography2ipa.markup.MarkupError` that the engine raises for the
    same text.

    An abbreviation that only Portuguese reads in its context
    (:func:`tugaphone.text_normalization.stays_portuguese`: "Dr.", "Av.",
    "Cap." and its number) stays Portuguese, so the normalizer expands it and
    the words next to it keep it as context ("Cap. XII" reads "capítulo
    doze").
    """
    def route(token: str) -> Optional[str]:
        if _PHONEME_TAG.search(token):
            return None
        if contact == "auto":
            return _classify(token, default_side)
        return contact if _is_contact(token) else None

    def is_foreign(token: str) -> bool:
        return route(token) is not None

    parse_markup(text)
    tokens = _TOKEN.findall(text)
    if contact == "none":
        return [(None, token) for token in tokens]
    return [(None if stays_portuguese(tokens, i, is_foreign, lect) else route(token), token)
            for i, token in enumerate(tokens)]
