# Code-switch handling
<!-- agent-hint
covers: how the contact parameter detects, routes and nativizes English, Spanish and French words
source: tugaphone/codeswitch.py, tugaphone/registry.py, tugaphone/langdetect.py, tugaphone/data/loanwords.json
generated: no
verify: .venv/bin/python scripts/check_docs_examples.py docs/codeswitch.md
see: api.md, numbers.md
-->

Real Portuguese text is bilingual, and in the modern register trilingual. The
Brazilian tech/media register embeds **English** heavily (`download`, `app`,
`site`, `feedback`, `streaming`, product and band names), European and African
writing embeds English loans too, and on the Uruguayan border (`pt-UY`,
*portunhol*) Portuguese embeds **Spanish**, quoted French fragments turn up
throughout. tugaphone can detect that material at the word level, transcribe it
through the orthography2ipa `es-ES`/`fr-FR`/`en-GB` lattice, and **nativize** the
result onto the target Portuguese lect's phoneme inventory.

## Opt-in: the `contact` parameter

Code-switching is **off by default**. Portuguese, Spanish and French share the
Romance character-shape so tightly that unattended statistical routing misroutes
some common native words (`noite`, `carne`), so the default reproduces the
engine-only output exactly and code-switching is opt-in.

| value | behaviour |
|-------|-----------|
| `"none"` (default) | disable switching, transcribe everything as Portuguese, output unchanged by this feature |
| `"auto"` | detect contact words, classify each among es/fr/en, route unclassified words to the dialect's side |
| `"es"` / `"fr"` / `"en"` | force that contact lattice for detected words |

Without a `contact` argument, the engine uses `contact="none"`:

```python
from tugaphone import TugaPhonemizer

ph = TugaPhonemizer()
ph.phonemize_sentence("fiz o download do app", "pt-BR")
# 'ˈfiz u dawnˈlowd͡ʒi du ˈɛpi'

# English words with no Portuguese entry, routed to the English lattice
ph.phonemize_sentence("Comprei um mainframe novo.", "pt-PT", contact="auto")
# 'kõˈpɾej ˈũ mejnfɾejm ˈnovu'

# Spanish words in pt-UY
ph.phonemize_sentence("fui ao ayuntamiento", "pt-UY", contact="auto")
# 'ˈfuj au aʒuntamjento'
```

The dialect's default side comes from `tugaphone.registry.default_contact`:
English for every lect except the Uruguayan border lect `pt-UY`, which defaults
to Spanish.

A word forced with the SSML `<phoneme ph="…">…</phoneme>` element of
orthography2ipa stays Portuguese in every contact mode. The router keeps the
element as one token and never sends it to a contact lattice, so the forced IPA
comes out as written.

Malformed markup raises the same `MarkupError` as it does with
`contact="none"`.

A word that touches an element with no space, as in
`download<phoneme ph="…">jogo</phoneme>`, is part of the element token and
reads as Portuguese, as with `contact="none"`. The abbreviation check does not
see the text inside an element, so in `Cap. <phoneme ph="…">XII</phoneme>` the
word `Cap.` goes to the contact side.

## Total nativization

Following arbtok's principle, *never drop a segment, always project it*, every
foreign phone maps to its nearest Portuguese phone rather than being deleted.
Because Portuguese already has `/v z ʃ ʒ ʁ/`, the palatals `/ɲ ʎ/`, the glides
`/w j/` and a full set of **nasal vowels**, the projections are far gentler than
the Basque frontend's: most contact phones are already Portuguese phones and pass
through unchanged. Only the genuinely non-Portuguese segments move.

Where the phonological-adaptation literature on Portuguese anglicisms and
borrowings documents a substitution it is followed, where it is silent the
mapping is stated as a **convention**. Stress and length marks are stripped, the
nasal tilde is kept, so a French nasal vowel projects onto a Portuguese nasal
vowel rather than being denasalised.

### English → Portuguese

| English | → Portuguese | rationale / convention |
|---------|--------------|------------------------|
| θ | t | TH-stopping, Portuguese lacks `/θ/`, adapted as a stop |
| ð | d | voiced TH-stopping |
| ɹ ɻ | ɾ | English approximant rhotic → Portuguese tap |
| ŋ | n | `/ŋ/` is not phonemic in Portuguese |
| ɫ (dark l) | l | Portuguese has a single `/l/` |
| ʍ | w | `/w/` is a native Portuguese glide, kept |
| æ ʌ | a | low/central → `/a/` |
| ɒ | ɔ | → `/ɔ/` (Portuguese has open-o) |
| ɪ | i · ʊ → u | five-/seven-vowel collapse |
| ɜ ɝ ə | ɛ · ɐ | reduced/rhotacised central vowels |
| eɪ aɪ ɔɪ | ej aj ɔj | diphthongs preserved on Portuguese vowels+glide |
| aʊ oʊ əʊ | aw ow ow | |
| v z ʃ ʒ dʒ tʃ j w | *(kept)* | already Portuguese phones, no substitution |

### Spanish/French (Romance) → Portuguese

| source | → Portuguese | rationale / convention |
|--------|--------------|------------------------|
| θ | s | Castilian interdental → seseo `/s/` |
| β ð ɣ | b d ɡ | Spanish approximants → their stops |
| ʝ / ɟʝ | ʒ / dʒ | Spanish yeísmo → Portuguese `/ʒ dʒ/` (convention) |
| x | ʁ | Spanish jota / velar fricative → Portuguese uvular |
| r ʀ | ʁ | trills → Portuguese `/ʁ/` (the tap `/ɾ/` is kept) |
| y | i | French `/y/` → `/i/` |
| ø œ | e ɛ | French rounded front vowels |
| ɑ̃ ɛ̃ ɔ̃ œ̃ | ɐ̃ ẽ õ ẽ | French nasal vowels → **Portuguese nasal vowels** |
| ʁ ʃ ʒ z v | *(kept)* | already Portuguese phones |

## The statistical detector (used by `auto`/`es`/`fr`/`en`)

The orthographic heuristic below can only flag a word that carries a non-native
letter (`k w y ñ`, a French accent) or a known function word, it misses the
loans and internationalisms spelled with Portuguese-legal letters (`site`,
`feedback`, `general`) and cannot tell Spanish embedding from French. tugaphone
therefore ships a small statistical detector: four **character-level Markov
models**, one each for Portuguese, Spanish, French and English, trained on
Wikipedia and stored gzip-compressed under `tugaphone/data/langdetect/` (about
35 to 43 KB each, about 158 KB for all four). A word is scored under all four models and
the lowest-perplexity model wins. The detector is scored by
[`markovonnx`](https://github.com/TigreGotico/markovonnx), it is an optional
dependency (`uv pip install --prerelease=allow "tugaphone[langdetect]"`). Without it, the code falls back
to the orthographic heuristic, the routing behind `contact="auto"`/`"es"`/`"fr"`/`"en"`
is unchanged, so there is no API break.

The Spanish, French and English models are the same shape and Wikipedia pipeline
as the ones the Basque frontend (euskaphone) ships, so the family could share one
`markovonnx` model set, tugaphone retrains its own for a self-contained bundle
with Portuguese as the fourth in-language model. `scripts/train_langdetect.py`
reproduces them.

### Threshold policy: in-language default (null beats wrong)

Portuguese is the surrounding language, so it is the default. A word is routed
**out** of Portuguese only when a foreign model beats the Portuguese model by at
least a fixed margin (`DEFAULT_MARGIN = 0.5` nats-per-character of
log-perplexity). This margin is set well above the Basque frontend's `0.25`
because the Romance overlap is far tighter than Basque-vs-Romance, a small
margin misroutes common native words. Below the margin the word stays `pt`. Two
extra guards keep the default honest:

* a **keep-list of high-frequency Portuguese wordforms** (`PORTUGUESE_KEEP`:
  `de`, `que`, `com`, `não`, `olá`, the finite forms of the common irregular
  verbs, …) is always kept Portuguese. Encyclopedic training text
  underrepresents conversational grammar, and these shared-Romance function words
  are exactly the ones a Spanish or French model also fits. The orthographic
  fallback consults the same list before its own contact stopword lists, so the
  invariant holds whether or not `markovonnx` is installed, and a token that is a
  Portuguese wordform stays Portuguese even when a contact stopword list also
  lists it (`por` is Spanish, `mais` is French). Lookup ignores lost diacritics,
  so the unaccented spellings speakers actually type (`mae`, `nao`, `voce`)
  reach the accented entry.
* an empty or all-punctuation token is Portuguese by default.
* an abbreviation that the normalizer expands in its context is Portuguese
  in every contact mode, with two limits. A reference marker (`cap.`, `art.`,
  `fig.`, `pág.`, `págs.`, `séc.`, `tel.`, in either case) counts only before
  its number, and its number then stays with it ("Cap. X"), because "street
  art." and "um cap." are English words with a sentence period. A single
  `I`, `V` or `X` is also the English pronoun or a letter, so it counts as
  the number only when the classifier routes neither the word before the
  marker nor the two words after the numeral out of Portuguese. A word
  before the marker that ends a sentence does not count, and punctuation
  after the numeral or the next word ends the window. "No Cap. I do livro"
  and "Gibbon 1985, cap. I, p. 36." keep it, and "He lost his cap. I found
  it." does not. `R.` never
  counts, because it is also an initial ("George R. R. Martin"). Routing
  splits the text into words before the normalizer runs, so a routed
  abbreviation would reach the contact lattice unexpanded, and a Roman
  numeral after it would lose its noun: `Cap. XII` reads "capítulo doze".
  Every other token goes to the classifier.

A `default_side` tie-break routes a genuinely ambiguous embed (two foreign models
within a margin of each other) to the dialect's expected contact language.

`get_detector()` returns `None` when `markovonnx` or its models are unavailable.

```python
from tugaphone.langdetect import get_detector
d = get_detector()
print(d.detect("download")[0])
# en
print(d.detect("que"))
# ('pt', {})
print(d.detect("radio")[0])
# pt
d.is_contact("ayuntamiento")       # True
```

The detector routes "download" to English, so tugaphone nativizes it. "que" is a native grammar word, so it stays Portuguese and carries no scores. "radio" falls inside the margin band, so it stays Portuguese.

### How the models measure up

The models are character n-gram chains of **order 2** (evaluated against order 3, order 2 both classifies better on this word-level task and is smaller). Training
text is one Wikipedia shard per language (~3 M characters each), normalized to
NFC, lower-cased and stripped to alphabetic words wrapped with word-boundary
sentinels.

On a held-out set of 800 words per language (Wikipedia articles disjoint from
training, each word absent from that language's training vocabulary), the
Portuguese-vs-contact routing decision compares as follows
(`scripts/eval_langdetect.py`):

| detector | precision | recall | F1 | accuracy |
|----------|-----------|--------|----|----------|
| char-Markov (order 2, margin 0.4) | 0.907 | 0.590 | 0.715 | 0.647 |
| char-Markov (order 2, margin 0.5, **default**) | 0.915 | 0.517 | 0.661 | 0.602 |
| char-Markov (order 2, margin 0.6) | 0.916 | 0.452 | 0.605 | 0.558 |
| orthographic heuristic | 0.960 | 0.247 | 0.393 | 0.427 |

The Markov detector roughly **doubles** the heuristic's recall and F1 (0.52 vs
0.25 recall, 0.66 vs 0.39 F1 at the default margin), it catches the
Portuguese-legal-letter loans the heuristic is blind to, at a modest precision
cost (0.92 vs 0.96). This held-out set is deliberately harsh: the Spanish/French/
Portuguese Romance overlap caps achievable recall, since many contact words
genuinely share Portuguese's character statistics. Where a contact word does slip
through as Portuguese, **total nativization** would have projected it onto the
same inventory anyway, so the failure is contained.

## Foreign words with a cited respelling

Before the contact path runs, tugaphone looks up each word in
[aportuguesador](https://pypi.org/project/aportuguesador/). The package holds
Portuguese-letter pronunciation respellings of foreign words, each copied from
a dictionary entry (Priberam). A word with a respelling reads as that Portuguese
spelling, through the Portuguese lattice of the current lect. The lookup runs
under every `contact` value, because a respelling is a Portuguese pronunciation.

```python
ph.phonemize_sentence("o scanner novo", "pt-PT")
# 'u ˈskɐnɛɾ ˈnovu'
ph.phonemize_sentence("o scânèr novo", "pt-PT")
# 'u ˈskɐnɛɾ ˈnovu'
```

The lookup ignores case and keeps the punctuation of the sentence. A word with
no entry is unchanged. A `<phoneme>` element is never respelled.

The lect selects the respelling language: the Brazilian lects and `pt-UY` read
the `pt-BR` respelling, and every other lect reads the `pt-PT` respelling.
aportuguesador holds `pt-PT` respellings only, so a Brazilian lect has no word
to respell.

In European Portuguese (`pt-PT` and its sub-regional lects), a word whose source
spelling ends in a consonant letter and whose respelling ends in a consonant
plus `e` loses the final [ɨ] of that `e`: `chip` reads `ˈʃip`, not `ˈʃipɨ`, and
`blog` reads `ˈblɔɡ`. This rule is a choice of tugaphone. It matches the
optional final vowel of Infopédia (`chip` ˈʃip, `blog` ˈblɔɡ(ə)). Veloso 2005
(*Revista da Faculdade de Letras do Porto, Línguas e Literaturas* XXII:
621-632, p. 624) supports it: he describes the final [ɨ] of native words as a
deletable epenthetic vowel. tugaphone removes the vowel from the phones of the
word, not the letter from the respelling, because the letter belongs to a
digraph in `-que` and `-gue`. A source word that ends in a vowel letter, such
as `site`, keeps its [ɨ]. The other lects, such as `pt-AO`, keep it too.

A word keeps its spelling when the packaged lexicon of the lect holds it, or
when `tugaphone/data/loanword_vowels.json` holds dictionary vowels for it. Both
are readings of a dictionary entry. With `contact="auto"`, a word of the
packaged lexicon also takes that reading instead of an English one: `software`
reads [sɔfˈtwɛɾ] in `pt-PT`. `contact="en"` forces the English reading. A word that is also a native Portuguese
word, such as `mister`, is unchanged.

## The curated loanword lexicon

Both the heuristic and the detector are deliberately conservative, so a common
tech/consumer loan with no non-native letter, no English digraph and an
only-marginally-English statistical fit stays Portuguese by design — the "null
beats wrong" policy above. `mainframe` is the clean example: no `k w y` letter, no
`th sh wh ck gh ph` digraph, not in the hand-picked stopword list, so on its
own the heuristic never flags it.

`tugaphone/data/loanwords.json` closes that gap with a curated list of common
English nouns Portuguese speakers pronounce with (an approximation of) their
English sound. A whole-word, case-insensitive hit routes the token onto the
`en` contact path exactly as if the heuristic or detector had flagged it — the
word is still transcribed through the ordinary `en-GB` lattice and nativized by
the English projection table above, not by a stored pronunciation.

```python
ph.phonemize_sentence("Comprei um mainframe novo.", "pt-PT", contact="auto")
# 'kõˈpɾej ˈũ mejnfɾejm ˈnovu'
ph.phonemize_sentence("Comprei um mainframe novo.", "pt-PT", contact="none")
# 'kõˈpɾej ˈũ maj̃ˈfɾɐmɨ ˈnovu'
```

With `contact="auto"`, "mainframe" is nativized and "comprei" and "novo" are untouched. With `contact="none"`, "mainframe" reads as Portuguese spelling.

The list is ported from [logus2k/tts_eu_pt](https://github.com/logus2k/tts_eu_pt)
(Antonio Cruz, Apache-2.0), which curated it to common nouns only — proper
nouns and acronyms excluded — and shipped each entry with an `en-GB` IPA
transcription generated offline with espeak. That upstream IPA ships alongside
the word list as documentation and test-gold material; it is raw English
phonology (`ə ɪ ɹ ɒ ʌ θ h ː`) and is never read at phonemization time.
Every one of the 774 upstream entries was checked against `tugalex`'s
Portuguese pronunciation dictionary; 17 words that are already a lusophonized
Portuguese loan there (`cover`, `face`, `for`, `gin`, `java`, `media`, `metal`,
`pixel`, `polo`, `remix`, `sugar`, `xerox`, ...) were dropped so the lexicon
never hijacks a word tugalex already owns, and about 130 proper nouns/brand
names/personal names the upstream curation missed (`aberdeen`, `batman`,
`google`, U.S. state and city names, ...) were dropped too. The remaining
entries ship in the file.

---
[← Homographs](homographs.md) · [Home](index.md) · [Numbers →](numbers.md)
