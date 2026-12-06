"""Honorific and plural abbreviations.

Expansions come from the Vocabulário Ortográfico da Língua Portuguesa of the
Academia das Ciências de Lisboa (abbreviation list: "Sr.ª" senhora, "V. Ex.ª"
Vossa Excelência, "S. Ex.ª" Sua Excelência, "Ex.mo"/"Ex.ma"
Excelentíssimo/Excelentíssima, "Dr.ª" Doutora, "Eng.ª" Engenheira, "prof.ª"
professora), and from two Ciberdúvidas answers that quote the vocabularies:
33650 (Carlos Rocha: "Srs.", "Sr.as", "VV. Ex.as", "V. Exas.", "Exmos.",
"Exmas.") and 15826 (D'Silvas Filho: "n.os" números, "Ex.as" Excelências).
"""
import pytest

from tugaphone.text_normalization import expand_abbreviations, normalize_text


@pytest.mark.parametrize("text,expected", [
    ("a Sr.ª Ana chegou", "a Senhora Ana chegou"),
    ("a Sr.ª disse que sim", "a Senhora disse que sim"),
    ("os Srs. Silva e Costa", "os Senhores Silva e Costa"),
    ("as Sr.as Costa e Lima", "as Senhoras Costa e Lima"),
    ("as Sras. Costa e Lima", "as Senhoras Costa e Lima"),
    ("V. Ex.ª sabe", "Vossa Excelência sabe"),
    ("V. Exa. sabe", "Vossa Excelência sabe"),
    ("Vv. Ex.as sabem", "Vossas Excelências sabem"),
    ("VV. Ex.as sabem", "Vossas Excelências sabem"),
    ("V. Ex.as sabem", "Vossas Excelências sabem"),
    ("V. Exas. sabem", "Vossas Excelências sabem"),
    ("S. Ex.ª o Presidente", "Sua Excelência o Presidente"),
    ("Ex.mo Senhor", "Excelentíssimo Senhor"),
    ("Ex.ma Senhora", "Excelentíssima Senhora"),
    ("Exmos. Senhores", "Excelentíssimos Senhores"),
    ("Exmas. Senhoras", "Excelentíssimas Senhoras"),
    ("a Dr.ª Marta", "a Doutora Marta"),
    ("a Eng.ª Rita", "a Engenheira Rita"),
    ("a Prof.ª Inês", "a Professora Inês"),
    ("os n.os 3 e 4", "os números 3 e 4"),
    ("os N.os 3 e 4", "os números 3 e 4"),
    # personal titles read the same before a lowercase word or at the end
    ("os Srs. deputados", "os Senhores deputados"),
    ("o Sr. presidente da câmara", "o Senhor presidente da câmara"),
    ("Caros Srs.,", "Caros Senhores,"),
    ("falei com o Dr.", "falei com o Doutor"),
    ("o Dr. disse que sim", "o Doutor disse que sim"),
    ("a Sra. diretora", "a Senhora diretora"),
    ("o Eng. responsável", "o Engenheiro responsável"),
    # trailing punctuation other than the abbreviation's own period
    ("Obrigado, V. Ex.ª, pela visita", "Obrigado, Vossa Excelência, pela visita"),
])
def test_expansion(text, expected):
    assert expand_abbreviations(text) == expected


def test_full_pipeline_numbers_after_plural_numero():
    assert normalize_text("os n.os 3 e 4", "pt-PT") == \
        "os números três e quatro"


@pytest.mark.parametrize("text,expected", [
    # rows these rules must leave as they were
    ("Sr. Silva chegou", "Senhor Silva chegou"),
    ("D. Afonso", "Dom Afonso"),
    ("a vitamina D. Depois", "a vitamina D. Depois"),
    ("a alínea D. Seguem", "a alínea D. Seguem"),
    ("o D. disse", "o D. disse"),
    ("nos dias de hoje", "nos dias de hoje"),
    ("a letra V. Depois", "a letra V. Depois"),
    ("o S. Pedro", "o S. Pedro"),
])
def test_guard_rows(text, expected):
    assert expand_abbreviations(text) == expected


# After a label noun, "D." is the letter that the noun labels, not the title
# "Dom" or "Dona", whatever capital word follows it.
@pytest.mark.parametrize("text", ["a vitamina D. Depois", "A vitamina D. Boa noite."])
def test_a_letter_after_its_label_noun_stays(text):
    assert normalize_text(text) == text


def test_regnal_numeral_after_dom_still_reads():
    assert normalize_text("D. João V reinou") == "Dom João Quinto reinou"


@pytest.mark.parametrize("text", [
    "DRECHSEL, D. As vantagens são claras.",
    "D. As vantagens são claras.",
    "D. O livro.",
])
def test_d_before_a_capitalised_article_stays_a_letter(text):
    # text_normalization.py says that alone "D." "is as often an initial or a letter".
    assert expand_abbreviations(text) == text


def test_d_before_a_feminine_name_still_reads_dona():
    assert expand_abbreviations("D. Maria chegou.") == "Dona Maria chegou."


@pytest.mark.parametrize("text", ["D. OS sistemas.", "D. AS vantagens."])
def test_d_before_an_article_in_capitals_stays_a_letter(text):
    assert expand_abbreviations(text) == text


@pytest.mark.parametrize("text, expected", [
    ("D. ANA chegou.", "Dona ANA chegou."),
    ("D. MARIA chegou.", "Dona MARIA chegou."),
    ("D. JOÃO chegou.", "Dom JOÃO chegou."),
    ("A D. ANA E O D. JOÃO", "A Dona ANA E O Dom JOÃO"),
])
def test_d_before_a_name_in_capitals_takes_the_name_gender(text, expected):
    assert expand_abbreviations(text) == expected
