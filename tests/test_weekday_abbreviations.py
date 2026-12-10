"""Weekday abbreviations expand only with evidence of a weekday, and the
glued forms of "V. Exa." expand like the spaced ones, in both lects."""
import pytest

from tugaphone.text_normalization import expand_abbreviations, normalize_text

LECTS = ["pt-BR", "pt-PT"]
DAYS = [("seg.", "segunda-feira"), ("ter.", "terça-feira"), ("qua.", "quarta-feira"),
        ("qui.", "quinta-feira"), ("sex.", "sexta-feira"), ("sáb.", "sábado"), ("dom.", "domingo")]
# Each frame is evidence of a weekday: a partner (b), a day number or a time (c), a
# list or range word before the abbreviation (d). The partner is "sáb.".
FRAMES = [
    ("Aberto de {a} a sáb.", "Aberto de {n} a sábado."),
    ("Fecha {a}, sáb. e feriados.", "Fecha {n}, sábado e feriados."),
    ("Reunião {a} (8) às nove.", "Reunião {n} (8) às nove."),
    ("Passeio {a} dia 8 cedo.", "Passeio {n} dia 8 cedo."),
    ("Festa {a} 8 de dezembro.", "Festa {n} 8 de dezembro."),
    ("Abre {a} às 11h.", "Abre {n} às 11h."),
    ("Abre toda {a}", "Abre toda {n}."),
    ("Fecha aos {a} de manhã.", "Fecha aos {n} de manhã."),
    ("Vem cada {a} sem falta.", "Vem cada {n} sem falta."),
]
ROWS = [(f.format(a=a), e.format(n=n)) for a, n in DAYS for f, e in FRAMES if not (a == "sáb." and "partner" in f)]


@pytest.mark.parametrize("lect", LECTS)
@pytest.mark.parametrize("text, spoken", ROWS)
def test_weekday_with_evidence_expands(text, spoken, lect):
    assert expand_abbreviations(text, lect) == spoken


@pytest.mark.parametrize("lect", LECTS)
@pytest.mark.parametrize("text, spoken", [
    ("Sáb. (7) e dom. (8): 11h às 20h.", "Sábado (7) e domingo (8): 11h às 20h."),
    ("Ter. e qui. tem aula.", "Terça-feira e quinta-feira tem aula."),
    ("Aula de seg. até sex.", "Aula de segunda-feira até sexta-feira."),
    ("Vem no sáb.", "Vem no sábado."),
    ("Dom. 11h na praça.", "Domingo 11h na praça."),
])
def test_weekday_examples(text, spoken, lect):
    assert expand_abbreviations(text, lect) == spoken


def test_positivo_sentence_reads_in_full():
    assert normalize_text("Sáb. (7) e dom. (8): 11h às 20h.", "pt-BR") == (
        "Sábado (sete) e domingo (oito): onze horas às vinte horas.")


# No evidence of a weekday: the text stays as written (all pass on origin/dev too).
CONTROLS = [
    "Ele tem um dom. Canta bem.", "É bom ter. Mas custa.", "Dom. Pedro II chegou.",
    "Fecha em 30 seg.", "Esperei 5 seg. e saí.",
    "Veja o art. 5.º, seg. parágrafo.", 'Ele disse "quero ter." Mas não.',
    "Ele precisa ter. Qui. é tarde.", "Seg. Pedro e Dom. Luís chegaram.",
    "Pode seg. Pode ter.", "Fecha dom.", "Dom. Quixote é livro.", "Comprei sex. shop.",
    "Que bom ter.", "Preciso ter. 3 casas.", "Foi seg. a ordem.",
    "Tel. 213 456 789 seg. a sex.",
]


@pytest.mark.parametrize("lect", LECTS)
@pytest.mark.parametrize("text", [t for t in CONTROLS if not t.startswith(("Tel.", "Veja"))])
def test_word_use_stays_as_written(text, lect):
    assert expand_abbreviations(text, lect) == text


@pytest.mark.parametrize("lect", LECTS)
def test_seconds_after_a_number_stay(lect):
    assert normalize_text("Esperei 30 seg. e depois dom. foi embora.", lect) == (
        "Esperei trinta seg. e depois dom. foi embora.")
    assert expand_abbreviations("Veja o art. 5.º, seg. parágrafo.", lect) == "Veja o artigo 5.º, seg. parágrafo."


@pytest.mark.parametrize("lect", LECTS)
@pytest.mark.parametrize("text, spoken", [
    ("V.Exas. querem maconha com seus filhos?", "Vossas Excelências querem maconha com seus filhos?"),
    ("V.Exa. sabe disso.", "Vossa Excelência sabe disso."),
    ("V. Exa. sabe disso.", "Vossa Excelência sabe disso."),
    ("V. Exas. sabem.", "Vossas Excelências sabem."),
    ("VV.Exas. sabem.", "Vossas Excelências sabem."),
    ("VV. Exas. sabem.", "Vossas Excelências sabem."),
    ("V.Ex.ª sabe.", "Vossa Excelência sabe."),
    ("V.Ex.as sabem.", "Vossas Excelências sabem."),
    ("VV.Ex.as sabem.", "Vossas Excelências sabem."),
    ("S.Ex.ª sabe.", "Sua Excelência sabe."),
    ("Fale com V.Exa., por favor.", "Fale com Vossa Excelência, por favor."),
    ("A V.Exa. disse que sim.", "A Vossa Excelência disse que sim."),
])
def test_honorific_with_or_without_a_space(text, spoken, lect):
    assert expand_abbreviations(text, lect) == spoken


@pytest.mark.parametrize("text", ["V. Sa. sabe.", "V.Sa. sabe.", "V. Sas. sabem.", "V. S.ª sabe."])
def test_forms_missing_from_the_table_stay(text):
    assert expand_abbreviations(text, "pt-BR") == text


@pytest.mark.xfail(strict=True, reason="a weekday abbreviation before a bare number is not read: \"dom. 8\"")
def test_weekday_before_a_bare_number():
    assert expand_abbreviations("Evento dom. 8 no clube.", "pt-BR") == "Evento domingo 8 no clube."
