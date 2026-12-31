# Benchmarking
<!-- agent-hint
covers: how tugaphone measures accuracy and which scripts run each benchmark
source: scripts/tts_gold_benchmark.py, scripts/pt_br_gold_benchmark.py, scripts/benchmark.py, scripts/check_benchmark_regression.py, scripts/per_summary.py
generated: no
verify: python scripts/per_summary.py --check || exit 1; for s in tts_gold_benchmark pt_br_gold_benchmark benchmark check_benchmark_regression per_summary; do test -f scripts/$s.py || exit 1; done; grep -oE -- '--[a-z][a-z-]+' docs/benchmarking.md | sort -u | while read f; do grep -q -- "$f" scripts/*.py || { echo "unknown flag $f"; exit 1; }; done
see: scoreboard.md, architecture.md
-->

tugaphone is measured against two golds, one per path. The
**phonemization pipeline**, a dialect selected by its lect code, driving the
orthography2ipa lattice, is scored sentence-level against orthography2ipa's TTS
gold. The same pipeline with its packaged lexicon emptied, **rules-only**, is
scored word-level against the unified pronunciation lexicon. Only pt-PT and
pt-BR have human gold there. The other six dialects score against Portal LUPo
machine output, so their number is agreement with a machine reference, not an
error rate. Those numbers are in [scoreboard.md](scoreboard.md).

## Pipeline: the TTS-gold harness

The reference for the phonemization pipeline is orthography2ipa's sentence-level
TTS gold, one gold set per Portuguese lect (`data/gold/portuguese_tts/<lect>.tsv`
in orthography2ipa), authored in the broad IPA tradition the lect specs are
written to. `scripts/tts_gold_benchmark.py` scores it end to end, reusing
orthography2ipa's own character-level PER and IPA normalization:

The PER and normalization code is in orthography2ipa's source tree, not in its
wheel. Install orthography2ipa editable, or set `O2I_ROOT` to an orthography2ipa
checkout:

```bash
export O2I_ROOT=~/src/orthography2ipa
python scripts/tts_gold_benchmark.py            # every pt-family lect
python scripts/tts_gold_benchmark.py pt-PT pt-BR
```

The default lect set is the intersection of orthography2ipa's Portuguese TTS gold
with tugaphone's canonical dialects (`list_dialects()`), the Portuguese family.
A lect with no gold set is not scored. orthography2ipa
also ships gold for the Astur-Leonese lects of Portugal (Mirandese `mwl`, the
`ast-PT` border varieties), which dedicated downstream phonemizers own, those are
out of tugaphone's scope and are excluded rather than scored through the pt-PT
fallback.

The script prints one PER per lect and the mean. The scores split by path:

- The European, African and Asian lects match the gold almost exactly,
  because the lect spec and the gold share one convention.
- Every lect takes its `o2i-lexicons` lexicon.
- The Brazilian sub-regional lects carry a residual.

Read the number as agreement with the spec tradition, not as absolute
correctness.

## Pipeline: the Brazilian word sources

`scripts/pt_br_gold_benchmark.py` scores the pipeline word by word against four
Brazilian Portuguese sources. No source is a gold for every feature, so each
row prints the tier of its source, and each source scores only what it can show.

| Source | Tier | What it scores |
| --- | --- | --- |
| NILC Aeiouadô training file (São Paulo) | human-revised by one research team, not independently verified | PER, stress position, stressed e/o quality |
| Michaelis | broad notation, editor-made, method unstated, some stress marks misplaced and some readings of another word | Stress position and stressed e/o quality, never allophones |
| Aeiouadô published lexicon | machine-generated | A comparison row on a fixed sample, never a gold target |
| ALiB per-informant forms | expert-human, narrow | Only the coda /S/ of six words, by city, against the regional spec |

The script reads the source files from paths on the command line, because the
sources do not ship with tugaphone. Each source is optional:

```bash
O2I_ROOT=/path/to/orthography2ipa python scripts/pt_br_gold_benchmark.py \
    --nilc unitex_sample_transcribed.txt --aeiouado aeiouado-ipa-01.csv \
    --michaelis entries.jsonl --alib-capitals alib-capitals-coda-s.tsv \
    --alib-bahia alib-bahia-coda-s.tsv --lects pt-BR pt-BR-x-sp
```

This script folds the notation of a source into the spec's symbols: [ɪ ʊ ə] and the
fricative rhotics. It folds nothing else, so a `pt-BR-x-sp` row pays for the tap
and the dropped infinitive ⟨r⟩ that the spec writes and the NILC file does not.

The stress measure aligns the two readings sound by sound, and the stress agrees
when a cheapest alignment pairs the two stressed vowels. So notation does not
count as a stress miss: a glide against a hiatus after the stress (vácuo), the
epenthetic [i] (pacto) and a dropped infinitive ⟨r⟩ leave the comparison equal,
and saída [saˈidɐ] against [ˈsajdɐ] stays a miss. The script prints the words in,
the words compared and the misses for each row. `--stress-misses` writes each
miss to a file, because a miss may be a defect of the source. Some Michaelis
entries place the stress mark on the wrong vowel or print the reading of another
word, so a Michaelis miss is a lead to read, not a rules error by itself.

The `pt-BR` lexicon takes its readings from the NILC file, and its build uses
Michaelis as one second source, so a lexicon word would score a source against
itself. The script leaves the words of the lect's lexicon out of each row, so
every row measures the rules.

An ALiB row gives the share of the city's forms with a palatal coda, and the
share with the class that the spec gives. A city with no regional spec scores
against `pt-BR`.

## Rules-only baseline

The sections below measure the phonemization pipeline with its packaged lexicon
emptied against the unified pronunciation lexicon. A benchmark code that
is not a tugaphone lect goes through `resolve_lect` (`pt-BR-x-sao-paulo` is
`pt-BR-x-sp`, `pt-BR-x-rio-janeiro` is `pt-BR-x-rj`).

## Reference source

[TigreGotico/portuguese-unified-pronunciation-lexicon](https://huggingface.co/datasets/TigreGotico/portuguese-unified-pronunciation-lexicon)
(CC BY-SA 4.0) merges three sources into one convention-normalized
dataset: Infopédia (Porto Editora dictionary), the Portal da Língua
Portuguesa 10-region phonetic lexicon, and pt.wiktionary.org. Every row
is a word × region × source tuple with a broad phonemic (`ipa_broad`)
and a narrow phonetic (`ipa_narrow`) transcription.

The harness scores **`ipa_narrow`**, it matches tugaphone's
transcription depth (explicit [ɐ ɨ ɾ ʀ ɫ]).

Each row that `scripts/benchmark.py` writes to `benchmarks/results.json` carries a `versions` object: the installed
versions of tugaphone, orthography2ipa, o2i-lexicons, tugalex, silabificador, bifonia,
desacordo-ortografico and text2spoken at benchmark time. A package that is not installed is absent.
A row with no `versions` key comes from an earlier harness, and its versions are not known.
One reference region is scored per registered dialect code. The reference
kind (`reference_kind` in `benchmarks/results.json`) tells the source of its
rows:

- `human`: Infopédia, Wiktionary or Michaelis rows. The score is PER against
  human gold.
- `portal_lupo`: Portal da Língua Portuguesa rows. The Portal makes these rows
  with its rule-based LUPo generator. The score is the disagreement rate with a
  machine reference. A disagreement is not always a tugaphone error.

| Dialect code | Reference region | Reference kind |
|---|---|---|
| pt-PT | pt-PT | human |
| pt-PT-x-lisbon | pt-PT-x-lisboa | portal_lupo |
| pt-BR | pt-BR | human |
| pt-BR-x-sao-paulo | pt-BR-x-saopaulo | portal_lupo |
| pt-BR-x-rio-janeiro | pt-BR-x-riodejaneiro | portal_lupo |
| pt-AO | pt-AO | portal_lupo |
| pt-MZ | pt-MZ-x-maputo | portal_lupo |
| pt-TL | pt-TL-x-dili | portal_lupo |

## Rules-only mode

A lexicon built from the same sources as the reference would make a
lookup-first score measure *lexicon coverage*: a word found in the
lexicon scores perfectly by construction, and the score says nothing
about the grapheme rules that handle every out-of-vocabulary word.

The harness empties the lexicon of a copy of the lect's
`tugaphone.lattice_core.pipeline`, so **every** reference word takes the
orthography2ipa rule path. The shipped pipeline keeps its lexicon. The copy keeps
the fragments of the lect, because the rules read them: they hold data on
stems and first parts of compounds, not the reading of a word. Some of those stems come from
words of the reference, so the score covers the rules together with the
fragments. For pt-PT it is not fully independent of the reference.

## Offline fixtures

CI never touches the network. `tests/data/gold/<dialect>.tsv` holds a
fixed-seed sample (seed `20260713`, up to 1000 words per region, all
pronunciation variants of each sampled word) drawn from the reference, each
fixture header records the SHA-256 of the exact dataset file it was
drawn from. Refreshing the sample is a maintainer action:

```bash
python scripts/benchmark.py --refresh-fixtures
```

## Scoring

Both sides go through one segment rule, the rule of the shared phonemizer PER
board. The text is NFD. The ligatures ⟨ʧ ʤ ʦ ʣ⟩ become the tied forms. Stress
marks, syllable dots, joiners and spaces are removed. A segment is one base
symbol with its combining marks and modifier letters ⟨ʰ ʲ ʷ ˠ ˤ ː ˑ⟩, and a tie
bar joins the next base symbol into the same segment, so [t͡ʃ] is one segment.

Before the segment rule, a notation fold maps a symbol to the one that a source
calls the same phone. Phone PER uses only these folds:

| written | scored as | source |
|---|---|---|
| ⟨ə⟩ | ⟨ɨ⟩ in the Infopédia rows of pt-PT | Cruz-Ferreira (1999), *Handbook of the IPA* p. 127: the vowel "is often represented as /ə/" |
| ⟨r⟩ | ⟨ɾ⟩ in the Infopédia rows of pt-PT | Infopédia's article [*vibrante*](https://web.archive.org/web/20250623071556/https://www.infopedia.pt/artigos/$vibrante) (Wayback snapshot 20250623071556): "vibrante anterior ápico-dental simples - [r] (ex: &lt;querido&gt;)" |
| ⟨ã⟩ | ⟨ɐ̃⟩ | Cruz-Ferreira (1999: 127) and Barbosa & Albano (2004), JIPA 34(2) p. 229 write the low nasal vowel ⟨ɐ̃⟩ |
| ⟨tʃ dʒ⟩ | ⟨t͡ʃ d͡ʒ⟩ | the same affricate without its tie bar |
| ⟨ⁿ ( ) '⟩ | removed | markup for optional segments and ASCII stress |

Phoneme PER adds the merge of the phones of one rhotic phoneme:

| written | scored as | source |
|---|---|---|
| ⟨χ ʀ⟩ | ⟨ʁ⟩ | Pereira (2020), *R-forte do português europeu*: the trill [ʀ] and the uvular and velar fricatives are variants of one /ʀ/ |
| ⟨ɹ⟩ | ⟨ɾ⟩ | Barbosa & Albano (2004: 228): the pt-BR /R/ "is extremely variable" |

| ⟨ɪ ʊ⟩ | ⟨i u⟩ in the Wiktionary and Michaelis rows of pt-BR | the rows' own usage: in pt-BR rows from Wiktionary only (single words with no ⟨á é í ó ú â ê ô⟩ in the last three letters, ⟨-e⟩ not after ⟨e i u⟩ and ⟨-o⟩ not after ⟨o i u⟩), Wiktionary writes final unstressed ⟨-e⟩ as [i] 258 times and [ɪ] 44 times, and ⟨-o⟩ as [u] 606 times and [ʊ] 139 times; Michaelis writes [ɪ ʊ] in 0 of 20,580 rows (`portuguese-unified-pronunciation-lexicon@23898e1`, `ipa_narrow`) |

A fold applies by the source of the reference row, which the third column of each
fixture names. A row that several sources attest takes the folds of all of
them. A fold needs evidence that its source writes the two symbols for one
sound. Barbosa & Albano (2004: 229) plot [ʊ ɪ] apart from [u i], so no source
without such evidence folds them. No fold maps pt-BR ⟨ə⟩ to [ɐ]. The pt-BR
Wiktionary rows write the glide after a nasal vowel with and without the tilde
([ɐ̃w̃] 23 times, [ɐ̃w] 10 times), and BP has no oral glide there (Barbosa &
Albano 2004: 230), so [w̃ j̃] after a nasal vowel folds to [w j]. The pt-AO, pt-MZ and pt-TL Portal rows write the trill as ⟨r⟩ beside the tap
⟨ɾ⟩, so its ⟨r⟩ does not fold.
Barbosa & Albano (2004: 229) plot [ʊ ɪ] apart from [u i], and no source found
calls the other pairs one phone. Each word scores against its **closest**
attested variant, so a word with several valid pronunciations is not penalised
for the variants it did not choose. Reported per dialect:

- **PER** (`per`): phone PER, the summed segment edits divided by the summed
  reference segments. Each report gives it beside the accepted PER.
- **phoneme PER** (`per_phoneme`): the same sum with the rhotic merge.
- **PER, variants accepted** (`per_accepted`, pt-PT and pt-BR dialects): the
  same PER, with cited optional processes scored as one reading on both sides.
  The pt frontend gate uses this number. A voice learns phones, and each
  process here is a variation of the phones that a speaker can make either way.
  For the European dialects there are three. First, [iʃ], [ɨʃ] and [ʃ] scored as one reading of a word-initial
  ⟨es⟩ + consonant on both sides. This is a variant of the sound, not of the
  notation, so the plain PER keeps it as an error. Vázquez Diéguez (2015,
  *Anuario de Estudios Filológicos* 38) gives "esc- [(i)ʃk]" and "est- [(i)ʃt]"
  on p. 250 and "Na sequência <es- + consoante> pode desaparecer" on p. 265.
  Teyssier (1989: 28), quoted in Vázquez Diéguez (2015: 244), writes estar [(i)ʃ'tar]. A stressed ⟨e⟩ (este), a
  double ⟨ss⟩ (essência) and initial ⟨ex⟩ stay outside the step.
  Second, an unstressed [i ɨ u] before a vowel scores as the glide [j w] on
  both sides: afeável [ɐfɨˈavɛɫ] for [ɐˈfjavɛɫ]. Mateus & Andrade (1998,
  *D.E.L.T.A.* 14(1), §1.3) give the glide in casual speech, "in casual speech
  glides may be followed by any vowel", and the vowel in careful speech; §1.5
  gives passear pas[i]ar / pas[j]ar. Cruz-Ferreira (1999: 128) names /ɨ/:
  "the first vowel is an unstressed /ɨ/ or /u/ [...] the first vowel may lose
  its syllabicity", real /ʁɨ'al/. A stressed vowel (dia [ˈdiɐ]) stays a vowel.
  Third, each phone of the strong R ([ʀ χ x]) scores as [ʁ]. Pereira (2020,
  *O R-forte em Português Europeu*, p. iii) records "[ʁ, ʀ, r, χ, x, ɹ̝, ʁ̞, ʀ̝,
  ɦ], por ordem decrescente de frequência" in the Lisbon sub-region. The
  alveolar trill [r] is the tap in the Infopédia folds, so it stays outside the
  step.

  A fixture row that holds several Infopédia readings joined by a comma
  (abadejo [ɐbɐˈdɐʒu,ɐbɐˈdeʒu]) scores as one variant for each reading.

  For the Brazilian dialects there are nine. The scoreboard counts the unstressed ⟨a⟩ as two, `pretonic_a` and
  `final_a`:

  | Process | Accepted reading | Source |
  |---|---|---|
  | Unstressed ⟨a⟩ | A pretonic oral [ɐ] not before [m n ɲ] is [a], and a final unstressed [a ə] is [ɐ]: acontece [akõˈtesi] for [ɐkõˈtesi], célula [ˈsɛlulɐ] for [ˈsɛlulə]. | Barbosa & Albano (2004: 229): before the stress, "[i e a o u ĩ ẽ ɐ̃ õ ũ]". The Wiktionary rows write the pretonic ⟨a⟩ [a] 431 times and [ɐ] 62 times, and the final ⟨a⟩ [ɐ] 227 times, [a] 19 times and [ə] 10 times. |
  | Nasal onset | A stressed vowel before [m n ɲ] + vowel, and any vowel before [ɲ], is oral: cimo [ˈsimu] for [ˈsĩmu]. | Barbosa & Albano (2004: 229): nasalised allophones "in stressed position before the archiphoneme /N/ [...] as well as before heterosyllabic nasal consonants"; before the stress, before /N/ or /ɲ/. The Wiktionary rows write the stressed case nasal 55 times and oral 35 times. |
  | Coda /S/ | A coda [ʃ ʒ] is [s z]: cesta [ˈsestɐ] for [ˈseʃtɐ]. | Barbosa & Albano (2004: 229), São Paulo: /S/ "surfaces either as a voiced or as a voiceless alveolar fricative". Brito (2016, *Cadernos de Estudos Linguísticos* 58(1): 141), Rio: "usually pronounced as the post-alveolar sounds [ʃ] and [ʒ]". |
  | Word-final /R/ | In a word that ends in ⟨r⟩, a final rhotic and no rhotic are one reading: comprar [kõˈpɾa] for [kõˈpɾaɾ], lagar. | Barbosa & Albano (2004: 228): "In infinitives, however, this sound usually drops word-finally". Callou, Moraes & Leite (1998, *DELTA* 14: 67, Tabela 1): in Rio the drop is 73% to 82% in verbs and 32% to 39% in non-verbs. |
  | Coda /R/ | Each rhotic before a consonant or at the word end is [ɾ]. | Barbosa & Albano (2004: 228): /R/ "is extremely variable in BP". Cristófaro Silva (2025, *Caligrama* 30(3): 246): coda /R/ "reflete a neutralização do contraste entre o R-forte e o r-fraco, podendo se manifestar como um tepe, fricativas posteriores ou aproximantes retroflexas". Gregio (2012, *Intercâmbio* 26: 81): fricatives in Rio, Belo Horizonte and the Northeast, the tap in São Paulo and Porto Alegre, the retroflex in the interior. Callou, Moraes & Leite (1998, *DELTA* 14: 62–63): in Rio the range goes from a trill to a fricative and to deletion. |
  | Strong R | Each of [ʀ χ x h] is [ʁ]. | Barbosa & Albano (2004: 228): /r/ "varies considerably across the Brazilian territory"; a velar fricative that "can nevertheless be realised as a glottal fricative". |
  | Glide before a vowel | An unstressed [i ɨ u] before a vowel is [j w], as for European Portuguese. | Barbosa & Albano (2004: 230): "In casual and fast speech, adjacent heterosyllabic vowels usually turn into diphthongs". |
  | Epenthesis | No [i] between the two consonants of a written obstruent cluster: cacto [ˈkaktu] for [ˈkakitu], advogado [advoˈɡadu] for [ad͡ʒivoˈɡadu]. | Collischonn (2004, *SIGNUM* 7(1): 64): presence or absence of the vowel is the dependent variable; 69% before the stress and 24% after it (p. 67). |
  | Glide before /S/ | No [j] after a written ⟨a e o⟩ of a final stressed syllable before ⟨s z⟩: escocês [eskoˈses] for [eskoˈsejs], três, arroz. | Leiria (*Organon* 28: 133): the glide in 41% of 1,725 contexts; hypothesis 3 (p. 134): "a ditongação é uma regra variável". The source has no unstressed data, so lápis, Pérez and the clitics nos and dos stay outside the step. |

  The epenthesis step reads the spelling, so a written vowel (Guiné, bidê)
  stays. A written ⟨i⟩ or diphthong before the final ⟨s z⟩ (raiz, pais) is not
  the inserted glide, so it stays too. The step applies to every pt-BR
  dialect. The sources of the last two processes give rates for southern
  varieties only (VARSUL: Porto Alegre, Florianópolis, Curitiba).

  `ACCEPTED_PROCESSES` in `scripts/benchmark.py` names each process, its
  lects and its sources. For each dialect, `accepted_edits` in
  `benchmarks/results.json` gives the edits that each process absorbs: the
  accepted edits with that one process off, minus the accepted edits with all
  processes on. The scoreboard prints this ledger. A process that absorbs
  many edits moves the metric toward the system output, so a reviewer checks
  its source first.
- **word accuracy**: exact matches after normalization.
- **stress accuracy** (`stress_acc`, with its word count `n_stress`): the share
  of stress-eligible reference words whose primary stress lands on the reference's
  syllable. See [Stress accuracy](#stress-accuracy).
- the top-20 phone-confusion pairs (in `benchmarks/results.json`), which drive
  the accuracy campaign: fix the biggest confusion with a cited rule, re-run,
  repeat.

The PER routine is adapted from orthography2ipa's benchmark harness.

## Stress accuracy

PER strips the stress marks, so a transcription with every segment right and
the stress on the wrong syllable scores a perfect PER. Stress accuracy measures
that one choice. orthography2ipa's board reports the same column with the same
definition, so the two numbers compare.

A reference word is eligible when it is one word, its transcription carries exactly
one primary stress mark `ˈ` (an ASCII apostrophe in the reference counts as `ˈ`), and
it has two syllables or more. `n_stress` counts the eligible words. Below 20
eligible words `stress_acc` is null. A word with several reference variants scores a
hit when the hypothesis matches any eligible variant.

The hypothesis misses when it has no primary mark, more than one, or its mark
on another syllable. To find the syllable, the harness aligns the two
stress-stripped segment strings with the edit-distance alignment PER uses. A
segment is a character with its diacritics, and a tie bar joins the two
characters it links (`t͡ʃ`, `e͡ɪ`) into one segment.
When several alignments have the same minimum cost, the harness takes the one
that pairs the fewest nuclei with non-nuclei. The hit condition is that the reference's stressed nucleus aligns with the hypothesis's
stressed nucleus. A nucleus is a vowel that is not marked non-syllabic (`◌̯`)
and is not a glide letter (`j w ɥ ɰ`). A syllabic consonant (`◌̩`) is also a
nucleus. The stressed nucleus is the first nucleus after the primary mark.
Secondary marks `ˌ` are ignored.

The alignment keeps the two failure modes apart. `saída` with reference `sɐˈidɐ`
and hypothesis `ˈsajdɐ` is a miss: the hiatus became a diphthong and the stress
moved to `a`. Counting nuclei from the end of the word would call it a hit.
`texto` with reference `ˈtɐjʃtu` and hypothesis `ˈtɐʃtu` is a hit: the lost glide is
a segment error, and PER already counts it.

## PER summary file

`benchmarks/per_summary.json` lists the rules-only PER of every lect for other
tools to read. Its keys are:

- `tugaphone`: the tugaphone version in `versions`, or `not recorded`.
- `versions`: the package versions of the results rows, or `not recorded` when
  the rows carry none.
- `harness`: the last commit that changed `scripts/benchmark.py`.
- `gold`: one pin per reference set, the dataset commit and the SHA-256 of the
  dataset file that the fixture sample comes from.
- `rows`: for each lect, the reference set, its `reference_kind` (`human` or
  `portal_lupo`), the word count `n`, `per_strict`
  and `per_accepted`. `per_accepted` is null for a lect with no accepted
  processes.

`scripts/per_summary.py` derives the file from `benchmarks/results.json` and
the fixture headers. It types no number. After `scripts/benchmark.py`, run
`scripts/per_summary.py` and commit the changed files. `--check` fails when the
committed file differs from the derivation, and `tests/test_per_summary.py`
runs the same comparison.

```bash
python scripts/per_summary.py
python scripts/per_summary.py --check
```

## Regression gate

`scripts/check_benchmark_regression.py` re-scores every dialect from
the committed fixtures and compares against the committed baseline
(`benchmarks/results.json`), failing CI when any dialect's PER rises or
its stress accuracy falls by more than 0.005 absolute. A dialect whose
baseline has a stress accuracy and whose rescored row has none also fails.
Improvements never fail, commit the
regenerated baseline with the improving change so the improved level becomes
the floor. The gate fails closed when fewer rows than registered
dialects are scored, so a broken fixture cannot produce a silent green.

Run the gate first. `scripts/benchmark.py` writes a new baseline, and after it
the gate compares the scores with themselves.

```bash
python scripts/check_benchmark_regression.py   # gate, against the committed baseline
python scripts/benchmark.py                    # rescore + rewrite the reports
python docs/img/plot_scoreboard.py             # figure of the scoreboard page
python scripts/per_summary.py                  # summary for other tools
```

---
[← Loom fragments](loom_fragments.md) · [Home](index.md) · [Scoreboard →](scoreboard.md)
