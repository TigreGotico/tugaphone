# Text normalization
<!-- agent-hint
covers: which old spellings, abbreviations, Roman numerals, acronyms and letter-digit codes the expand step rewrites
source: tugaphone/text_normalization.py, tugaphone/number_utils.py, tugaphone/lattice_core.py:normalize_spelling
generated: no
verify: .venv/bin/python scripts/check_docs_examples.py docs/text_normalization.md
see: numbers.md, api.md
-->

Written text holds forms that the phoneme rules cannot read: numbers, dates, clock times, money, abbreviations, Roman numerals and acronyms. The engine's `expand` step rewrites them as words before any lattice or phoneme work. `tugaphone.text_normalization.normalize_text` is that step after the spelling step:

```python
from tugaphone.text_normalization import normalize_text

normalize_text("A reunião é às 16:00 com 25 pessoas.")
# 'A reunião é às dezasseis horas com vinte e cinco pessoas.'
normalize_text("O Sr. presidente falou com o Dr.")
# 'O Senhor presidente falou com o Doutor'
```

`normalize_text` runs four steps:

1. It expands the [abbreviations](#abbreviations), [acronyms](#acronyms) and [letter-digit codes](#letter-digit-codes), which text2spoken leaves as written.
2. [text2spoken](numbers.md) reads numbers, dates, clock times, ranges, money, measures, percentages and Roman numerals, in the `pt-PT` or `pt-BR` variety of the lect.
3. The [fallback rewrites](#fallback-rewrites) read the forms that text2spoken leaves as written, and text2spoken reads the digits that they leave.
4. The [Roman numeral rules](#roman-numerals) read the numerals that text2spoken leaves.

## Old spellings

Before these rules run, the spelling step rewrites spellings from before the
1990 Orthographic Agreement (AO1990), so the phoneme rules read the modern
form. It calls [desacordo_ortografico](https://github.com/TigreGotico/desacordo_ortografico)
with the AO1990 norm of the lect: `ao1990-br` for the Brazilian lects and
`pt-UY`, `ao1990-pt` for every other lect.

```python
from tugaphone.lattice_core import normalize_spelling

normalize_spelling("A acção da pharmacia foi rápida.", "pt-PT")
# 'A ação da farmácia foi rápida.'
normalize_spelling("O manda-chuva chegou.", "pt-BR")
# 'O mandachuva chegou.'
normalize_spelling("Tive uma ideia.", "pt-BR")
# 'Tive uma idéia.'
```

Text that is already in the AO1990 spelling stays as written. That includes
the forms the agreement keeps in two spellings, such as *sector* in Portugal
and *facto* in Brazil:

```python
normalize_spelling("O facto e o contacto ficam.", "pt-BR")
# 'O facto e o contacto ficam.'
```

Case and punctuation stay. Modern text changes in three ways:

- A name in an old spelling takes the AO1990 spelling (*Sophia* → *Sofia*,
  *Rachel* → *Raquel*), although AO1990 Base XXI lets a name keep its spelling.
- For the Brazilian lects and `pt-UY`, the hyphen rules of AO1990 change the word count
  (*há-de* → *há de*, *manda-chuva* → *mandachuva*).
- For the Brazilian lects and `pt-UY`, a paroxytone that lost the accent of an open *éi*
  (AO1990 Base IX 3.º) takes the accent back, so it reads with the open
  vowel (*ideia* → *idéia*, *estreia* → *estréia*). Michaelis marks these
  words with an open *e*, "(éi)". A closed *ei* stays (*areia*, *baleia*).

The Brazilian lects keep the trema (*freqüente*), because in a text from
before AO1990 it is the only mark of a pronounced *u*. They also keep both
forms of a VOLP dual as written (*epilético* and *epiléptico*), because the
form carries the pronunciation of the writer. *Óptica* also stays, because the
VOLP lists *óptica* and *ótica* as two different words:

```python
normalize_spelling("A fibra óptica.", "pt-BR")
# 'A fibra óptica.'
```

---

## Forms that text2spoken reads

text2spoken reads most unit symbols, percentages, money, ranges with "a" or
an en dash, clock times after a time word, European separators and Roman
numerals after a title, a century or a ruler. Its
[Portuguese page](https://github.com/TigreGotico/text2spoken/blob/dev/docs/languages/pt.md)
gives the rules and their sources.

```python
normalize_text("Pesa 7kg e custa €20.")
# 'Pesa sete quilogramas e custa vinte euros.'
normalize_text("Viveu de 1139-1185.")
# 'Viveu de mil cento e trinta e nove a mil cento e oitenta e cinco.'
normalize_text("Abre das 12:00 às 14:00.")
# 'Abre do meio-dia às catorze horas.'
normalize_text("No século XIX, Luís XIV já era história.")
# 'No século dezanove, Luís Catorze já era história.'
normalize_text("o século XIX", "pt-BR")
# 'o século dezenove'
```

## Fallback rewrites

text2spoken reads first, and its reading stands. The rewrites below read only
the forms that text2spoken leaves as written: a range with an em dash or a
hyphen ("3-2"), a clock time with no time word ("Chegou 16:54."), `24:00` with
no preposition before it ("São 24:00."), a whole hour that the noun "hora" or
"horas" already follows ("São 12:00 horas."), a litre symbol with a capital L after
a number in digits, glued or not ("2L", "10 mL"), a multiplication sign, a
decimal with a dot that no unit text2spoken knows follows ("o valor é 10.4",
"dura 10.4 horas"; it reads "tem 10.4 graus"), scientific notation, a number
between two marks, and a pair of numbers whose noun may give the first number
another gender ("de 1 a 2 casas"). The first number of such a pair reads in the
masculine, and the second agrees with its noun. When a comma, a semicolon, a
stop, a question mark or an exclamation mark follows the second number or its
closing bracket, no noun counts the pair, and both numbers read in the
masculine. In "Escreve-se com dois L."
the `L` is a letter and stays. Each fallback names its text2spoken issue in
the code, and it goes when text2spoken reads its form.

text2spoken reads some dot numbers, and its reading stands: a sign makes the
number a decimal ("subiu +4.3" reads "subiu mais quatro vírgula três"); a unit
that text2spoken reads or `%` makes it an amount ("pesa 2.5 kg");
after a version word or a product name such as iOS or Python the dot reads
"ponto" ("a versão 4.3" reads "a versão quatro ponto três"); after a time
word the dot of a time reads as a clock time ("Chego às 10.30 horas." reads
"Chego às dez e trinta horas."). A currency sign or code reads as money
("12.50 €" reads "doze euros e cinquenta cêntimos").

text2spoken leaves a bare dot number as written. Most are labels, not
decimals: a section, a version or a reference ("secção 3.2", "Indústria 4.0",
"Romanos 13.8"). The fallback reads them with "ponto", each side as a
masculine whole number with its leading zeros read "zero": "secção 3.2" reads
"secção três ponto dois", and "1.05" reads "um ponto zero cinco". An amount
word does not change this: "subiu 4.25 por cento" reads "quatro ponto vinte e
cinco por cento" (TigreGotico/text2spoken#542). After `às`, `das` or
`pelas`, or `as` after `até`, `desde`, `após`, `para` or `entre`, text2spoken
reads every time and leaves only an amount ("das 4.25 por cento", "subiu para
as 10.30 toneladas"), and the fallback reads it with "vírgula". After `à`,
`e as`, `a` or `as` alone, a dot number stays a label: "quanto à 8.14" reads
"oito ponto catorze". A group of
three digits after the dot is a thousands group ("92.073").

```python
normalize_text("O jogo é 3-2.")
# 'O jogo é três a dois.'
normalize_text("Chegou 16:54.")
# 'Chegou dezasseis e cinquenta e quatro.'
normalize_text("São 12:00 horas.")
# 'São doze horas.'
normalize_text("Bebi 2L de água.")
# 'Bebi dois litros de água.'
normalize_text("Mede 15x8 metros.")
# 'Mede quinze vezes oito metros.'
normalize_text("1e6")
# 'um vezes dez elevado a seis'
normalize_text("de 1 a 2 casas")
# 'de um a duas casas'
normalize_text("de 1 a 2, casas")
# 'de um a dois, casas'
```

The rewrites that 1.7 made public stay public. Each one leaves its digits for
a number reader.

### Unit symbols, percent, euros and multiplication

The SI puts a space between a number and its unit symbol, and between a
number and `%`. A symbol glued to the digits (`7kg`, `20%`) gets that space
back, and a leading euro sign moves after the number (`€20` → `20 €`), so
that a number reader reads the unit name with number agreement. A symbol
counts only right after digits, so the letter `m` in running text is left
alone. text2spoken reads an amount in euros with decimals as euros and
cents. A `x` or `×` between two numbers is read *vezes*; a hex literal such
as `0x1F` and the word in "o x da questão" are left alone. Only a product in
digits reads *vezes*: a product that the author wrote in words keeps its `x`
(`normalize_text("dois x três e 2 x 3")` gives "dois x três e dois vezes três").
A number with a `x` after it and no second factor counts times: `10x` reads
"dez vezes" and `1x` reads "uma vez". A capital `X` counts times only before
"de" or "sem juros", and a capitalised word after the `x` stops the reading,
because both forms are model labels (`Honor 9X`, `5x Pro`). The mark is not
read after another number (`Ryzen 5 5600x`), after a capitalised word inside a
sentence (`Redmi 9x`), before an arithmetic sign (`2x + 3`), after a sign
(`$10x`) or in the pair `2 ou 3x`. These forms stay as written, with a warning.

```python
from tugaphone.text_normalization import separate_unit_symbols

separate_unit_symbols("Pesa 7kg e custa €20.")
# 'Pesa 7 kg e custa 20 €.'
separate_unit_symbols("15x8")
# '15 vezes 8'
```

```python
from tugaphone.text_normalization import normalize_text

normalize_text("Em até 12x sem juros.", "pt-BR")
# 'Em até doze vezes sem juros.'
normalize_text("Zoom de 3x.")
# 'Zoom de três vezes.'
```

### Number ranges

A dash directly between two digits is a numeric range, read " a ". A word
hyphen (`chamo-me`, `guarda-chuva`) has a letter on at least one side and is
left alone.

```python
from tugaphone.text_normalization import split_number_ranges

split_number_ranges("As páginas 1139-1185 falam disso.")
# 'As páginas 1139 a 1185 falam disso.'
```

### Clock times

`HH:00` is read as the hour plus "hora"/"horas"; the digit token is left for
`normalize_numbers`, which already picks the feminine form ("uma", "duas",
"vinte e uma", …) from the following noun. Any other `HH:MM` is read "H e MM"
— the leading zero of the minutes is dropped, so "9:05" reads "9 e 5", not
"9 e 05". Whole hours also accept `24:00` ("24 horas"); non-whole
times keep the ordinary 0-23 hour range. When the noun "hora" or "horas"
already follows a whole hour, the rewrite drops only the `:00`, so the noun is
read once.

```python
from tugaphone.text_normalization import expand_clock_times

expand_clock_times("A reunião é às 16:00")
# 'A reunião é às 16 horas'
expand_clock_times("O comboio parte às 16:54")
# 'O comboio parte às 16 e 54'
expand_clock_times("O comboio parte às 16:54.")
# 'O comboio parte às 16 e 54.'
expand_clock_times("Combinámos para a 1:00")
# 'Combinámos para a 1 hora'
expand_clock_times("O despertador tocou às 9:05")
# 'O despertador tocou às 9 e 5'
expand_clock_times("A loja fecha às 24:00")
# 'A loja fecha às 24 horas'
expand_clock_times("São 12:00 horas.")
# 'São 12 horas.'
```

## Abbreviations

Two groups, matched independently. Unconditional abbreviations expand
wherever they appear, with no regard to what follows: section/reference
markers (`vs.`, `pág.`/`págs.`, `tel.`, `art.`, `fig.`, `cap.`, `séc.`) and
place-name abbreviations (`Av.`, `R.`, `Lx.`, `n.º`/`nº`, `N.º`/`Nº`) that
stand for the same word whether followed by a capitalised name, a lowercase
word, or the end of a sentence. The personal titles (`Sr.`, `Sra.`, `Srs.`,
`Sras.`, `Dr.`, `Dra.`, `Eng.`, `Prof.`) also expand wherever they appear:
"os Srs. deputados" and "falei com o Dr." read the title. `D.` expands only
when a capitalised word follows, the name it introduces, and not after a
noun that labels a letter ("a vitamina D."). It is the abbreviation of both
"Dom" and "Dona" (Priberam): it reads "Dona" before a feminine given name and
"Dom" before any other name, so "D. Maria" is "Dona Maria" and "D. Sebastião"
is "Dom Sebastião". A name of both genders, or one that is not in the
given-name list, reads "Dom".

A reference marker (`cap.`, `art.`, `fig.`, `pág.`, `págs.`, `séc.`, `tel.`)
is capitalised at the start of a sentence or a reference. Capitalised, it
expands only before its number, in digits or Roman numerals: `Cap. 3` is
"Capítulo 3" and `Art. 5.º` is "Artigo 5.º". Before a name, `Cap.` is also
the military rank and `Art.` is a name, so "O Cap. Salgueiro Maia" stays as
written.

Forms with a superscript ending match no ordinary word, so they expand
unconditionally: `Sr.ª`, `Sr.as`, `Dr.ª`, `Eng.ª`, `Prof.ª`, `n.os`/`N.os`
("números"), `Ex.mo`/`Ex.ma` and their plurals, and the "Excelência" forms
`Ex.ª`, `Ex.as`, `Exa.`, `Exas.`. Before an "Excelência" form, `V.` reads
"Vossa", `VV.` or `Vv.` reads "Vossas" and `S.` reads "Sua"; alone, `V.` and
`S.` are left for the other rules. The possessive and the form may stand with
no space between them: `V.Exa.` is "Vossa Excelência". `V. Sa.`, `V. Sas.` and
`V. S.ª` are not in the table and stay as written. The expansions follow the *Vocabulário Ortográfico*
of the Academia das Ciências de Lisboa and the vocabularies quoted by
Ciberdúvidas (answers 33650 and 15826). An opening bracket or quotation mark
before the abbreviation stays in place, and so does a comma, colon, closing
bracket or similar mark after its own period: "(art. 5.º)" is "(artigo
5.º)".

**Weekdays.** `seg.`, `ter.`, `qua.`, `qui.`, `sex.`, `sáb.` and `dom.` read
"segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira",
"sábado" and "domingo", in both lects, and keep a capital letter. Most of them
are also a word or the end of a sentence ("um dom.", "É bom ter."), so one
expands only with evidence of a weekday:

* `sáb.` always.
* Another weekday abbreviation in the same sentence, joined by a comma or by a
  word such as "e", "a", "ou" or "até" ("seg. a sex.", "Ter. e qui.").
* A day number or a time right after it, when the abbreviation opens its
  clause: "(8)", "8/12", "11h", "dia 8", "8 de dezembro", "às 11h". It opens
  its clause when it is the first word of the text or of a line, when it
  follows "(", "[", a full stop, "!", "?", "…", "na", "no", "nesta" or "neste",
  or when it follows a comma, a semicolon, a colon, a dash, "e" or "ou" and
  `sáb.` or another abbreviation that opens its clause stands in the same
  sentence. "Qui. 12/12 tem reunião." and "Seg. 10h, ter. 11h e qua. 12h." read.
  "Horário: sex. às 11h.", "Reunião, qui. 15h." and "É bom ter. 10h é o
  horário." stay as written. A capital "Às" after the abbreviation starts a new
  sentence and is no evidence.
* A list word of the gender of the day right before it: "às", "nas", "toda",
  "todas as", "cada" before `seg.` to `sex.`, and "aos", "nos", "todo",
  "todos os", "cada" before `sáb.` and `dom.`. "cada" before `seg.` is no evidence
  without a partner ("cada seg. a mais" is "each second"). The end of the text, a mark
  after the abbreviation, a link word ("e", "ou", "a", "o", "as", "os", "à",
  "às", "ao", "até", "pela", "pelo"), "das" and a time, "de" and a part of the
  day, or a time or a day number must follow it. "Aos dom., a loja fecha."
  and "Abre às sex." read. "Nos dom. espirituais." and "Leia nos seg.
  artigos." stay as written, because `dom.` and `seg.` are also "dom" and
  "seguinte".
* A holiday beside it: "dom. e feriados", "dom. ou feriado", "Feriados e dom.".
* A relative day: "na sex. passada", "na qui. que vem", "nesta qua.", "na
  próxima ter.", "no último sáb.". The determiner has the gender of the day:
  "No dom. passado" reads and "Na dom. passada" stays.

After a number, `seg.` is seconds ("30 seg."). A plural determiner before the
first abbreviation of a list joined by "e", "ou" or a comma makes every
abbreviation of the list plural: "aos sáb. e dom." reads "aos sábados e
domingos" and "às sex." reads "às sextas-feiras". The determiners are "aos",
"às", "nos", "nas", "todos", "todas" and "os" or "as" when another rule shows
a weekday ("os dom. e feriados"). "feira" after the abbreviation is not
repeated: "na última qua. feira" reads "na última quarta feira". "toda sex.", "cada sex." and "de seg. a
sex." stay singular. A weekday abbreviation at the end of the text keeps its
full stop.

```python
from tugaphone.text_normalization import expand_abbreviations

expand_abbreviations("Sáb. (7) e dom. (8): 11h às 20h.")
# 'Sábado (7) e domingo (8): 11h às 20h.'
expand_abbreviations("Ele tem um dom. Canta bem.")
# 'Ele tem um dom. Canta bem.'
expand_abbreviations("V.Exas. querem café?")
# 'Vossas Excelências querem café?'
expand_abbreviations("Obrigado, V. Ex.ª, pela visita.")
# 'Obrigado, Vossa Excelência, pela visita.'
expand_abbreviations("Vv. Ex.as sabem que a Sr.ª Ana chegou.")
# 'Vossas Excelências sabem que a Senhora Ana chegou.'
expand_abbreviations("O Sr. Silva chegou.")
# 'O Senhor Silva chegou.'
expand_abbreviations("Isto é o n.º 4 da lista.")
# 'Isto é o número 4 da lista.'
expand_abbreviations("Ver o vs. anterior.")
# 'Ver o versus anterior.'
expand_abbreviations("D. Maria I")
# 'Dona Maria I'
```

## Roman numerals

text2spoken reads a Roman numeral after a title, a century, a ruler or a
part of a work. `expand_regnal_numerals` reads the numerals that it leaves,
such as "Afonso I" and "a II Guerra Mundial", by these rules.

A Roman numeral after a century, a ruler, a pope or a part of a work reads
as an ordinal up to ten and as a cardinal above ten: "D. João V" is "Dom
João Quinto", "o século XIX" is "o século dezanove", "Pio XII" is "Pio
Doze". A numeral before its noun keeps the ordinal, with the gender of the
article: "a II Guerra Mundial" is "a Segunda Guerra Mundial". The rule is
Cunha & Cintra's, as quoted by Ciberdúvidas (answers 14284, 14167 and
11716). The numeral takes the case of the name it belongs to and is
lowercase after a common noun such as "século". The cardinals follow `lang`
("dezanove" in pt-PT, "dezenove" in pt-BR).

An ordinal agrees in gender with its name or noun: "Isabel II" is "Isabel
Segunda", "D. Maria I" is "Dona Maria Primeira", "a parte V" is "a parte
quinta". After a word that is not a given name, the ordinal takes the gender
of that noun in tugalex (`TugaLexicon.get_noun_gender`): "a figura II" is "a
figura segunda". A cardinal above ten is a label and stays masculine. A name
of both genders, or a word that tugalex does not know, reads as masculine.

These rules decide when a capital letter is a numeral:

- After a part-of-work noun (`século`, `capítulo`, `livro`, `parte`, ...),
  matched case-insensitively, a numeral always converts: "O SÉCULO XIX"
  converts.
- Inside a run of all-caps words, as in a headline, a numeral does not
  convert: in "EU VI O FILME", "VI" is the verb.
- After the word of a fixed expression in `tugaphone/data/letter_expressions.json`,
  the letter stays: "Raio X", "Geração X", "Malcolm X", "vitamina C".
  The word is matched case-insensitively.
- A multi-letter numeral of `I`, `V` and `X` converts anywhere else.
- A single `I`, `V` or `X` converts only after a given name, so "eu vi X
  pessoas", "a Sala V" and "o Anexo I" are left alone.
- A numeral with `L`, `C`, `D` or `M` converts only after a part-of-work
  noun, so "tamanho XL", "o CD" and "o MDC" are left alone.

tugaphone converts only tokens written wholly in capitals, so lowercase
words such as "vi", "li" and "mix" are never numerals.

The rules take a given name and its gender from tugalex
(`TugaLexicon.get_given_name_gender`). A name before a Roman numeral reads the
numeral as regnal, and a feminine name after `D.` reads `Dona`. A name borne by
both genders reads as masculine.

```python
from tugaphone.text_normalization import expand_regnal_numerals

expand_regnal_numerals("D. Afonso I fundou o reino.")
# 'D. Afonso Primeiro fundou o reino.'
expand_regnal_numerals("No século XIX, Luís XIV já era história.")
# 'No século dezanove, Luís Catorze já era história.'
expand_regnal_numerals("o século XIX", lang="pt-BR")
# 'o século dezenove'
expand_regnal_numerals("Isabel II")
# 'Isabel Segunda'
expand_regnal_numerals("Eu vi X pessoas.")
# 'Eu vi X pessoas.'
expand_regnal_numerals("Fez um raio X.")
# 'Fez um raio X.'
```

## Letter-digit codes

A code of one to three capitals or one or two lowercase letters followed by
digits reads as the letter names and then the number as a masculine
cardinal: "T2" is "tê dois", "A3" is "á três", "RTP2" is "érre tê pê dois",
"mp3" is "éme pê três" in `pt-PT` and "eme pê três" in `pt-BR`. A number that labels something is invariable, so
"o T2 na cidade" reads "tê dois", not "duas". text2spoken reads the digits
alone, in the variety of the lect, so they take the masculine. Right after a
number in digits the letters are a unit symbol, so "10 m2" is left for the
unit rule.

```python
from tugaphone.text_normalization import expand_letter_digit_codes

expand_letter_digit_codes("Vendo um T2 perto da A3.")
# 'Vendo um tê dois perto da á três.'
```

## Acronyms

Acronyms are matched case-sensitively against an explicit table, so ordinary
lowercase words (`ia`, `eu`) are never touched. Matched acronyms are spelled
out with Portuguese letter names (`IA` → "i á", `GPS` → "gê pê ésse"). A
capitalised token with no vowel letter is spelled by its letters too: `CTT`
→ "cê tê tê". A Roman numeral (`CD`), a unit after a number (`5 KG`) and a token
in a run of all-caps words stay as written. Acronyms with a vowel that are read
as words (NASA, UNESCO, FIFA, NATO/OTAN, SIDA, OVNI) pass through unspelled.

A token of two to five capitals with a vowel letter is spelled when no
Portuguese word or loan word has its shape. A token of three letters that ends
in two consonants is spelled (`EDP`, `OMS`, `IRC`), except English words (`ART`,
`ACT`) and a final `NS`. A longer token is spelled when its last two letters
end no word (`ISBN`). It is not spelled when it ends in a consonant and `S`
(`BARS`), a double letter, `CK`, `NG`, `TH`, `SH`, `CH`, `GH`, `CT`, `PT`, `FT`,
`XT`, `L`, `M`, `N` or `R` and a consonant (`FORD`, `SPORT`, `FILM`), or `ST`,
`SK` or `SP`. A token that starts with two consonants that start no word is
spelled too (`BPI`, `TVI`). The onsets of Portuguese words and loan words
(`BR`, `PS`, `PN`, `GN`, `TH`, `CH` and others) and an initial `S` do not count.
`Y` is a vowel. The reading is the same in `pt-PT` and `pt-BR`. A table spells
acronyms that the shape test lets pass (`UE`, `EUA`, `IUC`, `TSE`, `URSS`,
`INSS`, `ICMS`). A small table keeps words and names that the shape would spell
(`JOHN`, `ONG`, `FNAC`, `LIDL`, `XBOX`). `IVA` is a word in both lects.

```python
normalize_text("A EDP Renováveis subiu.")
# 'A é dê pê Renováveis subiu.'
normalize_text("O BPI e a TVI.")
# 'O bê pê i e a tê vê i.'
normalize_text("Os preços incluem IVA.")
# 'Os preços incluem IVA.'
```

A run of two or more single capital letters ("H Q", "P H D", "G N R") reads by
letter names in every lect: "A G N R registou" reads "A gê éne érre registou"
in `pt-PT`. A leading A, E or O of the run is a letter, with two exceptions. At
a sentence start, one leading A, E or O is the article or the conjunction ("A O
A B retirou a queixa" reads "A ó á bê retirou a queixa"). After an all-caps
word of two or more letters, every leading A, E or O is a word. Numbers, `R$`
and tokens with no letter between that word and the run do not end the all-caps
text ("EM 2020 E A CRISE" stays as written). A run whose letters are all A, E
or O is not a run ("Plano A E O Plano B" stays as written). A single capital
letter with a period that ends a run is a letter, not an abbreviation: "Q R."
reads "quê érre". It stays an abbreviation when a lower-case word or a digit
follows, so "Bloco A R. das Flores" reads "Bloco A Rua das Flores". "R." also
stays "Rua" before a capitalised word: "Quadra B R. Sete" reads "Quadra B Rua
Sete", and "O código Q R. Depois veja." reads "Q Rua Depois". An accented
capital belongs to the run, and it keeps its written form: "C Ô C O." reads "cê
Ô cê ó". A capitalised word after the letter ("Ala B D. Pedro II") is not
handled: the letters read by name. The rules do not see a sentence start after
a dash, a colon or a line break.

```python
from tugaphone.text_normalization import expand_acronyms

expand_acronyms("A IA venceu o jogo.")
# 'A i á venceu o jogo.'
expand_acronyms("Fui à ONU falar de IA.")
# 'Fui à ONU falar de i á.'
expand_acronyms("Os CTT fecharam.")
# 'Os cê tê tê fecharam.'
expand_acronyms("ia ao mercado")
# 'ia ao mercado'
```

## Last-resort readings

Two rules run after every other step. A form that an earlier step reads keeps
its reading. These rules take only what is left, so no digit is dropped and no
token reads as a bare consonant cluster.

### Digits that no reader owns

In pt-BR, a token that still holds a digit next to a letter is split into
digit runs and letter runs. A token with digits only, a clock-like form
(`25:00`) and a fraction of units (`50/60Hz`) stay as written.
Each digit run is a masculine cardinal. A leading `-` before the first digit
run reads "menos". After digits, an English ordinal suffix (`st`, `nd`, `rd`,
`th`) is dropped. A letter run is spelled by letter names when it is in
capitals, has no vowel letter or has three letters or fewer. Any other letter
run stays a word. In a voltage or current pair such as `380/220V`, the first
number is read alone and the second keeps its reading.

```python
from tugaphone.text_normalization import normalize_text

normalize_text("Uma área de 12ha.", "pt-BR")
# 'Uma área de doze agá á.'
normalize_text("Sinal de -13dBm.", "pt-BR")
# 'Sinal de menos treze dê bê eme.'
normalize_text("East 40th Street.", "pt-BR")
# 'East quarenta Street.'
normalize_text("Taxa de 3anos fixa.", "pt-BR")
# 'Taxa de três anos fixa.'
```

### Tokens with no vowel letter

In pt-BR, a run of one to five letters with no vowel letter (a e i o u y and
their accented forms) is spelled by letter names. The rule applies to each
letter run of a token, and to each part of a hyphenated token. A single capital
is spelled only as an initial: it has a period and a capitalised word follows
(`Steven S. DeKnight`), a dash follows it, or a given name comes before it
(`Clara C`). A lowercase single letter is spelled when it has a period. A noun
that a letter labels before it (`vitamina D`, `Bloco B`) keeps the letter as
written. These forms stay as written: a plain token of
capitals (the acronym step decides it), text in capitals, a unit symbol, a
Roman numeral, an interjection (`hm`, `hmm`, `shh`, `psst`, `pff`, `tsc`, `brr`,
`zzz`), `bl.`, a token with digits, a token with an apostrophe, a web address
and an e-mail address.

```python
normalize_text("Steven S. DeKnight dirigiu.", "pt-BR")
# 'Steven ésse. DeKnight dirigiu.'
normalize_text("Silva Jr. e a Rcl.", "pt-BR")
# 'Silva Júnior e a érre cê éle.'
normalize_text("Atlético-MG venceu.", "pt-BR")
# 'Atlético eme gê venceu.'
```

### Short abbreviations

`Jr.` after a capitalised name reads "Júnior". `n.` before a number reads
"número". `p. ex.` reads "por exemplo". `&` between two groups of capitals
spells both groups with "e" between them. A lowercase `x` between two
capitalised words reads "versus". These rules apply to pt-PT as well.

```python
normalize_text("Silva Jr. chegou.", "pt-BR")
# 'Silva Júnior chegou.'
normalize_text("Veja n. 5 da lista.", "pt-BR")
# 'Veja número cinco da lista.'
normalize_text("AT&T anunciou.", "pt-BR")
# 'á tê e tê anunciou.'
normalize_text("São Paulo x Red Bull.", "pt-BR")
# 'São Paulo versus Red Bull.'
```

## Brazilian Portuguese

The rules of this section apply to the `pt-BR` lects only. The month and year
rule is the one exception: it applies to every lect. Each rule leaves the
`pt-PT` reading of its input as it is.

**Letter names.** `pt-BR` differs from `pt-PT` in four letter names: K "cá", M
"eme", N "ene" and W "dáblio". The same names apply to acronyms, letter-digit
codes and runs of single letters.

**Units after a number.** The units in the table below read as names. A name
is masculine, except "polegada". The name is singular for 0 and 1, and plural
for other numbers: "1 TB" is "um terabyte", "16 GB" is "dezesseis gigabytes".
The unit and its number can touch ("16GB") or have a slash between them
("8GB/128GB"). A symbol with no number before it stays as written.

| Symbols | Names |
| :--- | :--- |
| KB, kB, MB, GB, TB | quilobyte, megabyte, gigabyte, terabyte |
| kbps, Mbps, Gbps | quilobit, megabit, gigabit por segundo |
| Hz, kHz, MHz, GHz | hertz, quilo-hertz, mega-hertz, giga-hertz |
| mA, mAh | miliampère, miliampère-hora |
| W, V | watt, volt |
| pol, and `"` right after digits | polegada |

A double quote after digits reads as inches only when no double quote is open
before the number and no prime comes before it: `Vi o filme "Apollo 13"` and
`Um tempo de 1' 30"` stay as written.

**Abbreviations.** `Profa.`, `depto.`, `Ltda.`, `Tel.` and `S.A.` ("ésse á")
expand in any case. `bl.` and `apto.` expand only before a number or a capital
letter that labels the block or the flat ("apto. 302", "bl. B"), and only
after the start of a text or a line, a comma, a colon or a dash, or an article
or a preposition ("no apto. 31"). No lowercase word may follow the label:
"apto. 3 dias depois" and "bl. 2 horas depois" keep the abbreviation. After
"no", "do", "ao", "meu" and the like, "apto." may stand before a number and a
lowercase word ("no apto. 45 do bloco 2"). After a verb, "está apto." keeps the
adjective.
`Obs.:` and `Ex.:` expand before their colon only, so `Ex.ª` is the same as in
`pt-PT`.

**Acronyms that Brazilians spell.** `TI`, `HDMI`, `IPVA`, `IP`, `INSS`, `IPTU`,
`IBGE` and `OAB` read by letter names. `TI` stays a word in all-caps text.

**Digit labels.** `2D`, `3D`, `4D`, `3G`, `4G`, `5G`, `4K` and `8K` read the digit
and the letter name: "4K" is "quatro cá". Other digit and capital forms are
not labels, because `220V` and `65W` are units.

**Toll-free prefix and postal code.** `0800` reads "zero oitocentos". The groups
of digits after it read one by one when they hold six digits or more, as in
"0800 123 4567"; a group of one or two digits that starts with a nonzero digit ("0800 24 horas") reads as a number. Any other group ("0800 1234", "0800 12 34"), a group that starts with 0, and a prefix after a bracket or before a hyphen, keep the reading of text2spoken. A CEP of five digits, a hyphen and three
digits reads digit by digit.

**Month and year.** A month of 01 to 12, a slash and a year of 1900 to 2100 read
as a date after a word that announces a date: "em", "desde", "até", "para",
"mês", "competência", "referência", or "de" after "fatura", "garantia",
"vence", "válido" and similar words. A document number ("n.º 12/2020",
"Edital 01/2025") and a ratio ("10/2000") stay as written.

```python
from tugaphone.text_normalization import normalize_text

normalize_text("O notebook tem 16 GB de memória.", "pt-BR")
# 'O notebook tem dezesseis gigabytes de memória.'
normalize_text("A tela é de 55\" e 4K.", "pt-BR")
# 'A tela é de cinquenta e cinco polegadas e quatro cá.'
normalize_text("Disque 0800 para o suporte.", "pt-BR")
# 'Disque zero oitocentos para o suporte.'
normalize_text("O CEP é 01310-100.", "pt-BR")
# 'O CEP é zero um três um zero um zero zero.'
normalize_text("A garantia vence em 03/2028.", "pt-BR")
# 'A garantia vence em março de dois mil e vinte e oito.'
```

---

## Credits

The abbreviation rules in `tugaphone/text_normalization.py` are ported from
[tts_eu_pt](https://github.com/logus2k/tts_eu_pt), a European-Portuguese TTS
front-end by Antonio Cruz, released under the Apache License 2.0. The rules
were reimplemented in tugaphone's own idiom rather than copied verbatim. The
English loanword lexicon comes from the same project, see
[codeswitch.md](codeswitch.md).

## Where next

- [numbers.md](numbers.md), `normalize_numbers` and the variety of each lect
- [quickstart.md](quickstart.md), the pipeline in context

---
[← Numbers](numbers.md) · [Home](index.md) · [API →](api.md)
