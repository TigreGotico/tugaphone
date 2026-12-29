# Architecture
<!-- agent-hint
covers: how tugaphone drives the orthography2ipa lattice and which stage each library owns
source: tugaphone/lattice_core.py
generated: no
verify: .venv/bin/python scripts/check_docs_examples.py docs/architecture.md
see: dialects.md, api.md, advanced.md
-->

tugaphone phonemizes Portuguese by driving the shared
[orthography2ipa](https://github.com/TigreGotico/orthography2ipa) candidate
lattice and layering on top only the stages orthography2ipa leaves to the
caller. A dialect *is* an orthography2ipa lect spec, so selecting a dialect is
selecting a lect.

## The lattice core

`TugaPhonemizer().phonemize_sentence(text, lang)` resolves `lang` to an
orthography2ipa lect code and drives
`orthography2ipa.G2P(lect, pipeline=Pipeline(lexicon=..., fragments=..., expand=..., mark=...)).transcribe(text)`.
The pipeline holds the lexicon of that lect. Every Portuguese-family lect ships
an engine spec whose grapheme table, `allophone_rules` and cross-word
`sandhi_rules` encode that variety's phonology. The dialect phenomena are
produced by the lattice itself, not by a post-hoc string-transform pass:

- northern **betacism** (`/v/` → `[b]`, *vinho* → `[ˈbiɲu]`),
- Porto **rising diphthongs** (*bola* → `[ˈbwɔlɐ]`, *é* → `[ˈjɛ]`),
- Transmontano `<ch>` → `[tʃ]` and the apico-alveolar `[s̺]`,
- Madeiran `/l/` → `[ʎ]`,
- Azorean and Alentejan stressed `/u/` → `[y]`,
- Brazilian `/t d/` palatalization before `[i]` and coda-`/l/` vocalization,
- coda-sibilant voicing **sandhi** across word boundaries,

and the rest of each lect's inventory, allophony and stress. There is no
string-edit layer applied after transcription.

## The caller-owned layers

tugaphone contributes the concerns orthography2ipa deliberately does not own,
wired through orthography2ipa's own extension points (see
`tugaphone/lattice_core.py`). The third stage below, syllabification, comes
from orthography2ipa itself:

### 1. Normalization / verbalization

The spelling step (`tugaphone.lattice_core.normalize_spelling`) rewrites old
spellings in the AO1990 spelling of the lect (*pharmacia* → *farmácia*). Then
orthographic rewrites (`tugaphone.text_normalization.normalize_text`:
abbreviations, acronyms, letter-digit codes, the multiplication sign), the
reading of numbers, dates, clock times, money, measures and Roman numerals by
text2spoken (`tugaphone.number_utils.normalize_numbers`) and sense-based
heterophonic-homograph marking (`bifonia.add_extra_diacritics`, e.g. *sede*
thirst `/ˈsedɨ/` vs seat `/ˈsɛdɨ/`) run in that order before the lattice sees the
text. The spelling step, the rewrites and the numbers are the `expand` field of the orthography2ipa
`Pipeline`, and the homograph marks are its `mark` field. Numbers are verbalized before homograph marking, so their spelled-out
words are available to it. All three are orthographic, pre-lattice
transformations.

### 2. Lexicon

Every lect takes its lexicon from
[`o2i-lexicons`](https://github.com/TigreGotico/o2i-lexicons), passed to the
engine as `Pipeline(lexicon=packaged_lexicon(lect, patches=True), fragments=packaged_fragments(lect))`.
The exceptions are the words whose reading the spelling cannot give, and the
patches are the words that a rule could reach and does not reach. A covered word
folds into the same override path as a spec `word_exceptions` entry. The
fragments hold the stress of stems. Outside Brazil and Uruguay they also hold
the sounds of stems and the first parts of compounds (*tele-* in
*teletrabalho*). The `pt-PT`
entries come from the Infopédia readings of the
[portuguese-unified pronunciation lexicon](https://huggingface.co/datasets/TigreGotico/portuguese-unified-pronunciation-lexicon),
and the `pt-BR` entries from the NILC Aeiouadô training file, Michaelis and
pt.wiktionary.

A regional lect inherits the lexicon of its national lect when its spec names one
as `lexicon_base`. Its own entries win. They hold the words that are
known to have other sounds in the lect. A lect whose sounds differ from the national norm in
many words, such as `pt-PT-x-porto` or `pt-BR-x-rj`, inherits nothing and has
only its own entries.

The engine reads a word in this order:

1. A lexicon entry for the word gives the finished reading.
2. For any other word, the rules of the lect give the sounds. The fragments give
   those rules the stress of stems, and outside Brazil and Uruguay also their
   sounds and the first parts of compounds.

The lexicon belongs to the engine, so a plain `G2P` in the same process stays on
the rules.

### 3. Syllabification

tugaphone does not own this stage. The engine uses the bundled splitter of
orthography2ipa, which reads the diphthongs and hiatus of the lect spec.

## What comes from where

| Concern | Owner |
|---------|-------|
| Base phonology (grapheme → phoneme inventory) | orthography2ipa lect spec |
| Dialect phenomena (betacism, rising diphthongs, palatalization, `/u/` fronting, …) | orthography2ipa lect spec (`allophone_rules`) |
| Cross-word sandhi (coda-sibilant voicing, …) | orthography2ipa lect spec (`sandhi_rules`) |
| Stress placement | orthography2ipa lect spec (stress rules) |
| Number, date and time reading | text2spoken, called by tugaphone (`number_utils`, via `Pipeline.expand`) |
| Sense-based homograph marking | tugaphone (`bifonia`, via `Pipeline.mark`) |
| The lexicon and the fragments of each lect | `o2i-lexicons`, passed by tugaphone through `Pipeline` |
| Syllabification | orthography2ipa (the bundled splitter) |

## Selecting a dialect

The accent is selected entirely by `lang`, there is no runtime accent argument.

```python
from tugaphone import TugaPhonemizer

ph = TugaPhonemizer()
for code in ["pt-PT", "pt-BR", "pt-AO", "pt-MZ", "pt-TL"]:
    print(code, "→", ph.phonemize_sentence("O gato dorme.", code))
# pt-PT → u ˈɡatu ˈdɔɾmɨ
# pt-BR → u ˈɡatu ˈdɔɾmi
# pt-AO → ʊ ˈɡatʊ ˈdɔʁmɨ
# pt-MZ → u ˈɡatu ˈdɔrme
# pt-TL → o ˈɡato ˈdɔrme
```

Every IPA sample in these docs is the output of the orthography2ipa lect specs
that tugaphone resolves at run time, so a spec change in orthography2ipa can
change a sample.

## Where next

- [dialects.md](dialects.md), the lect codes, aliases and lexicon overlay
- [api.md](api.md), the public surface
- [benchmarking.md](benchmarking.md), how accuracy is measured

---
[← Comparison](comparison.md) · [Home](index.md) · [Dialects →](dialects.md)
