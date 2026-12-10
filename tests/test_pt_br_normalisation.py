"""pt-BR readings of units, abbreviations, acronyms, letter names, a postal
code and a month/year date (issues #635 and #636).

Expected strings are written by hand from the rules and sources cited next to
the tables in tugaphone/number_utils.py and tugaphone/text_normalization.py.
"""
import warnings

import pytest

from tugaphone.text_normalization import expand_acronyms, normalize_text

BR = "pt-BR"
PT = "pt-PT"

ROWS = [
    ("O notebook tem 16 GB de memória.", "O notebook tem dezesseis gigabytes de memória."),
    ("O arquivo tem 250 MB.", "O arquivo tem duzentos e cinquenta megabytes."),
    ("O disco é de 1 TB.", "O disco é de um terabyte."),
    ("O processador é de 3,2 GHz.", "O processador é de três vírgula dois giga-hertz."),
    ("A internet é de 300 Mbps.", "A internet é de trezentos megabits por segundo."),
    ("A bateria é de 5000 mAh.", "A bateria é de cinco mil miliampères-hora."),
    ("A tela tem 15,6 pol.", "A tela tem quinze vírgula seis polegadas."),
    ("A fonte é de 65 W.", "A fonte é de sessenta e cinco watts."),
    ("A tomada é de 220 V.", "A tomada é de duzentos e vinte volts."),
    ("A tomada é de 1 V.", "A tomada é de um volt."),
    ("A tela tem 1 pol e 2 pol.", "A tela tem uma polegada e duas polegadas."),
    ("O Ex.ª Senhor", "O Excelência Senhor"),
    ("Dado: 5 A", "Dado: cinco A"),
    ("A fonte é de 65W.", "A fonte é de sessenta e cinco watts."),
    ("O disco tem 16GB.", "O disco tem dezesseis gigabytes."),
    ("A CPU tem 800 MHz e 2 kW.", "A cê pê u tem oitocentos mega-hertz e dois quilowatts."),
    ('A tela mede 55" na diagonal.', "A tela mede cinquenta e cinco polegadas na diagonal."),
    ("A Profa. Lúcia corrigiu as provas.", "A Professora Lúcia corrigiu as provas."),
    ("Moro no apto. 31.", "Moro no apartamento trinta e um."),
    ("Fica no bl. B, 2º andar.", "Fica no bloco B, segundo andar."),
    ("Moro no bl. 3.", "Moro no bloco três."),
    ("Fale com o depto. financeiro.", "Fale com o departamento financeiro."),
    ("Contrato com a Silva Ltda.", "Contrato com a Silva limitada."),
    ("A empresa é a Positivo Tecnologia S.A.", "A empresa é a Positivo Tecnologia ésse á."),
    ("Obs.: guarde a nota fiscal.", "Observação: guarde a nota fiscal."),
    ("Ex.: reinicie o aparelho.", "Exemplo: reinicie o aparelho."),
    ("Tel. para contato: ramal 12.", "Telefone para contato: ramal doze."),
    ("A equipe de TI vai ajudar.", "A equipe de tê i vai ajudar."),
    ("Ligue o cabo HDMI na TV.", "Ligue o cabo agá dê eme i na tê vê."),
    ("O IPVA vence em janeiro.", "O i pê vê á vence em janeiro."),
    ("A tela é de 55\" e 4K.", "A tela é de cinquenta e cinco polegadas e quatro cá."),
    ("Disque 0800 para o suporte.", "Disque zero oitocentos para o suporte."),
    ("O CEP é 01310-100.", "O CEP é zero um três um zero um zero zero."),
    ("A garantia vence em 03/2028.", "A garantia vence em março de dois mil e vinte e oito."),
    ("Tu gosta de ler H Q?", "Tu gosta de ler agá quê?"),
    ("Você planeja fazer P H D.", "Você planeja fazer pê agá dê."),
]


@pytest.mark.parametrize("text, spoken", ROWS)
def test_pt_br_reading(text, spoken):
    assert normalize_text(text, BR) == spoken


def test_pt_br_letter_names():
    assert expand_acronyms("KM", BR) == "cá eme"
    assert expand_acronyms("NW", BR) == "ene dáblio"
    assert expand_acronyms("KM", PT) == "capa éme"
    assert expand_acronyms("NW", PT) == "éne dâblio"
    assert normalize_text("Veja o LLM e o mp3.", BR) == "Veja o éle éle eme e o eme pê três."


@pytest.mark.parametrize("text", [
    "E A Ana chegou", "O A da palavra", "A ia aprende",
    "Isso é W de V", "Obs. sem dois pontos", "PARA TI",
])
def test_pt_br_words_stay(text):
    assert normalize_text(text, BR) == text


def test_pt_br_a_ia_aprende():
    assert normalize_text("A IA aprende", BR) == "A i á aprende"


def test_pt_br_ex_ordinal_forms_unchanged():
    assert normalize_text("V. Ex.ª e Ex.mo", BR) == "Vossa Excelência e Excelentíssimo"


def test_quoted_number_is_not_an_inch_mark():
    assert normalize_text('Digite "5" agora', BR) == 'Digite "cinco" agora'


def test_unit_symbol_without_number_stays():
    assert normalize_text("Isso é W de V", BR) == "Isso é W de V"


@pytest.mark.parametrize("text, spoken", [
    ("A garantia vence em 03/2028.", "A garantia vence em março de dois mil e vinte e oito."),
    ("Vence em 12/2030.", "Vence em dezembro de dois mil e trinta."),
])
def test_month_year_both_lects(text, spoken):
    assert normalize_text(text, BR) == spoken
    assert normalize_text(text, PT) == spoken


# The pt-BR rules do not apply to pt-PT: it reads these forms as written, or as text2spoken reads them.
PT_UNCHANGED = {
    "O notebook tem 16 GB.": "O notebook tem dezasseis gigabytes.",
    "A fonte é de 65 W.": "A fonte é de sessenta e cinco watts.",
    "Moro no apto. 31.": "Moro no apto. trinta e um.",
    "Contrato com a Silva Ltda.": "Contrato com a Silva limitada.",
    "A equipe de TI.": "A equipe de TI.",
    "Disque 0800 agora.": "Disque 0800 agora.",
    "O CEP é 01310-100.": "O CEP é 01310 a cem.",
    'A tela é de 55" e 4K.': "A tela é de cinquenta e cinco polegadas e quatro capa.",
    "Obs.: nota": "Obs.: nota",
    "Ex.: nota": "Ex.: nota",
    "Use o LLM e o mp3 e o KM.": "Use o éle éle éme e o éme pê três e o capa éme.",
}


@pytest.mark.parametrize("text, spoken", PT_UNCHANGED.items())
def test_pt_pt_unchanged(text, spoken):
    assert normalize_text(text, PT) == spoken


@pytest.mark.parametrize("text", [
    'Vi o filme "Apollo 13" ontem.',
    'Ele nasceu "em 1990", segundo o registro.',
    'A lista: "item 1", "item 2".',
    'ele deu "de 1 a 2" a Maria',
])
def test_closing_quotation_mark_is_not_an_inch_mark(text):
    spoken = normalize_text(text, BR)
    assert "polegada" not in spoken
    assert spoken == normalize_text(text, PT)


@pytest.mark.parametrize("text, spoken", [
    ("Ângulo de 30° 15' 20\".", "Ângulo de 30° quinze' vinte\"."),
    ("Um tempo de 1' 30\".", "Um tempo de um' trinta\"."),
    ('casa 7" casa', "casa sete polegadas casa"),
    ('Tela de 6.7" nova.', "Tela de seis vírgula sete polegadas nova."),
])
def test_inch_mark_after_a_prime_or_in_text(text, spoken):
    assert normalize_text(text, BR) == spoken


@pytest.mark.parametrize("text, spoken", [
    ("Ligue 0800 123 4567.", "Ligue zero oitocentos um dois três quatro cinco seis sete."),
    ("Ligue para o 0800 701 2345 agora.", "Ligue para o zero oitocentos sete zero um dois três quatro cinco agora."),
    ("(0800) 123 4567", "zero oitocentos um dois três quatro cinco seis sete"),
    ("0800.123.4567", "zero oitocentos um dois três quatro cinco seis sete"),
    ("Ligue para 0800 7701234.", "Ligue para zero oitocentos sete sete zero um dois três quatro."),
    ("O valor é R$ 0800.", "O valor é oitocentos reais."),
])
def test_toll_free_prefix_keeps_the_digits_after_it(text, spoken):
    assert normalize_text(text, BR) == spoken


@pytest.mark.parametrize("text, spoken", [
    ("Celular 8GB/128GB.", "Celular oito gigabytes/cento e vinte e oito gigabytes."),
    ("Notebook 16GB/512GB SSD.", "Notebook dezesseis gigabytes/quinhentos e doze gigabytes SSD."),
    ("Bivolt 110V/220V.", "Bivolt cento e dez volts/duzentos e vinte volts."),
])
def test_slash_between_units(text, spoken):
    assert normalize_text(text, BR) == spoken


@pytest.mark.parametrize("text, spoken", [
    ("Bateria de 2000 mAh.", "Bateria de dois mil miliampères-hora."),
    ("Bateria de 4200 mAh.", "Bateria de quatro mil e duzentos miliampères-hora."),
    ("Bateria de 1 mAh.", "Bateria de um miliampère-hora."),
    ("Bateria de 200 mAh.", "Bateria de duzentos miliampères-hora."),
    ("Tem 1 GB e 200 GB e 2000 GB.", "Tem um gigabyte e duzentos gigabytes e dois mil gigabytes."),
    ("São 1 W, 200 W e 2000 W.", "São um watt, duzentos watts e dois mil watts."),
    ("São 1 V, 200 V e 2000 V.", "São um volt, duzentos volts e dois mil volts."),
    ("Tem 1 Hz e 2000 Hz.", "Tem um hertz e dois mil hertz."),
    ("Tem 1 kB e 2000 kB.", "Tem um quilobyte e dois mil quilobytes."),
    ("Tem 1 mA e 200 mA.", "Tem um miliampère e duzentos miliampères."),
    ("Tem 1 kHz e 2000 kHz.", "Tem um quilo-hertz e dois mil quilo-hertz."),
    ("Tem 1 Mbps e 2000 Mbps.", "Tem um megabit por segundo e dois mil megabits por segundo."),
    ("Tem 1 pol e 200 pol.", "Tem uma polegada e duzentas polegadas."),
    ("Consumiu 1 kWh e 2000 kWh.", "Consumiu um quilowatt-hora e dois mil quilowatts-hora."),
])
def test_unit_number_is_masculine_except_polegada(text, spoken):
    assert normalize_text(text, BR) == spoken


@pytest.mark.parametrize("text", [
    "o DL n.º 12/2020", "O Decreto-Lei n.º 10/2021 entrou em vigor.", "Edital 01/2025",
    "Portaria 10/2023", "Pregão Eletrônico nº 12/2024", "Processo 05/2021", "Turma 01/2025",
    "A proporção é de 10/2000.", "Escala 01/1000.",
])
def test_document_number_is_not_a_month_and_year(text):
    with pytest.warns(UserWarning, match="no reading for"):
        for lang in (BR, PT):
            assert normalize_text(text, lang) == (
                text.replace("n.º", "número").replace("nº", "número"))


@pytest.mark.parametrize("text, spoken", [
    ("vence em 03/2028", "vence em março de dois mil e vinte e oito"),
    ("Válido até 12/2030", "Válido até dezembro de dois mil e trinta"),
    ("De 03/2028 a 05/2028", "De março de dois mil e vinte e oito a maio de dois mil e vinte e oito"),
    ("Fatura de 11/2026", "Fatura de novembro de dois mil e vinte e seis"),
    ("A garantia de 03/2028", "A garantia de março de dois mil e vinte e oito"),
])
def test_month_and_year_after_a_date_word(text, spoken):
    assert normalize_text(text, BR) == spoken
    assert normalize_text(text, PT) == spoken


@pytest.mark.parametrize("text, spoken", [
    ("A TV de 55 pol. com HDMI chegou.", "A tê vê de cinquenta e cinco polegadas com agá dê eme i chegou."),
    ("A tela tem 55 pol.", "A tela tem cinquenta e cinco polegadas."),
    ("Você trabalha na Vale S.A.?", "Você trabalha na Vale ésse á?"),
    ("Ele trabalha na (Vale S.A.)", "Ele trabalha na (Vale ésse á)"),
    ("Ele é da Vale S.A.", "Ele é da Vale ésse á."),
    ("Pilha de 1.5 V.", "Pilha de um vírgula cinco volt."),
    ("O arquivo tem 1.5 MB.", "O arquivo tem um vírgula cinco megabyte."),
    ("O setor de TI, RH e marketing.", "O setor de tê i, RH e marketing."),
    ("PARA TI", "PARA TI"),
    ("Apto. 3, Depto. X e LTDA.", "apartamento três, departamento X e limitada."),
    ("As obs.: nenhuma.", "As obs.: nenhuma."),
])
def test_review_cases(text, spoken):
    assert normalize_text(text, BR) == spoken


def test_contact_routing_keeps_pt_br_abbreviations_portuguese():
    from tugaphone.text_normalization import stays_portuguese
    words = ["Silva", "Ltda."]
    assert stays_portuguese(words, 1, lang=BR)
    assert not stays_portuguese(words, 1, lang=PT)


@pytest.mark.parametrize("text", [
    "Ele está apto.", "Verifique se o aparelho está apto.", "O candidato foi considerado apto.",
    "Você já está apto. Pode seguir.", "O ALUNO ESTÁ APTO.",
])
def test_apto_at_a_sentence_end_is_the_adjective(text):
    assert normalize_text(text, BR) == text


@pytest.mark.parametrize("text, spoken", [
    ("Moro no apto. 302.", "Moro no apartamento trezentos e dois."),
    ("Apto. 12B", "apartamento doze bê"),
    ("apto. A", "apartamento A"),
])
def test_apto_before_a_label_is_apartamento(text, spoken):
    assert normalize_text(text, BR) == spoken


@pytest.mark.parametrize("text, spoken", [
    ("Alto-falantes 2 x 10 W.", "Alto-falantes dois vezes dez watts."),
    ("Memória 2 x 8 GB.", "Memória dois vezes oito gigabytes."),
    ("Memória 2 × 8 GB.", "Memória dois vezes oito gigabytes."),
    ("Fonte 100–240 V.", "Fonte cem a duzentos e quarenta volts."),
    ("Fonte 100—240 V.", "Fonte cem a duzentos e quarenta volts."),
    ("Fonte 100-240 V.", "Fonte cem a duzentos e quarenta volts."),
    ("Tela de 13–15 pol.", "Tela de treze a quinze polegadas."),
    ("Saída +5 V.", "Saída mais cinco volts."),
    ("Tem 1.000.000MB aqui.", "Tem um milhão de megabytes aqui."),
    ("Potência de 2.000.000 W.", "Potência de dois milhões de watts."),
    ('Tubo de 3/4".', 'Tubo de três quartos".'),
    ('Registro de 1/2".', 'Registro de um meio".'),
    ("Bateria de 5000mAh.", "Bateria de cinco mil miliampères-hora."),
])
def test_unit_number_reads_in_its_context(text, spoken):
    assert normalize_text(text, BR) == spoken


@pytest.mark.parametrize("text, spoken", [
    ("As Leis 10/2001 e 11/2003 foram revogadas.", "As Leis 10/2001 e 11/2003 foram revogadas."),
    ("Decretos-Leis n.º 10/2021 e 12/2021.", "Decretos-Leis número 10/2021 e 12/2021."),
    ("Editais 01/2025 e 02/2025.", "Editais 01/2025 e 02/2025."),
    ("Portarias 03/2019 a 05/2019.", "Portarias 03/dois mil e dezenove a 05/2019."),
    ("Processos 05/2021 e 06/2021 arquivados.", "Processos 05/2021 e 06/2021 arquivados."),
])
def test_second_document_number_is_not_a_month(text, spoken):
    with pytest.warns(UserWarning, match="no reading for"):
        assert normalize_text(text, BR) == spoken
        assert normalize_text(text, PT) == spoken.replace("dezenove", "dezanove")


def test_second_month_after_a_date_reads():
    spoken = "De março de dois mil e vinte e oito a maio de dois mil e vinte e oito"
    assert normalize_text("De 03/2028 a 05/2028", BR) == spoken
    assert normalize_text("De 03/2028 a 05/2028", PT) == spoken


@pytest.mark.parametrize("text, spoken", [
    ("Ligue 0800 24 horas por dia.", "Ligue zero oitocentos vinte e quatro horas por dia."),
    ("Ligue 0800 2 vezes.", "Ligue zero oitocentos duas vezes."),
    ("Ligue 0800 55 5555.", "Ligue zero oitocentos cinco cinco cinco cinco cinco cinco."),
])
def test_toll_free_prefix_before_a_short_number(text, spoken):
    assert normalize_text(text, BR) == spoken


@pytest.mark.parametrize("text, spoken", [
    ("Ligue 0800 123 4567 ou 4004 1234.",
     "Ligue zero oitocentos um dois três quatro cinco seis sete ou quatro zero zero quatro um dois três quatro."),
    ("Ligue 4004 1234 ou 0800 123 4567.",
     "Ligue quatro zero zero quatro um dois três quatro ou zero oitocentos um dois três quatro cinco seis sete."),
    ("Ligue 4004 1234.", "Ligue quatro zero zero quatro um dois três quatro."),
    ("SAC 0800 701 2345 e WhatsApp (11) 91234-5678.",
     "SAC zero oitocentos sete zero um dois três quatro cinco e WhatsApp um um nove um dois três quatro cinco seis sete oito."),
    ("Ligue (11) 3456-7890 ou 0800 123 4567.",
     "Ligue um um três quatro cinco seis sete oito nove zero ou zero oitocentos um dois três quatro cinco seis sete."),
    ("Ligue 0800 123 4567, 4004 1234 ou (11) 3456-7890.",
     "Ligue zero oitocentos um dois três quatro cinco seis sete, quatro zero zero quatro um dois três quatro"
     " ou um um três quatro cinco seis sete oito nove zero."),
])
def test_toll_free_number_beside_other_phone_numbers(text, spoken):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        assert normalize_text(text, BR) == spoken


@pytest.mark.xfail(strict=True, reason="a fraction before pol is left unread: 'três quartos de polegada' needs a fraction reader")
def test_fraction_of_an_inch():
    assert normalize_text("Tubo de 3/4 pol.", BR) == "Tubo de três quartos de polegada."


@pytest.mark.xfail(strict=True, reason="mAh after a product reads as the symbol: the number needs the masculine inside the product")
def test_mah_after_a_product():
    assert normalize_text("Bateria 2 x 2000 mAh.", BR) == "Bateria dois vezes dois mil miliampères-hora."


@pytest.mark.xfail(strict=True, reason="text2spoken drops 4004 when the first of two phone numbers is not a 0800 number")
def test_phone_number_before_toll_free_number():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        assert normalize_text("4004 1234 para capitais ou 0800 123 4567 para as demais regiões.", BR) == (
            "quatro zero zero quatro um dois três quatro para capitais ou "
            "zero oitocentos um dois três quatro cinco seis sete para as demais regiões.")


@pytest.mark.parametrize("text", [
    "Ele está apto. A prova foi fácil.", "Ele está apto. O médico confirmou.",
    "Ela não está apta, mas ele está apto. O médico confirmou.", "Ele está apto. E agora?",
    "Considerado apto. B é a nota dele.", "O aluno está apto. 3 colegas também.",
    "O candidato foi considerado apto. 12 vagas foram preenchidas.",
    "O paciente está apto. 2 dias depois teve alta.", "Ele está apto. 2024 será melhor.",
    "Ele mora no bl. A casa é grande.", "Mora no bl. Amanhã muda.",
])
def test_apto_and_bl_after_a_verb_stay(text):
    assert normalize_text(text, BR) == normalize_text(text, PT)


@pytest.mark.parametrize("text, spoken", [
    ("apto. 302", "apartamento trezentos e dois"),
    ("Apto. 12B", "apartamento doze bê"),
    ("apto. A", "apartamento A"),
    ("APTO. 302", "apartamento trezentos e dois"),
    ("Apto.: 302", "apartamento: trezentos e dois"),
    ("apto. (302)", "apartamento (trezentos e dois)"),
    ("Rua das Flores, 100, apto. 302", "Rua das Flores, cem, apartamento trezentos e dois"),
    ("Moro no apto. 31.", "Moro no apartamento trinta e um."),
    ("Bloco B, apto. 12", "Bloco B, apartamento doze"),
    ("Fica no bl. 3.", "Fica no bloco três."),
    ("Rua A, 10 - Apto. 21 - Centro.", "Rua A, dez - apartamento vinte e um - Centro."),
])
def test_apto_and_bl_before_a_label_expand(text, spoken):
    assert normalize_text(text, BR) == spoken


@pytest.mark.parametrize("text, spoken", [
    ("Bateria de 5.000 mAh.", "Bateria de cinco mil miliampères-hora."),
    ("Bateria de 10.000 mAh.", "Bateria de dez mil miliampères-hora."),
    ("Power bank de 20.000 mAh.", "Power bank de vinte mil miliampères-hora."),
    ("Bateria: 5.000 mAh", "Bateria: cinco mil miliampères-hora"),
    ("Bateria de 4.500 mAh e carregador de 67 W.",
     "Bateria de quatro mil e quinhentos miliampères-hora e carregador de sessenta e sete watts."),
    ("Bateria de 5.000mAh.", "Bateria de cinco mil miliampères-hora."),
    ("Power bank de 20.000mAh com carregamento rápido.",
     "Power bank de vinte mil miliampères-hora com carregamento rápido."),
    ("Bateria - 5000 mAh", "Bateria - cinco mil miliampères-hora"),
    ("- 5000 mAh", "- cinco mil miliampères-hora"),
    ("Bateria de 1000000 mAh.", "Bateria de um milhão de miliampères-hora."),
    ("Bateria de 1.000.000 mAh.", "Bateria de um milhão de miliampères-hora."),
])
def test_mah_thousands_and_list_dash(text, spoken):
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert normalize_text(text, BR) == spoken


@pytest.mark.parametrize("text, spoken", [
    ("Bivolt 50/60Hz.", "Bivolt 50/60Hz."),
    ("Memória 8/16GB.", "Memória 8/16GB."),
    ("Entrada 100-240V, 50/60Hz.", "Entrada cem a duzentos e quarenta volts, 50/60Hz."),
])
def test_unit_after_a_fraction_stays_unread(text, spoken):
    with pytest.warns(UserWarning, match="no reading for"):
        assert normalize_text(text, BR) == spoken


@pytest.mark.parametrize("text, spoken", [
    ("Ligue 0800 0123.", "Ligue zero oito zero zero zero um dois três."),
    ("Ligue 0800 0800.", "Ligue zero oito zero zero zero oito zero zero."),
    ("Tel.: (11) 0800-1234.", "Telefone: um um zero oito zero zero um dois três quatro."),
])
def test_toll_free_inside_another_phone_shape_keeps_the_digits(text, spoken):
    assert normalize_text(text, BR) == spoken


@pytest.mark.parametrize("text, spoken", [
    ("apto. 302", "apartamento trezentos e dois"),
    ("Apto. 12B", "apartamento doze bê"),
    ("APTO. 302", "apartamento trezentos e dois"),
    ("Apto.: 302", "apartamento: trezentos e dois"),
    ("apto. (302)", "apartamento (trezentos e dois)"),
    ("Rua das Flores, 100, apto. 302", "Rua das Flores, cem, apartamento trezentos e dois"),
    ("Bloco B, apto. 12", "Bloco B, apartamento doze"),
    ("Rua A, 10 - Apto. 21 - Centro.", "Rua A, dez - apartamento vinte e um - Centro."),
    ("Moro no apto. 31.", "Moro no apartamento trinta e um."),
    ("Entregar no apto. 45 do bloco 2.", "Entregar no apartamento quarenta e cinco do bloco dois."),
    ("Endereço\nApto. 302\nBl. B", "Endereço apartamento trezentos e dois bloco B"),
    ("Ligue 0800 24 horas por dia.", "Ligue zero oitocentos vinte e quatro horas por dia."),
    ("Ligue 0800 7 dias por semana.", "Ligue zero oitocentos sete dias por semana."),
    ("Ligue (SAC) 0800 123 4567.", "Ligue (SAC) zero oitocentos um dois três quatro cinco seis sete."),
])
def test_review_five_rows_that_expand(text, spoken):
    assert normalize_text(text, BR) == spoken


# text2spoken reads "Apto." before a number as a flat: its docs state the limit.
_APTO_BEFORE_A_NUMBER = pytest.mark.xfail(strict=True, reason="the adjective Apto. before a number reads as apartamento")


@pytest.mark.parametrize("text, spoken", [
    ('Ele está saudável e apto. 2 semanas depois voltou ao trabalho.', 'Ele está saudável e apto. duas semanas depois voltou ao trabalho.'),
    ('Fui considerado apto e apto. 2 dias depois voltei.', 'Fui considerado apto e apto. dois dias depois voltei.'),
    ('Declaro o paciente são e apto. 15 de março de 2024.', 'Declaro o paciente são e apto. quinze de março de dois mil e vinte e quatro.'),
    ('Ele está saudável e apto. 3 colegas também.', 'Ele está saudável e apto. três colegas também.'),
    ('O candidato pode ser inapto ou apto. 2 médicos decidem.', 'O candidato pode ser inapto ou apto. dois médicos decidem.'),
    ('Não tem nada de apto. 5 minutos depois desistiu.', 'Não tem nada de apto. cinco minutos depois desistiu.'),
    ('Ele está forte, saudável, apto. 3 dias depois voltou.', 'Ele está forte, saudável, apto. três dias depois voltou.'),
    ('Resultado: apto. 2 candidatos foram reprovados.', 'Resultado: apto. dois candidatos foram reprovados.'),
    pytest.param('Resultado: Apto. 12 candidatos aguardam.', 'Resultado: Apto. doze candidatos aguardam.', marks=_APTO_BEFORE_A_NUMBER),
    ('Parecer - apto. 3 restrições foram retiradas.', 'Parecer - apto. três restrições foram retiradas.'),
    ('Parecer – apto. 3 restrições foram retiradas.', 'Parecer – apto. três restrições foram retiradas.'),
    ('Ele está apto; apto. 3 vezes confirmado.', 'Ele está apto; apto. três vezes confirmado.'),
    pytest.param('Apto. 3 dias depois voltou ao trabalho.', 'Apto. três dias depois voltou ao trabalho.', marks=_APTO_BEFORE_A_NUMBER),
    pytest.param('Apto. 2024 será melhor.', 'Apto. dois mil e vinte e quatro será melhor.', marks=_APTO_BEFORE_A_NUMBER),
    ('(apto. 3 dias depois voltou)', '(apto. três dias depois voltou)'),
    ('Ele saiu do bl. 2 horas depois.', 'Ele saiu do bl. duas horas depois.'),
    ('Entregar em apto. 45 do bloco 2.', 'Entregar em apto. quarenta e cinco do bloco dois.'),
    ('Ele está apto. A prova foi fácil.', 'Ele está apto. A prova foi fácil.'),
    ('Ligue 0800 1234.', 'Ligue zero oito zero zero um dois três quatro.'),
    ('Ligue 0800 123.', 'Ligue zero oito zero zero um dois três.'),
    ('Ligue 0800 12345.', 'Ligue zero oito zero zero um dois três quatro cinco.'),
    ('Ligue 0800 12 34.', 'Ligue zero oito zero zero um dois três quatro.'),
    ('Ligue 0800 99 99.', 'Ligue zero oito zero zero nove nove nove nove.'),
    ('Ligue 0800 2024.', 'Ligue zero oito zero zero dois zero dois quatro.'),
    ('Ligue 0800 24-7.', 'Ligue zero oito zero zero dois quatro sete.'),
    ('Ligue 0800 100 vezes.', 'Ligue zero oito zero zero um zero zero vezes.'),
])
def test_review_five_rows_read_as_dev(text, spoken):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        assert normalize_text(text, BR) == spoken


LETTER_RUN_ROWS = [
    ("Meu nome se escreve A R T U R.", "Meu nome se escreve á érre tê u érre."),
    ("Ansioso se soletra A N S I O S O.", "Ansioso se soletra á ene ésse i ó ésse ó."),
    ("Ele foi morar nos E U A ano passado.", "Ele foi morar nos é u á ano passado."),
    ("O que disse a O M S sobre o uso de mascaras.", "O que disse a ó eme ésse sobre o uso de mascaras."),
    ("Você acha que a U E ainda é importante?", "Você acha que a u é ainda é importante?"),
    ("A O A B retirou a queixa.", "A ó á bê retirou a queixa."),
    ("O P C caiu.", "O pê cê caiu."),
    ("A U F M G é uma ótima universidade.", "A u éfe eme gê é uma ótima universidade."),
    ("O H C G é muito longe.", "O agá cê gê é muito longe."),
    ("ELA E O P C VIU.", "ELA E O pê cê VIU."),
    ("Escaneie o código Q R.", "Escaneie o código quê érre."),
    ("Mora na R. das Flores.", "Mora na Rua das Flores."),
    ("R. Augusta, 100", "Rua Augusta, cem"),
    ("A R. das Flores é longa.", "A Rua das Flores é longa."),
    ("A fruta se soletra C Ô C O.", "A fruta se soletra cê Ô cê ó."),
    ("É A hora.", "É A hora."),
]


@pytest.mark.parametrize("text, spoken", LETTER_RUN_ROWS)
def test_pt_br_letter_runs(text, spoken):
    assert normalize_text(text, BR) == spoken


# pt-PT spells the same runs, with its own letter names (éme, éne, capa).
LETTER_RUN_PT = {
    'Meu nome se escreve A R T U R.': 'Meu nome se escreve á érre tê u érre.',
    'Ansioso se soletra A N S I O S O.': 'Ansioso se soletra á éne ésse i ó ésse ó.',
    'Ele foi morar nos E U A ano passado.': 'Ele foi morar nos é u á ano passado.',
    'O que disse a O M S sobre o uso de mascaras.': 'O que disse a ó éme ésse sobre o uso de mascaras.',
    'Você acha que a U E ainda é importante?': 'Você acha que a u é ainda é importante?',
    'A O A B retirou a queixa.': 'A ó á bê retirou a queixa.',
    'O P C caiu.': 'O pê cê caiu.',
    'A U F M G é uma ótima universidade.': 'A u éfe éme gê é uma ótima universidade.',
    'O H C G é muito longe.': 'O agá cê gê é muito longe.',
    'ELA E O P C VIU.': 'ELA E O pê cê VIU.',
    'Escaneie o código Q R.': 'Escaneie o código quê érre.',
    'Mora na R. das Flores.': 'Mora na Rua das Flores.',
    'R. Augusta, 100': 'Rua Augusta, cem',
    'A R. das Flores é longa.': 'A Rua das Flores é longa.',
    'A fruta se soletra C Ô C O.': 'A fruta se soletra cê Ô cê ó.',
    'É A hora.': 'É A hora.',
}


@pytest.mark.parametrize("text, spoken", LETTER_RUN_PT.items())
def test_pt_pt_letter_runs(text, spoken):
    assert normalize_text(text, PT) == spoken


# Title-case titles, all-caps text with numbers and street names after a letter read as on origin/dev.
AS_ON_DEV = {
    'Assisti A Bela E A Fera ontem.': ('Assisti A Bela E A Fera ontem.', 'Assisti A Bela E A Fera ontem.'),
    'Li O Velho E O Mar na escola.': ('Li O Velho E O Mar na escola.', 'Li O Velho E O Mar na escola.'),
    'Harry Potter E A Pedra Filosofal é o primeiro livro.': ('Harry Potter E A Pedra Filosofal é o primeiro livro.', 'Harry Potter E A Pedra Filosofal é o primeiro livro.'),
    'Maria E O João.': ('Maria E O João.', 'Maria E O João.'),
    'Plano A E O Plano B.': ('Plano A E O Plano B.', 'Plano A E O Plano B.'),
    'Voltou A O Trabalho.': ('Voltou A O Trabalho.', 'Voltou A O Trabalho.'),
    'Foi A A Escola.': ('Foi A A Escola.', 'Foi A A Escola.'),
    'EM 2020 E A CRISE CHEGOU.': ('EM dois mil e vinte E A CRISE CHEGOU.', 'EM dois mil e vinte E A CRISE CHEGOU.'),
    'VENDAS EM 2024 E O FUTURO DO VAREJO.': ('VENDAS EM dois mil e vinte e quatro E O FUTURO DO VAREJO.', 'VENDAS EM dois mil e vinte e quatro E O FUTURO DO VAREJO.'),
    'DESCONTO DE 10% E A TAXA ZERO.': ('DESCONTO DE dez por cento E A TAXA ZERO.', 'DESCONTO DE dez por cento E A TAXA ZERO.'),
    'PROMOÇÃO — E A FESTA CONTINUA.': ('PROMOÇÃO — E A FESTA CONTINUA.', 'PROMOÇÃO — E A FESTA CONTINUA.'),
    'R$ 10 E A TAXA.': ('dez reais E A TAXA.', 'dez reais E A TAXA.'),
    'EM 2020 E O P T GANHOU': ('EM dois mil e vinte E O pê tê GANHOU', 'EM dois mil e vinte E O pê tê GANHOU'),
    'Mora no Bloco A R. das Flores.': ('Mora no Bloco A Rua das Flores.', 'Mora no Bloco A Rua das Flores.'),
    # a block or lot letter before "R." and a street name: "R." is "Rua"
    'Quadra B R. Sete.': ('Quadra B Rua Sete.', 'Quadra B Rua Sete.'),
    'Bloco C R. Augusta.': ('Bloco C Rua Augusta.', 'Bloco C Rua Augusta.'),
    'Apto 12 B R. Augusta.': ('Apto doze B Rua Augusta.', 'Apto doze B Rua Augusta.'),
    'Vila A R. Um.': ('Vila A Rua Um.', 'Vila A Rua Um.'),
    'Casa E R. Dois.': ('Casa E Rua Dois.', 'Casa E Rua Dois.'),
    'Bloco F R. Três, apto 2.': ('Bloco F Rua Três, apto dois.', 'Bloco F Rua Três, apto dois.'),
    'Ed. Sol Bloco B R. Bahia, 45.': ('Ed. Sol Bloco B Rua Bahia, quarenta e cinco.', 'Ed. Sol Bloco B Rua Bahia, quarenta e cinco.'),
    'Fica no Bloco B R. Sete, perto da escola.': ('Fica no Bloco B Rua Sete, perto da escola.', 'Fica no Bloco B Rua Sete, perto da escola.'),
    'Moro na Quadra B R. Sete.': ('Moro na Quadra B Rua Sete.', 'Moro na Quadra B Rua Sete.'),
    'O código Q R. Depois veja.': ('O código Q Rua Depois veja.', 'O código Q Rua Depois veja.'),
    'Lote B R. das Palmeiras, 30.': ('Lote B Rua das Palmeiras, trinta.', 'Lote B Rua das Palmeiras, trinta.'),
    'Casa A R. 15 de Novembro.': ('Casa A Rua quinze de novembro.', 'Casa A Rua quinze de novembro.'),
}


@pytest.mark.parametrize("text, spoken", AS_ON_DEV.items())
def test_ordinary_text_reads_as_on_dev(text, spoken):
    assert normalize_text(text, BR) == spoken[0]
    assert normalize_text(text, PT) == spoken[1]


@pytest.mark.xfail(strict=True, reason="a letter before an abbreviation with a capitalised word after it keeps the run reading")
@pytest.mark.parametrize("text, spoken", [
    ("Ala B D. Pedro II.", "Ala B Dom Pedro Segundo."),
    ("Letra B V. Exa. sabe.", "Letra B Vossa Excelência sabe."),
])
def test_letter_before_an_honorific_abbreviation(text, spoken):
    assert normalize_text(text, BR) == spoken
