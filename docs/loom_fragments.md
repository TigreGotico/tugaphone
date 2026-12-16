# Loom fragments
<!-- agent-hint
covers: the build command of the loom respell fragments, what a row holds, the order of the steps that a row composes, and the host hooks that stay
source: scripts/build_loom_fragments.py, tugaphone/lattice_core.py, tests/test_loom_fragments.py
generated: no
verify: test -f scripts/build_loom_fragments.py && test -f tests/test_loom_fragments.py
see: architecture.md, homographs.md, development.md
-->

A loom bundle runs the orthography2ipa IR and carries no Python. The IR therefore cannot call the steps that `phonemize` runs before the engine. `scripts/build_loom_fragments.py` writes the data of those steps as an orthography2ipa fragment, one file for each lect. A fragment never changes `phonemize`.

## Build

```bash
.venv/bin/python scripts/build_loom_fragments.py --out build/fragments --lects pt-PT,pt-BR
```

The build needs the `loom` extra (`uv pip install --prerelease=allow "tugaphone[loom]"`), because the export of the lexicon as the IR `words` table starts at orthography2ipa 10.1.0a1.

The command writes `<lect>.json` in the output directory and prints, for each lect, the candidate words that went in and the rows that came out. `--lects` defaults to `pt-PT,pt-BR`. A fragment applies to its own lect code only, so a sub-regional lect needs its own file. The repository holds no generated fragment. Each build reads the installed `aportuguesador`, `desacordo_ortografico`, `bifonia` and `o2i-lexicons`.

Pass the files to the export of orthography2ipa:

```bash
python -m orthography2ipa.export_to_loom --langs pt-PT,pt-BR \
  --fragment build/fragments/pt-PT.json --fragment build/fragments/pt-BR.json --out tugaphone.gguf
```

## The respell rows

A fragment holds `respell.words`, an exact lookup from a lowercase word to the spelling that the rules read. One row gives the same spelling as the three steps of `phonemize`, in their order:

1. The foreign respelling of `aportuguesador`. A word that the packaged lexicon or `data/loanword_vowels.json` already reads keeps its spelling, as it does in `phonemize`.
   A loanword that loses its final [ɨ] (see the respelling section of `codeswitch.md`) cannot be a spelling row. The fragment holds its phones in the `words` table instead, and the word has no `respell` row.
2. The spelling step of `desacordo_ortografico`. For the Brazilian lects it includes the step that turns ideia into idéia.
3. The bifonia marks that do not depend on the context.

The build runs the functions of tugaphone on candidate words. It does not copy their rules. The candidates are the words of the spelling tables of `desacordo_ortografico`, the keys of `aportuguesador` with their plurals, the keys of the packaged lexicon and the words of the bifonia tables. A word whose spelling does not change gets no row. A key or a value that is not one lowercase word of letters gets no row.

The bifonia rows hold the words that `add_extra_diacritics` marks the same way in every sense and every sentence frame. The build checks the tables of bifonia, then 26 frames, capitalised and not. A word that the lexicon holds gets no mark row, because the lexicon looks a word up by its unmarked spelling.

## Words with a hyphen

The IR tokenizer splits a word at the hyphen. The word há-de reaches the respell step as há and de, so no `words` row can hold it. The Brazilian result há de has the same two words, and the IR reads it as `phonemize` does. A hyphen rule that joins two words into one (manda-chuva to mandachuva) cannot work in the IR. The fragment lists it in `unsupported`.

## The host hooks that remain

| Hook | Holds | Reason |
|---|---|---|
| `expand` | `normalize_text`: numbers, dates, times, money, measures, abbreviations, acronyms | The reading of a number depends on its neighbours |
| `mark` | The bifonia senses that depend on the sentence | The mark depends on the context |

Call the export with the engine of tugaphone and with `allow_host_hooks=True`. The file then lists both hooks in `loom.phonemizer.dropped_host_hooks`:

```bash
python - <<'PY'
import json
import tugaphone
from orthography2ipa import G2P
from orthography2ipa.export_to_loom import export_to_loom

fragment = json.load(open("build/fragments/pt-PT.json", encoding="utf-8"))
engine = G2P("pt-PT", pipeline=tugaphone.pipeline("pt-PT"))
export_to_loom(["pt-PT"], "tugaphone-pt-PT.gguf", fragments=[fragment],
               engines=[engine], allow_host_hooks=True)
PY
```

The foreign respelling is not a hook of the engine. `phonemize` calls it before the engine, and the fragment replaces it. The words that the fragment does not hold keep the spelling that they have in the text.

## Where the fragment differs from phonemize

The IR runs the respell step on each word, after the mark stage. Two classes of word differ when the host runs no hook:

- A word that `expand` rewrites, for example the acronym AVC.
- A word that the spelling step turns into a bifonia homograph. `phonemize` marks the spelled word. The host mark stage sees the unspelled word. Example: appello becomes apelo, which reads with a closed vowel after the mark.

With both hooks the IR gives the output of `phonemize` for every one of these words. `tests/test_loom_fragments.py` compares the IR with `phonemize` on the gold words of pt-PT and pt-BR and on every key of the maps, and it checks that the two hooks close each difference.

---
[← Development](development.md) · [Home](index.md) · [Benchmarking →](benchmarking.md)
