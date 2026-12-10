"""Weekday abbreviations expand only with evidence of a weekday, and the
glued forms of "V. Exa." expand like the spaced ones, in both lects."""
import pytest

from tugaphone.text_normalization import expand_abbreviations, normalize_text

LECTS = ["pt-BR", "pt-PT"]
DAYS = [("seg.", "segunda-feira", "segundas-feiras"), ("ter.", "terça-feira", "terças-feiras"),
        ("qua.", "quarta-feira", "quartas-feiras"), ("qui.", "quinta-feira", "quintas-feiras"),
        ("sex.", "sexta-feira", "sextas-feiras"), ("sáb.", "sábado", "sábados"),
        ("dom.", "domingo", "domingos")]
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
    ("Fecha aos {a} de manhã.", "Fecha aos {p} de manhã."),
    ("Fecha às {a} de manhã.", "Fecha às {p} de manhã."),
    ("Fecha todos os {a} de manhã.", "Fecha todos os {p} de manhã."),
    ("Abre {a} e dom. à noite.", "Abre {n} e domingo à noite."),
    ("Vem cada {a} sem falta.", "Vem cada {n} sem falta."),
]
ROWS = [(f.format(a=a), e.format(n=n, p=p)) for a, n, p in DAYS for f, e in FRAMES]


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
    ("Fecha aos sáb. e dom.", "Fecha aos sábados e domingos."),
    ("Aberto todas as sex. e sáb. à noite.", "Aberto todas as sextas-feiras e sábados à noite."),
    ("Abre às sex.", "Abre às sextas-feiras."),
    ("Abre toda sex.", "Abre toda sexta-feira."),
    ("Vem cada sex.", "Vem cada sexta-feira."),
    ("Aula de seg. a sex.", "Aula de segunda-feira a sexta-feira."),
    ("Abre seg. às 11h.", "Abre segunda-feira às 11h."),
    ("Fecha as sex. e sáb.", "Fecha as sextas-feiras e sábados."),
    ("Aos sáb. ou dom. fecha", "Aos sábados ou domingos fecha"),
    ("Horário: seg. a sáb., 8h às 22h; dom. e feriados, 9h às 20h.",
     "Horário: segunda-feira a sábado, 8h às 22h; domingo e feriados, 9h às 20h."),
    ("Feriados e dom.: fechado", "Feriados e domingo: fechado"),
    ("Abre dom. ou feriado.", "Abre domingo ou feriado."),
    ("Chegou na sex. passada.", "Chegou na sexta-feira passada."),
    ("Na próxima ter. tem jogo.", "Na próxima terça-feira tem jogo."),
    ("Vejo você na qui. que vem.", "Vejo você na quinta-feira que vem."),
    ("Foi nesta qua. de manhã.", "Foi nesta quarta-feira de manhã."),
    ("No dom. passado choveu.", "No domingo passado choveu."),
    ("Foi no último sáb. do mês.", "Foi no último sábado do mês."),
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
    "Tel. 213 456 789 seg. a sex.", "Na ter. à noite eu vou.",
    "No ter. e não ter, ele escolheu ter.", "Na dom. passada choveu.", "Os dom. são bons.",
    "Na seg. fase começa.", "No qua. passado falei.", "Quero ter. Que feriados.",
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
