"""Weekday abbreviations expand only with evidence of a weekday, and the
glued forms of "V. Exa." expand like the spaced ones, in both lects."""
import pytest

from tugaphone.text_normalization import expand_abbreviations, normalize_text

LECTS = ["pt-BR", "pt-PT"]
DAYS = [("seg.", "segunda-feira", "segundas-feiras", "f"), ("ter.", "terça-feira", "terças-feiras", "f"),
        ("qua.", "quarta-feira", "quartas-feiras", "f"), ("qui.", "quinta-feira", "quintas-feiras", "f"),
        ("sex.", "sexta-feira", "sextas-feiras", "f"), ("sáb.", "sábado", "sábados", "m"),
        ("dom.", "domingo", "domingos", "m")]
GENDER = {"f": {"to": "toda", "ao": "às", "Ao": "Às", "all": "todas as"}, "m": {"to": "todo", "ao": "aos", "Ao": "Aos", "all": "todos os"}}
# Each frame is evidence of a weekday: a partner (b); a day number or a time after an
# abbreviation that opens its clause (c); a list word of the gender of the day (d).
FRAMES = [
    ("Aberto de {a} a sáb.", "Aberto de {n} a sábado."),
    ("Fecha {a}, sáb. e feriados.", "Fecha {n}, sábado e feriados."),
    ("{A} (8) às nove.", "{N} (8) às nove."),
    ("Ele foi. {A} dia 8 cedo.", "Ele foi. {N} dia 8 cedo."),
    ("Festa na rua. {A} 8 de dezembro.", "Festa na rua. {N} 8 de dezembro."),
    ("Fecha ({a} às 11h).", "Fecha ({n} às 11h)."),
    ("Abre {to} {a}", "Abre {to} {n}."),
    ("Fecha {ao} {a} de manhã.", "Fecha {ao} {p} de manhã."),
    ("Fecha {all} {a} de manhã.", "Fecha {all} {p} de manhã."),
    ("Vem cada {a}", "Vem cada {n}."),
    ("{Ao} {a}, a loja fecha.", "{Ao} {p}, a loja fecha."),
    ("Abre {a} e dom. à noite.", "Abre {n} e domingo à noite."),
]
ROWS = [(f.format(a=a, A=a.capitalize(), **GENDER[g]), e.format(n=n, N=n.capitalize(), p=p, **GENDER[g]))
        for a, n, p, g in DAYS for f, e in FRAMES if not (a == "seg." and "cada" in f)]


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
    ("Qui. 12/12 tem reunião.", "Quinta-feira 12/12 tem reunião."),
    ("Qua. 15h: reunião.", "Quarta-feira 15h: reunião."),
    ("Seg. 10h, ter. 11h e qua. 12h.", "Segunda-feira 10h, terça-feira 11h e quarta-feira 12h."),
    ("Horário: seg. a sex. 9h; sáb. 10h; dom. 11h.",
     "Horário: segunda-feira a sexta-feira 9h; sábado 10h; domingo 11h."),
    ("Cada seg. e qua. conta.", "Cada segunda-feira e quarta-feira conta."),
    ("Abre às seg.", "Abre às segundas-feiras."),
    ("Fecha aos dom.", "Fecha aos domingos."),
    ("Gravei 30 seg. e sáb. foi legal.", "Gravei 30 seg. e sábado foi legal."),
    ("Aos dom. a loja abre às 10h.", "Aos domingos a loja abre às 10h."),
    ("Aos dom., a loja fecha.", "Aos domingos, a loja fecha."),
    ("Abre às sex. das 9h às 18h.", "Abre às sextas-feiras das 9h às 18h."),
    ("Na última qua. feira.", "Na última quarta feira."),
    ("Abre toda sex.", "Abre toda sexta-feira."),
    ("Vem cada sex.", "Vem cada sexta-feira."),
    ("Aula de seg. a sex.", "Aula de segunda-feira a sexta-feira."),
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
    "Horário: sex. às 11h.", "Reunião, qui. 15h.",
    "É bom querer e ter. 10h chega o ônibus.", "Ele tem voz e dom. 8/12 é o show.",
    "Ele tem fé e dom. às 9h canta.", "Talento e dom. 5 de maio estreia.",
    "Ele quer poder e ter. dia 5 sai.", "Quero ter ou ter. 10h decide.", "Quero, ter. 10h é tarde.",
    "Não sei: ter. 10h é a hora.", "Vou ter, ter. (1) ver nota.", "Cada seg. a mais conta.",
    "Cada seg. ou minuto conta.", "Cada seg. e cada min. contam.", "Cada seg., cada minuto.",
    "30 seg. e 20 seg. depois", "Espere 30 seg. às 10h", "Fecha dom. (8) seg.",
    "Abre nos seg.", "Abre aos seg.", "Fecha às dom.", "Fecha nas dom.",
    "Eu podia ter. Às 9h saio.", "Ele vai ter. Às 11h começa a reunião.", "É bom ter. 8/12 é o prazo.",
    "É bom ter. 10h é o horário.", "Ele vai ter. 5 de maio é o dia.", "Quero ter. dia 5 volto.",
    "Pena não ter. (1) Ver nota.", "Perdi meu dom. 10h é tarde.", "Que dom. Às 9h ele canta.",
    "Recebeu o dom. (8) Leia o salmo.", "Leia nos seg. artigos.", "Veja todas as seg. páginas.",
    "Nas seg. linhas há erros.", "Cada seg. conta.", "Nos dom. espirituais.",
    "Todos os dom. do Espírito.", "Aos dom. de Deus agradeço.", "Aos dom. abrimos.",
    "Reunião sex. 15h.", "Abre seg. às 11h.", "Leia seg. importa.", "Ganhei um dom. E feriados ganhei.",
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


@pytest.mark.xfail(strict=True, reason='"dom." for "dons" before a link word reads as Sundays')
def test_dons_before_a_link_word():
    assert expand_abbreviations("Aos dom. e talentos dele.", "pt-BR") == "Aos dom. e talentos dele."
