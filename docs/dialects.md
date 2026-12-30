# Dialects
<!-- agent-hint
covers: which lect codes exist, how aliases resolve and which lexicon each lect takes
source: tugaphone/registry.py, orthography2ipa.available_codes
generated: no
verify: .venv/bin/python scripts/check_docs_examples.py docs/dialects.md
see: architecture.md, accent_forcing.md
-->

A tugaphone dialect *is* an orthography2ipa lect spec. The dialect set is the
Portuguese-family lects orthography2ipa ships, each reachable by its BCP-47
code. Select one through the `lang` argument to `phonemize_sentence`, `lang`
changes the phonology, not just the spelling.

tugaphone covers Portuguese lects only. No other leader language (es-CO, fr-FR,
it-IT, de-DE, nl-NL, da-DK, kab, hi-IN, bn-IN, mwr) is in scope;
[orthography2ipa](https://github.com/TigreGotico/orthography2ipa) covers them.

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

## The lect codes

`tugaphone.list_dialects()` returns every reachable code. It reads them from
`orthography2ipa.available_codes()` at import time, so the set follows the
installed orthography2ipa. The lists below group the codes it returns.

### National standards

| Code | Variety |
|------|---------|
| `pt-PT` | European Portuguese, heavy vowel reduction, post-alveolar fricatives, uvular /ʁ/ |
| `pt-BR` | Brazilian Portuguese, fuller vowels, /t d/ palatalisation, l-vocalisation |
| `pt-AO` | Angolan Portuguese, moderate reduction, in contact with Bantu languages (Undolo 2014; Chavagne 2005, cited in the orthography2ipa spec notes) |
| `pt-MZ` | Mozambican Portuguese: weaker unstressed vowel reduction than European (`cidade` siˈdade), alveolar trill /r/ (Gonçalves 2010; Nhatuve 2019, cited in the orthography2ipa spec notes) |
| `pt-TL` | Timorese Portuguese, the acrolectal norm, in contact with Tetum, alveolar trill /r/ (Albuquerque 2010, cited in the orthography2ipa spec notes) |

The same sentence reads differently in each standard:

```python
from tugaphone import TugaPhonemizer

ph = TugaPhonemizer()
for code in ["pt-PT", "pt-BR", "pt-AO", "pt-MZ", "pt-TL"]:
    print(code, "→", ph.phonemize_sentence("Choveu muito ontem.", code))
# pt-PT → ʃuˈvew ˈmũj̃tu ˈõtɐ̃j̃
# pt-BR → ʃoˈvew ˈmũj̃tu ˈõtẽj̃
# pt-AO → ʃoˈvew ˈmũj̃tʊ ˈõtẽj̃
# pt-MZ → ʃoˈvew ˈmũj̃tu ˈõtẽ
# pt-TL → ʃoˈvew ˈmũj̃to ˈõtẽj̃
```

### European sub-regional varieties

`pt-PT-x-porto`, `pt-PT-x-braga`, `pt-PT-x-minho`, `pt-PT-x-viana`,
`pt-PT-x-alfena`, `pt-PT-x-tras-os-montes`, `pt-PT-x-aveiro`, `pt-PT-x-beira`,
`pt-PT-x-coimbra`, `pt-PT-x-alentejo`, `pt-PT-x-algarve`, `pt-PT-x-madeira`,
`pt-PT-x-acores`, `pt-PT-x-sao-miguel`, `pt-PT-x-terceira`, `pt-PT-x-lisbon`.

Each spec's `allophone_rules` and `sandhi_rules` encode the variety's phonology
directly:

```python
# Porto: rising diphthongs, betacism /v/ → [b]
print(ph.phonemize_sentence("A bola é do Porto.", "pt-PT-x-porto"))
# ɐ ˈbwɔlɐ ˈjɛ du ˈpwoɾtu
print(ph.phonemize_sentence("O vinho é muito bom.", "pt-PT-x-porto"))
# u ˈbiɲu ˈjɛ ˈmũj̃tu ˈbõ

# Trás-os-Montes: <ch> → [tʃ], betacism
print(ph.phonemize_sentence("A chave.", "pt-PT-x-tras-os-montes"))
# ɐ ˈtʃabɨ

# Madeira: intervocalic /l/ after /i/ → [ʎ]
print(ph.phonemize_sentence("A vila é bonita.", "pt-PT-x-madeira"))
# ɐ ˈviʎɐ ˈɛ buˈnitɐ
```

### Brazilian sub-regional varieties

`pt-BR-x-sp`, `pt-BR-x-rj`, `pt-BR-x-mg`, `pt-BR-x-pr`, `pt-BR-x-sul`,
`pt-BR-x-caipira`, `pt-BR-x-fluminen`, `pt-BR-x-bahia`, `pt-BR-x-recife`,
`pt-BR-x-ce`, `pt-BR-x-norte`, `pt-BR-x-cuiaba`, `pt-BR-x-floripa`,
`pt-BR-x-paraiba`.

```python
print(ph.phonemize_sentence("noite", "pt-BR"))       # ˈnojt͡ʃi
print(ph.phonemize_sentence("noite", "pt-BR-x-recife"))  # ˈnojti
```

`pt-BR-x-paraiba` reads Paraíba as the VALPB studies describe João Pessoa.
It shares the stops before [i] with Recife. Its coda /S/ is alveolar, and it
is palatal only before /t d/ (Hora, Henrique & Amorim 2018: 283-284):

```python
print(ph.phonemize_sentence("A casca do texto.", "pt-BR-x-recife"))   # ɐ ˈkaʃkɐ du ˈteʃtu
print(ph.phonemize_sentence("A casca do texto.", "pt-BR-x-paraiba"))  # ɐ ˈkaskɐ du ˈteʃtu
```

### African, Asian and other lects

`pt-CV` (Cape Verde), `pt-GW` (Guinea-Bissau), `pt-ST` (São Tomé and Príncipe),
`pt-MO` (Macau) and `pt-UY` (Uruguay).

Barranquenho, Old Portuguese and Galician-Portuguese are not tugaphone lects.
Each has its own orthography, so the modern Portuguese text stages do not apply.
orthography2ipa keeps all three specs. For Barranquenho, use
`orthography2ipa.G2P("ext-PT-x-barranco")`.

## Legacy aliases

Legacy tugaphone accent codes resolve to their orthography2ipa equivalents.
Resolution is case-insensitive, an unresolved private-use subtag falls back to
its parent tag, and any unrecognised code falls back to `pt-PT`. Both fallbacks
warn. A code that
orthography2ipa renamed also resolves, through the old key orthography2ipa
keeps as an alias.

| Alias | Resolves to |
|-------|-------------|
| `pt` | `pt-PT` |
| `pt-PT-x-lisboa` | `pt-PT-x-lisbon` |
| `pt-PT-x-azores` | `pt-PT-x-acores` |
| `pt-PT-x-acores-flores`, `pt-PT-x-acores-corvo`, `pt-PT-x-acores-santa-maria` | `pt-PT-x-acores` |
| `pt-PT-x-acores-terceira`, `-faial`, `-pico`, `-sao-jorge`, `-graciosa` | `pt-PT-x-terceira` |
| `pt-PT-x-acores-sao-miguel` | `pt-PT-x-sao-miguel` |
| `pt-PT-x-north`, `pt-PT-x-norte`, `pt-PT-x-fafe` | `pt-PT-x-minho` |
| `pt-PT-x-famalicao` | `pt-PT-x-viana` |
| `pt-PT-x-transmontano`, `pt-PT-x-trasosmontes` | `pt-PT-x-tras-os-montes` |
| `pt-PT-x-central` | `pt-PT-x-coimbra` |
| `pt-BR-x-sao-paulo` | `pt-BR-x-sp` |
| `pt-BR-x-rio-janeiro`, `pt-BR-x-rio` | `pt-BR-x-rj` |
| `pt-BR-x-fluminense` | `pt-BR-x-fluminen` |
| `pt-BR-x-pb` | `pt-BR-x-paraiba` |

```python
from tugaphone import resolve_lect

resolve_lect("pt-PT-x-lisboa")     # 'pt-PT-x-lisbon'
resolve_lect("pt-BR-x-sao-paulo")  # 'pt-BR-x-sp'
resolve_lect("pt")                 # 'pt-PT'
```

`is_supported` answers whether a code names a lect, itself or through an alias.
A code that `resolve_lect` answers only by a fallback returns `False`:

```python
from tugaphone import is_supported

is_supported("pt-PT-x-azores")      # True
is_supported("pt-PT-x-unknown")     # False
is_supported("ext-PT-x-barranco")   # False
```

## Lexicon vs pure lattice

Every lect takes a lexicon from `o2i-lexicons`, with its exceptions and its
patches. For a covered word the lexicon gives the pronunciation, and the lattice
reads every other word.

A regional lect inherits the lexicon of its national lect when its spec names one
as `lexicon_base`. Its own entries win. They hold the words that are
known to have other sounds in the lect. A lect whose sounds differ from the national norm in
many words, such as `pt-PT-x-porto` or `pt-BR-x-rj`, inherits nothing and has
only its own entries.
See [architecture.md](architecture.md#2-lexicon) for the layer boundary.

## Where next

- [architecture.md](architecture.md), the pipeline and the caller-owned layers
- [homographs.md](homographs.md), meaning-based disambiguation
- [numbers.md](numbers.md), number normalization
- [api.md](api.md), full class reference

---
[← Architecture](architecture.md) · [Home](index.md) · [Accent forcing →](accent_forcing.md)
