"""pt-BR readings of units, abbreviations, acronyms, letter names, a postal
code and a month/year date (issues #635 and #636).

Expected strings are written by hand from the rules and sources cited next to
the tables in tugaphone/number_utils.py and tugaphone/text_normalization.py.
"""
import pytest

from tugaphone.text_normalization import expand_acronyms, normalize_text

BR = "pt-BR"
PT = "pt-PT"

ROWS = [
    ("O notebook tem 16 GB de memória.", "O notebook tem dezesseis gigabytes de memória."),
    ("O arquivo tem 250 MB.", "O arquivo tem duzentos e cinquenta megabytes."),
    ("O disco é de 1 TB.", "O disco é de um terabyte."),
    ("O processador é de 3,2 GHz.", "O processador é de três vírgula dois gigahertz."),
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
    ("A CPU tem 800 MHz e 2 kW.", "A cê pê u tem oitocentos megahertz e dois quilowatts."),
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


# pt-PT output of origin/dev, which these rows must keep.
PT_UNCHANGED = {
    "O notebook tem 16 GB.": "O notebook tem dezasseis GB.",
    "A fonte é de 65 W.": "A fonte é de sessenta e cinco W.",
    "Moro no apto. 31.": "Moro no apto. trinta e um.",
    "Contrato com a Silva Ltda.": "Contrato com a Silva Ltda.",
    "A equipe de TI.": "A equipe de TI.",
    "Tu gosta de ler H Q?": "Tu gosta de ler H Q?",
    "Disque 0800 agora.": "Disque 0800 agora.",
    "O CEP é 01310-100.": "O CEP é 01310 a cem.",
    'A tela é de 55" e 4K.': 'A tela é de cinquenta e cinco" e 4K.',
    "Obs.: nota": "Obs.: nota",
    "Ex.: nota": "Ex.: nota",
    "Use o LLM e o mp3 e o KM.": "Use o éle éle éme e o éme pê três e o capa éme.",
}


@pytest.mark.parametrize("text, spoken", PT_UNCHANGED.items())
def test_pt_pt_unchanged(text, spoken):
    assert normalize_text(text, PT) == spoken
