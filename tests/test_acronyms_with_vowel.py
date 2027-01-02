"""All-caps tokens with a vowel letter that no speaker reads as a word are
spelled by letter names; words, names and tabled acronyms keep their reading."""
import pytest

from tugaphone.text_normalization import normalize_text

SPELLED = [
    ("A EDP Renováveis subiu.", "A é dê pê Renováveis subiu."),
    ("O BPI e a TVI.", "O bê pê i e a tê vê i."),
    ("A UE e os EUA.", "A u é e os é u á."),
    ("a OMS avisou", "a ó éme ésse avisou"),
    ("o IUC subiu", "o i u cê subiu"),
    ("Pagou o IRC.", "Pagou o i érre cê."),
    ("A UGT convocou.", "A u gê tê convocou."),
    ("Um ECG normal.", "Um é cê gê normal."),
    ("O ISBN do livro.", "O i ésse bê éne do livro."),
    ("A RFI informou.", "A érre éfe i informou."),
    ("A ADN do vírus.", "A á dê éne do vírus."),
    ("Ligou a ATM.", "Ligou a á tê éme."),
]
FIXED = [
    ("com IVA", "com IVA"),
    ("Os preços incluem IVA.", "Os preços incluem IVA."),
    ("A ONU decidiu.", "A ONU decidiu."), ("A NASA lançou.", "A NASA lançou."),
    ("A FIFA decide.", "A FIFA decide."), ("Voou pela TAP.", "Voou pela TAP."),
    ("A SIC emitiu.", "A SIC emitiu."), ("O INEM chegou.", "O INEM chegou."),
    ("A ASAE fiscalizou.", "A ASAE fiscalizou."), ("O IMI subiu.", "O IMI subiu."),
    ("Os PALOP reuniram.", "Os PALOP reuniram."), ("A NATO decidiu.", "A NATO decidiu."),
    ("A UNESCO classificou.", "A UNESCO classificou."), ("A SIDA espalha.", "A SIDA espalha."),
    ("O OVNI passou.", "O OVNI passou."), ("O CEP está errado.", "O CEP está errado."),
    ("O SUS atende.", "O SUS atende."), ("A RAM é pouca.", "A RAM é pouca."),
    ("O LED acende.", "O LED acende."), ("A SPA abriu.", "A SPA abriu."),
    ("O TRI venceu.", "O TRI venceu."), ("O PRO ganhou.", "O PRO ganhou."),
    ("Um BLU azul.", "Um BLU azul."), ("O GOL marcou.", "O GOL marcou."),
    ("A TIM ligou.", "A TIM ligou."), ("Pediu OK.", "Pediu OK."),
    ("A ONG ajuda.", "A ONG ajuda."), ("O PSOL votou.", "O PSOL votou."),
    ("Disse o JOHN.", "Disse o JOHN."), ("Li KANT ontem.", "Li KANT ontem."),
    ("A CERN publicou.", "A CERN publicou."),
    ("ELE IA SAIR HOJE", "ELE IA SAIR HOJE"),
    ("A EDP SUBIU E A BPI CAIU", "A EDP SUBIU E A BPI CAIU"),
    ("Século XV foi longo.", "Século quinze foi longo."),
    ("Pesa 5 KG.", "Pesa cinco KG."), ("Mede 100 KM.", "Mede cem KM."),
    ("Foram 10 MB.", "Foram dez megabytes."),
    ("Vi a TV.", "Vi a tê vê."), ("Comprei um PC.", "Comprei um pê cê."),
    ("Gravei um CD.", "Gravei um CD."), ("Vi um DVD.", "Vi um dê vê dê."),
    ("Uso uma USB.", "Uso uma u ésse bê."), ("Abri o PDF.", "Abri o pê dê éfe."),
    ("A IA aprende.", "A i á aprende."), ("Fala a RTP.", "Fala a érre tê pê."),
    ("O CTT fechou.", "O cê tê tê fechou."),
    ("O B P I está", "O bê pê i está"), ("O B C P vai", "O bê cê pê vai"),
    ("A U F M G é", "A u éfe éme gê é"), ("A O A B retirou", "A ó á bê retirou"),
]


WORDS = ("ROCK JAZZ FORD DELL BARS GOLS WALT FACT SPORT ARTS KISS ROLLS SMART CROSS FULL BLACK "
         "TECH BANK FNAC LIDL XBOX SIBS PNEU GNU PSOL GOLF FILM MARS SHELL WEST KING TSUNAMI "
         "ITS OWN OWL ERR ASS EBB URN ELK IMP ALT ETC OPS INC EST ADS APP NIGHT LIGHT EIGHT RIGHT "
         "GHOST BJORN XRAY SESC TCHAU WORLD FIRST DEPTH MONTH TWIN WRAP KHAN UNS ONS INS ANN IFS ISM "
         "ERG ELD ICH UND ENG ORT ICK ISH ERM BPIFRA EDPGAS").split()


@pytest.mark.parametrize("lang", ["pt-PT", "pt-BR"])
@pytest.mark.parametrize("word", WORDS)
def test_word_in_capitals_is_not_spelled(word, lang):
    text = f"Ouvi o {word} ontem."
    assert normalize_text(text, lang) == text


@pytest.mark.parametrize("lang", ["pt-PT", "pt-BR"])
@pytest.mark.parametrize("text,expected", [
    ("A TSE decidiu.", "A tê ésse é decidiu."), ("Pagou o INSS.", "Pagou o i éne ésse ésse."),
    ("Pagou o ICMS.", "Pagou o i cê éme ésse."), ("Vem da URSS.", "Vem da u érre ésse ésse."),
    ("O ART é velho.", "O ART é velho."), ("Foi o ACT.", "Foi o ACT."),
    ("O ISBN do livro.", "O i ésse bê éne do livro."), ("Vi na ESPN.", "Vi na é ésse pê éne."),
    ("A ADPF foi julgada.", "A á dê pê éfe foi julgada."), ("O DJE publicou.", "O dê jota é publicou."),
    ("O TCU decidiu.", "O tê cê u decidiu."), ("O ABS travou.", "O á bê ésse travou."),
])
def test_table_and_english_three_letter_rows(text, expected, lang):
    if lang == "pt-BR":
        expected = expected.replace("éme", "eme").replace("éne", "ene")
    assert normalize_text(text, lang) == expected


@pytest.mark.parametrize("lang", ["pt-PT", "pt-BR"])
@pytest.mark.parametrize("text,expected", SPELLED)
def test_acronym_is_spelled(text, expected, lang):
    got = normalize_text(text, lang)
    assert got == (expected.replace("éme", "eme").replace("éne", "ene") if lang == "pt-BR" else expected)


@pytest.mark.parametrize("text,expected", FIXED)
def test_word_or_tabled_reading_is_kept(text, expected):
    assert normalize_text(text, "pt-PT") == expected


def test_iva_is_a_word_in_brazilian_text():
    assert normalize_text("com IVA", "pt-BR") == "com IVA"


@pytest.mark.xfail(strict=True, reason="the leading O is the article or a letter; only the "
                   "acronym CDE tells (customer audio spells all four letters); "
                   "https://github.com/TigreGotico/tugaphone/issues/703")
def test_leading_o_of_a_spelled_run_is_a_letter():
    assert normalize_text("O C D E antecipa", "pt-PT") == "ó cê dê é antecipa"
