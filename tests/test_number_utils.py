"""Tests for tugaphone.number_utils public API."""
import re
import warnings

import pytest
from text2spoken import normalize

from text2spoken import GrammaticalGender

from tugaphone.number_utils import UnreadFormWarning, noun_genders, normalize_numbers, read_number_pairs

from tests.text2spoken_gaps import SCALE_PAIR


class TestNormalizeNumbers:
    def test_cardinal_feminine(self):
        assert normalize_numbers("vou comprar 1 casa") == "vou comprar uma casa"

    def test_cardinal_masculine(self):
        assert normalize_numbers("vou adotar 1 cão") == "vou adotar um cão"

    def test_cardinal_two_feminine(self):
        assert normalize_numbers("comprei 2 casas") == "comprei duas casas"

    @pytest.mark.parametrize("text,expected", [
        # tugalex gives these words no gender, so the number keeps the default
        ("Paguei 300 ainda ontem.", "Paguei trezentos ainda ontem."),
        ("Tenho 2 mas não chegam.", "Tenho dois mas não chegam."),
        # an mf noun whose usual sense is feminine (owner ruling: banana is f)
        ("Comprei 2 bananas.", "Comprei duas bananas."),
    ])
    def test_number_gender_follows_tugalex(self, text, expected):
        assert normalize_numbers(text, "pt-PT") == expected

    @pytest.mark.parametrize("text,expected", [
        # a counted noun before the next number keeps its gender (#520)
        ("1 mãe 2 filhos", "uma mãe dois filhos"),
        ("1 mãe, 2 filhos", "uma mãe, dois filhos"),
        ("2 mães 3 filhos", "duas mães três filhos"),
        # a feminine noun before a final number, or before a number that
        # counts a noun of the other gender (#531)
        ("1 mãe 2", "uma mãe dois"),
        ("1 mãe 2 1 filho", "uma mãe dois um filho"),
        ("2 vezes 3 maçãs", "duas vezes três maçãs"),
        # "vezes" between two numbers is multiplication: "dois vezes dois são
        # quatro" (Priberam DLPO, "vezes")
        ("2 vezes 2", "dois vezes dois"),
        ("2 vezes 2 são 4", "dois vezes dois são quatro"),
    ])
    def test_noun_before_a_number(self, text, expected):
        assert normalize_numbers(text, "pt-PT") == expected

    @pytest.mark.parametrize("lang", ["pt-PT", "pt-BR"])
    def test_noun_between_numbers_without_link(self, lang):
        # only a word of text2spoken's number_links joins two numbers (#536);
        # "um"/"dois" agree with the noun they count (Cunha & Cintra 2017, p. 384)
        assert normalize_numbers("1 pai 2 mães 3", lang) == "um pai duas mães três"

    @pytest.mark.parametrize("text,expected", [
        # "são" is a verb before a number that counts no noun
        ("2 vezes 2 são 4", {"vezes": "f"}),
        # "a" and "as" are determiners, which text2spoken reads from its own table
        ("a 2 horas", {"horas": "f"}),
        ("as 3 casas", {"casas": "f"}),
        ("1 mãe 2 filhos", {"mãe": "f", "filhos": "m"}),
        ("2 mil pessoas", {"pessoas": "f"}),
        ("1 mãe 2", {"mãe": "f"}),
        ("1 mãe 2 1 filho", {"mãe": "f", "filho": "m"}),
        ("São 3 horas e as crianças comem 2 maçãs", {"horas": "f", "maçãs": "f"}),
    ])
    def test_noun_genders_only_counted_words(self, text, expected):
        genders = {"m": GrammaticalGender.MASCULINE, "f": GrammaticalGender.FEMININE}
        assert dict(noun_genders(text)["pt"]) == {w: genders[g] for w, g in expected.items()}

    def test_cardinal_pt_vs_br_nineteen(self):
        assert normalize_numbers("tem 19 anos", lang="pt-PT") == "tem dezanove anos"
        assert normalize_numbers("tem 19 anos", lang="pt-BR") == "tem dezenove anos"

    def test_strict_false_leaves_unparseable(self):
        # a bare letter-only token is left as-is with strict=False
        result = normalize_numbers("abc", strict=False)
        assert result == "abc"

    def test_no_numeric_token_unchanged(self):
        assert normalize_numbers("o gato dorme") == "o gato dorme"

    def test_ordinal_feminine_indicator(self):
        assert normalize_numbers("1ª vez") == "primeira vez"

    def test_ordinal_masculine_indicator(self):
        assert normalize_numbers("1º lugar") == "primeiro lugar"

    def test_ordinal_feminine_indicator_second(self):
        assert normalize_numbers("2ª vez") == "segunda vez"

    def test_ordinal_masculine_indicator_second(self):
        assert normalize_numbers("2º lugar") == "segundo lugar"

    def test_ordinal_larger_number(self):
        assert normalize_numbers("10ª posição") == "décima posição"

    def test_trailing_period_glued(self):
        # "custa 25." -> the period stays glued to the spelled number
        assert normalize_numbers("custa 25.") == "custa vinte e cinco."

    def test_trailing_comma_glued(self):
        # "sala 2" is a label numeral, so it stays "dois" whatever follows
        # (Gulbenkian Gramática do Português via Ciberdúvidas 33468).
        assert normalize_numbers("sala 2, porta 4") == "sala dois, porta quatro"

    def test_trailing_exclamation_glued(self):
        assert normalize_numbers("ganhei 5!") == "ganhei cinco!"

    def test_full_clock_pipeline_no_space_before_final_period(self):
        # Regression for #116: "16:54." must not become "16 e 54 ."
        result = normalize_numbers("Reunião às 9:05, sala 2.", "pt-PT")
        assert result == "Reunião às nove e cinco, sala dois."


class TestLabelNumeralGender:
    """A cardinal after a singular head noun is a label and is invariable.

    Sources: Cunha & Cintra and the Gulbenkian Gramática do Português, as
    quoted by Ciberdúvidas 33468 and 33527. A cardinal that quantifies a noun
    still agrees with it.
    """

    @pytest.mark.parametrize("text,expected", [
        # rows from issue #133
        ("o artigo 1 da lei", "o artigo um da lei"),
        ("o número 1 da alínea", "o número um da alínea"),
        ("o número 2 da lista", "o número dois da lista"),
        # feminine heads: "na página dois", "página duzentos e um"
        ("na página 2 da revista", "na página dois da revista"),
        ("a página 201 da obra", "a página duzentos e um da obra"),
        ("na folha 2 da ata", "na folha dois da ata"),
        ("o capítulo 2 da obra", "o capítulo dois da obra"),
        ("o artigo 22 da lei", "o artigo vinte e dois da lei"),
        ("o artigo 200 da lei", "o artigo duzentos da lei"),
        # "das" is a function word, not the noun the numeral counts
        ("o artigo 2 das disposições", "o artigo dois das disposições"),
        ("o n.º 2 da lista", "o número dois da lista"),
        ("Artigo 1 da lei", "Artigo um da lei"),
    ])
    def test_label_numeral_is_invariable(self, text, expected):
        assert normalize_numbers(text) == expected

    @pytest.mark.parametrize("text,expected", [
        # º spells the masculine ending: "1.º" is "primeiro"
        ("o artigo 1º da lei", "o artigo primeiro da lei"),
        ("o 2º da lista", "o segundo da lista"),
    ])
    def test_masculine_ordinal_marker(self, text, expected):
        assert normalize_numbers(text) == expected

    @pytest.mark.parametrize("text,expected", [
        # a quantifying cardinal agrees with the noun it counts
        ("vou comprar 2 casas", "vou comprar duas casas"),
        ("comprei 1 casa", "comprei uma casa"),
        ("tenho 2 cães", "tenho dois cães"),
        ("na sala 2 pessoas esperam", "na sala duas pessoas esperam"),
        # with a plural head the cardinal agrees: "a páginas vinte e uma"
        ("a páginas 21 da obra", "a páginas vinte e uma da obra"),
        # ordinals inflect: "página primeira"
        ("na página 1ª do livro", "na página primeira do livro"),
        ("a 1ª página", "a primeira página"),
        ("a página 1 do livro", "a página um do livro"),
        # the number counts the feminine "horas"
        ("são 2 da tarde", "são duas da tarde"),
        ("custa 25.", "custa vinte e cinco."),
    ])
    def test_unaffected_rows(self, text, expected):
        assert normalize_numbers(text) == expected


class TestCountedNounGender:
    """A cardinal agrees with the gender of the noun it counts.

    The expected genders do not come from tugaphone. Each noun has the same
    gender in MorphoBr (LR-POR/MorphoBr, nouns/*.dict, +F or +M) and, for
    "tarde" and "planeta", which MorphoBr lists without a gender, in the
    Gender feature of the UD Portuguese-Bosque treebank. "um"/"uma",
    "dois"/"duas" and the hundreds take the gender of the noun.
    """

    @pytest.mark.parametrize("text,expected", [
        # feminine nouns that do not end in -a
        ("1 lei", "uma lei"),
        ("2 leis", "duas leis"),
        ("um número 2 vezes maior", "um número duas vezes maior"),
        ("1 vez", "uma vez"),
        ("200 vezes", "duzentas vezes"),
        ("1 mãe", "uma mãe"),
        ("1 flor", "uma flor"),
        ("1 cor", "uma cor"),
        ("1 luz", "uma luz"),
        ("1 nação", "uma nação"),
        ("2 nações", "duas nações"),
        ("1 ponte", "uma ponte"),
        ("1 tarde", "uma tarde"),
        ("1 lei.", "uma lei."),
        # masculine nouns that end in -a
        ("1 dia", "um dia"),
        ("2 dias", "dois dias"),
        ("1 mapa", "um mapa"),
        ("1 problema", "um problema"),
        ("2 problemas", "dois problemas"),
        ("2 sistemas", "dois sistemas"),
        ("1 clima", "um clima"),
        ("1 programa", "um programa"),
        ("1 planeta", "um planeta"),
        # a masculine article decides for a noun of both genders
        ("os 2 artistas", "os dois artistas"),
        # "a" before a masculine noun is the preposition, not the article
        ("estamos a 2 dias do fim", "estamos a dois dias do fim"),
    ])
    def test_listed_gender(self, text, expected):
        assert normalize_numbers(text) == expected

    @pytest.mark.parametrize("text,expected", [
        ("2 casas", "duas casas"),
        ("1 imagem", "uma imagem"),
        ("1 hora", "uma hora"),
        ("2 cães", "dois cães"),
        ("o artigo 1 da lei", "o artigo um da lei"),
        ("a 1.ª vez", "a primeira vez"),
        ("a 1ª vez", "a primeira vez"),
        ("o 1º dia", "o primeiro dia"),
        ("as 2 artistas", "as duas artistas"),
        # the number counts the feminine "horas"
        ("são 2 da tarde", "são duas da tarde"),
        # "vezes" between two numbers is the multiplication sign
        # Priberam DLPO "vezes": "dois vezes dois são quatro"
        ("2 vezes 2 são 4", "dois vezes dois são quatro"),
    ])
    def test_unchanged_rows(self, text, expected):
        assert normalize_numbers(text) == expected

    @pytest.mark.parametrize("text,expected", [
        # the number counts "vezes"; "o" belongs to "campeão"
        ("o 2 vezes campeão", "o duas vezes campeão"),
        ("a 2 metros", "a dois metros"),
        # an article still decides for a noun of both genders
        ("os 2 artistas", "os dois artistas"),
        ("as 2 artistas", "as duas artistas"),
    ])
    def test_single_gender_noun_beats_article(self, text, expected):
        assert normalize_numbers(text) == expected

    @pytest.mark.parametrize("text,expected", [
        # both numbers of a range agree with the noun after the second
        ("de 1 a 2 dias", "de um a dois dias"),
        ("1 a 2 dias", "um a dois dias"),
        ("das 2 às 3 horas", "das duas às três horas"),
        ("entre 1 e 2 dias", "entre um e dois dias"),
        ("de 1 a 2", "de um a dois"),
        ("3 a 2", "três a dois"),
    ])
    def test_range_agrees_with_final_noun(self, text, expected):
        assert normalize_numbers(text) == expected

    @pytest.mark.parametrize("text,expected", [
        # "cores" is the plural of "a cor"; "o core" is a computing loan
        ("2 cores", "duas cores"),
        ("as 2 cores", "as duas cores"),
    ])
    def test_loanword_sense_does_not_decide(self, text, expected):
        assert normalize_numbers(text) == expected


class TestAgreement:
    """normalize_numbers gives a number the gender of the noun or article next to it.

    tugalex gives "ainda" and "mas" no gender, so no noun follows the number.
    tugalex gives "personagem" both genders, so either reading is right.
    """

    @pytest.mark.parametrize("text,expected", [
        ("Paguei 300 ainda ontem.", "Paguei trezentos ainda ontem."),
        ("Tenho 2 mas não chegam.", "Tenho dois mas não chegam."),
        ("as 2 ainda", "as duas ainda"),
        ("As 2 ainda chegam.", "As duas ainda chegam."),
        ("Comprei 2 bananas.", "Comprei duas bananas."),
        ("Comprei 2 caixas.", "Comprei duas caixas."),
        ("1 casa", "uma casa"),
        ("1ª vez", "primeira vez"),
    ])
    def test_number_agrees_with_next_word(self, text, expected):
        assert normalize_numbers(text) == expected

    def test_two_gender_noun(self):
        assert normalize_numbers("Há 1 personagem.") in {"Há um personagem.", "Há uma personagem."}

    @pytest.mark.parametrize("lang,expected", [("pt-PT", "dezanove"), ("pt-BR", "dezenove")])
    def test_nineteen(self, lang, expected):
        assert normalize_numbers("19", lang) == expected

    def test_short_scale(self):
        assert normalize_numbers("1000000000000", "pt-BR") == "um trilhão"


class TestLargeNumbers:
    """
    Large numbers read in both scales; there is no ceiling. The expected
    strings below follow these scale tables:

    pt-PT/pt-AO/pt-MZ/pt-TL long scale: milhão 10^6, mil milhões 10^9,
    bilião 10^12, mil biliões 10^15, trilião 10^18, quatrilião 10^24.

    pt-BR short scale: milhão 10^6, bilhão 10^9, trilhão 10^12,
    quatrilhão 10^15, quintilhão 10^18, sextilhão 10^21, septilhão 10^24.
    """

    def test_beyond_2_53_long_scale(self):
        assert normalize_numbers("9007199254740991") == (
            "nove mil e sete biliões cento e noventa e nove mil duzentos e "
            "cinquenta e quatro milhões setecentos e quarenta mil novecentos "
            "e noventa e um"
        )

    def test_beyond_2_53_short_scale(self):
        assert normalize_numbers("9007199254740991", lang="pt-BR") == (
            "nove quatrilhões sete trilhões cento e noventa e nove bilhões "
            "duzentos e cinquenta e quatro milhões setecentos e quarenta mil "
            "novecentos e noventa e um"
        )

    def test_10_15_long_scale(self):
        assert normalize_numbers("1000000000000000", lang="pt-PT") == "mil biliões"

    def test_10_15_short_scale(self):
        assert normalize_numbers("1000000000000000", lang="pt-BR") == "um quatrilhão"

    def test_10_18_long_scale(self):
        assert normalize_numbers("1000000000000000000", lang="pt-PT") == "um trilião"

    def test_10_18_short_scale(self):
        assert normalize_numbers("1000000000000000000", lang="pt-BR") == "um quintilhão"

    def test_10_24_long_scale(self):
        assert (
            normalize_numbers("1000000000000000000000000", lang="pt-PT")
            == "um quatrilião"
        )

    def test_10_24_short_scale(self):
        assert (
            normalize_numbers("1000000000000000000000000", lang="pt-BR")
            == "um septilhão"
        )

    def test_27_digit_long_scale(self):
        assert normalize_numbers(
            "123456789012345678901234567", lang="pt-PT"
        ) == (
            "cento e vinte e três quatriliões quatrocentos e cinquenta e "
            "seis mil setecentos e oitenta e nove triliões doze mil "
            "trezentos e quarenta e cinco biliões seiscentos e setenta e "
            "oito mil novecentos e um milhões duzentos e trinta e quatro "
            "mil quinhentos e sessenta e sete"
        )

    def test_27_digit_short_scale(self):
        assert normalize_numbers(
            "123456789012345678901234567", lang="pt-BR"
        ) == (
            "cento e vinte e três septilhões quatrocentos e cinquenta e "
            "seis sextilhões setecentos e oitenta e nove quintilhões doze "
            "quatrilhões trezentos e quarenta e cinco trilhões seiscentos e "
            "setenta e oito bilhões novecentos e um milhões duzentos e "
            "trinta e quatro mil quinhentos e sessenta e sete"
        )


class TestScaleParameter:
    def test_default_long_scale_pt_pt(self):
        assert normalize_numbers("1000000000000", lang="pt-PT") == "um bilião"

    def test_default_short_scale_pt_br(self):
        assert normalize_numbers("1000000000000", lang="pt-BR") == "um trilhão"

    def test_scale_override_short_on_pt_pt(self):
        # scale overrides only the magnitude word, keeping pt-PT spelling
        # ("trilião", not the pt-BR "trilhão")
        assert (
            normalize_numbers("1000000000000", lang="pt-PT", scale="short")
            == "um trilião"
        )

    def test_scale_override_long_on_pt_br(self):
        # scale overrides only the magnitude word, keeping pt-BR spelling
        # ("bilhão", not the pt-PT "bilião")
        assert (
            normalize_numbers("1000000000000", lang="pt-BR", scale="long")
            == "um bilhão"
        )



class TestScientificNotation:
    def test_simple_exponent(self):
        assert normalize_numbers("1e6") == "um vezes dez elevado a seis"

    def test_comma_decimal_mantissa(self):
        assert (
            normalize_numbers("2,5e3")
            == "dois vírgula cinco vezes dez elevado a três"
        )

    def test_dot_decimal_mantissa(self):
        assert (
            normalize_numbers("1.5e10")
            == "um vírgula cinco vezes dez elevado a dez"
        )


class TestDecimalCommaReading(object):
    def test_comma_decimal_in_sentence(self):
        assert normalize_numbers("tem 10,4 graus") == "tem dez vírgula quatro graus"

    @pytest.mark.parametrize("text, expected", [
        # text2spoken leaves a bare dot number as written; most are labels (tugaphone#324).
        ("secção 3.2 diz", "secção três ponto dois diz"),
        ("Romanos 13.8 diz", "Romanos treze ponto oito diz"),
        ("o valor é 10.4", "o valor é dez ponto quatro"),
        ("a nota 1.05 é", "a nota um ponto zero cinco é"),
        ("Ver 01.05 do anexo.", "Ver zero um ponto zero cinco do anexo."),
        # A label is masculine, whatever noun follows it.
        ("2.1 Introdução", "dois ponto um Introdução"),
        ("A seção 3.2 explica", "A seção três ponto dois explica"),
        ("O índice fechou em 10.30.", "O índice fechou em dez ponto trinta."),
        # After a clock word text2spoken leaves only an amount (text2spoken#522).
        ("das 4.25 por cento", "das quatro vírgula vinte e cinco por cento"),
        ("perto das 8.37 milhões", "perto das oito vírgula trinta e sete milhões"),
        # So does "as" after até, desde, após, para or entre (text2spoken#543).
        ("até as 4.5 toneladas", "até as quatro vírgula cinco toneladas"),
        ("desde as 4.25 toneladas", "desde as quatro vírgula vinte e cinco toneladas"),
        ("após as 4.5 horas de espera", "após as quatro vírgula cinco horas de espera"),
        ("subiu para as 10.30 toneladas", "subiu para as dez vírgula trinta toneladas"),
        ("entre as 4.5 toneladas", "entre as quatro vírgula cinco toneladas"),
        # "à", "e as", "a" and "as" alone leave a label.
        ("quanto à 8.14. compatibilidade", "quanto à oito ponto catorze. compatibilidade"),
        ("Leia as alíneas 3.1 e as 3.2 do regulamento.",
         "Leia as alíneas três ponto um e as três ponto dois do regulamento."),
        ("Leia a 3.2 hoje", "Leia a três ponto dois hoje"),
        ("as 3.2 e 3.3", "as três ponto dois e três ponto três"),
    ])
    def test_a_bare_dot_number(self, text, expected):
        assert normalize_numbers(text) == expected

    @pytest.mark.xfail(raises=AssertionError, strict=True, reason="text2spoken leaves a dot number before an amount word: "
                       "https://github.com/TigreGotico/text2spoken/issues/542")
    @pytest.mark.parametrize("text, expected", [
        ("subiu 4.25 por cento", "subiu quatro vírgula vinte e cinco por cento"),
        ("pesa 2.5 quilos", "pesa dois vírgula cinco quilos"),
    ])
    def test_a_dot_number_before_an_amount_word(self, text, expected):
        assert normalize_numbers(text) == expected

    @pytest.mark.parametrize("text", ["a versão 1.2.3.", "o ficheiro 10.4.pdf"])
    def test_a_dot_before_more_digits_or_letters_stays(self, text):
        assert normalize_numbers(text) == text


class TestNumberInsideBracketsOrQuotes:
    """A number glued to an opening or closing bracket or guillemet is read
    out, and the punctuation stays on the spelled-out words."""

    @pytest.mark.parametrize("text, expected", [
        ("li (789) hoje", "li (setecentos e oitenta e nove) hoje"),
        ("li (789 hoje", "li (setecentos e oitenta e nove hoje"),
        ("li 789) hoje", "li setecentos e oitenta e nove) hoje"),
        ("li «7» hoje", "li «sete» hoje"),
        ("li «7 hoje", "li «sete hoje"),
        ("li 789» hoje", "li setecentos e oitenta e nove» hoje"),
        ("comprei «2 casas»", "comprei «duas casas»"),
        ("ele disse “5” vezes", "ele disse “cinco” vezes"),
        ('ele disse "5" vezes', 'ele disse "cinco" vezes'),
        ("a Expo '98 foi em Lisboa", "a Expo 'noventa e oito foi em Lisboa"),
        ("¿5?", "¿cinco?"),
        ("¡5!", "¡cinco!"),
        ("tem de 1 a (2 cães)", "tem de um a (dois cães)"),
        ("a taxa subiu (0 vírgula 02)", "a taxa subiu (zero vírgula zero dois)"),
        # "vírgula" after a digit is the decimal mark, not the counted noun
        ("(1) vírgula 5 m", "(um) vírgula cinco metros"),
        ("«1» vírgula 5 m", "«um» vírgula cinco metros"),
        ("a medida (1) vírgula 5 m", "a medida (um) vírgula cinco metros"),
        ("(0, vírgula 5 m)", "(zero, vírgula cinco metros)"),
        ("1) vírgula 5 m", "um) vírgula cinco metros"),
        ("0, vírgula 5 m", "zero, vírgula cinco metros"),
        ("de 1 a 2) casas", "de um a duas) casas"),
        ("de 1 a 2» casas", "de um a duas» casas"),
        ("de 2 a (3) dias", "de dois a (três) dias"),
        ("o valor (de 2 a 3) varia muito", "o valor (de dois a três) varia muito"),
        ("os graus (de 1 a 3) da escala", "os graus (de um a três) da escala"),
        ("a escala (de 1 a 5) ajuda a medir", "a escala (de um a cinco) ajuda a medir"),
        ("o valor (2 a 3) varia muito", "o valor (dois a três) varia muito"),
        ("os graus (1 a 3) da escala", "os graus (um a três) da escala"),
        ("a escala (1 a 5) ajuda a medir", "a escala (um a cinco) ajuda a medir"),
    ])
    def test_number_is_spelled_out(self, text, expected):
        assert normalize_numbers(text) == expected

    # A mark after the second number ends the pair, so no noun counts it:
    # https://github.com/TigreGotico/text2spoken/issues/272
    @pytest.mark.parametrize("text, expected", [
        ("de 1 a 2, casas", "de um a dois, casas"),
        ("de 1 a (2), casas", "de um a (dois), casas"),
        ("de 1 a (2). Casas", "de um a (dois). Casas"),
    ])
    def test_range_noun_after_a_break_does_not_agree(self, text, expected):
        assert normalize_numbers(text) == expected

    @pytest.mark.parametrize("text, first", [
        ('ele deu "de 1 a 2" a Maria', '"de um a '),
        ("ele deu «1 a 2» a Maria", "«um a "),
    ])
    def test_word_after_a_closed_range_is_not_its_noun(self, text, first):
        assert first in normalize_numbers(text)

    @pytest.mark.parametrize("text", [
        "li (o livro) hoje",
        "li «o livro» hoje",
        # float() reads "nan", "inf" and "infinity", but they are words here.
        "o verbo (inf.) é",
        "a fotógrafa (Nan Goldin)",
        "«Nan»",
        "(inf)",
        "(nan",
        "o Inf. Henrique",
    ])
    def test_bracketed_words_unchanged(self, text):
        assert normalize_numbers(text) == text


class TestNumberPairs:
    """Both numbers of a pair are read. text2spoken leaves a pair as written
    when the noun after it may give the first number another gender
    (https://github.com/TigreGotico/text2spoken/issues/134). No source gives
    that gender, so the first number is not asserted when the noun is
    feminine. The second number agrees with the noun after it."""

    @pytest.mark.parametrize("lang", ["pt-PT", "pt-BR"])
    @pytest.mark.parametrize("text, pattern", [
        ("de 1 a 2 casas", r"de uma? a duas casas"),
        ("entre 1 e 2 casas", r"entre uma? e duas casas"),
        ("Entre 1 e 2 casas", r"Entre uma? e duas casas"),
        ("de 21 a 22 casas", r"de vinte e uma? a vinte e duas casas"),
        ("1—2 casas", r"uma? a duas casas"),
        # the bracket and the verb in -a: https://github.com/TigreGotico/text2spoken/issues/272
        ("o valor (de 2 a 3) varia muito", r"o valor \(de dois a três\) varia muito"),
        # a score, with the text2spoken#272 row and its pt-512 reading
        ("Venceu por 2 a 0, nesta terça-feira.", r"Venceu por dois a zero, nesta terça-feira\."),
        ("o River Plate venceu por 2 a 1, nesta terça-feira", r"o River Plate venceu por dois a um, nesta terça-feira"),
        ("venceu por 2 a 1 nesta terça-feira", r"venceu por dois a um nesta terça-feira"),
        ("ENTRE 1 E 2 CASAS", r"ENTRE uma? E duas CASAS"),
        ("de 1\xa0a\xa02 casas", r"de uma?\s+a\s+duas casas"),
        # "dois"/"duas" takes the gender of the noun it counts and "mil" is
        # invariable: "duas mil pessoas" (standard, e.g. Cunha & Cintra;
        # edition not consulted).
        pytest.param("entre 1 e 2 mil pessoas", r"entre uma? e duas mil pessoas", marks=SCALE_PAIR),
        pytest.param("de 1 a 2 mil casas", r"de uma? a duas mil casas", marks=SCALE_PAIR),
        ("de 1 a 2 mil livros", r"de um a dois mil livros"),
    ])
    def test_both_numbers_are_read(self, text, pattern, lang):
        with warnings.catch_warnings():
            warnings.simplefilter("error", UnreadFormWarning)
            spoken = normalize_numbers(text, lang)
        assert re.fullmatch(pattern, spoken), spoken

    @pytest.mark.parametrize("lang", ["pt-PT", "pt-BR"])
    @pytest.mark.parametrize("text", [
        "entre 2 e 5 anos", "de 10 a 20 km", "(de 2 a 3)", "das 2 às 3 horas", "das 2—3 horas",
    ])
    def test_a_pair_text2spoken_reads_keeps_its_reading(self, text, lang):
        assert normalize_numbers(text, lang) == normalize(text.replace("—", " a "), lang)

    @pytest.mark.parametrize("text, expected", [
        # a stop that a digit or an ordinal mark follows is no pause
        ("do 1 ao 2.º ano", "do um ao segundo ano"),
        ("das 9:00 às 10:00", "das 9:00 às 10:00"),
    ])
    def test_a_stop_inside_a_number_is_no_pause(self, text, expected):
        assert read_number_pairs(text) == expected


class TestBracketedNumberPhonemes:
    """The IPA of a sentence with a bracketed number equals the IPA of the
    same sentence without the brackets, which reads the number."""

    @pytest.fixture(scope="class")
    def phonemize(self):
        from tugaphone import TugaPhonemizer
        pho = TugaPhonemizer()
        return lambda text, lang="pt-PT": pho.phonemize_sentence(text, lang)

    @pytest.mark.parametrize("text, bare", [
        ("li (789) hoje", "li 789 hoje"),
        ("li 789) hoje", "li 789 hoje"),
        ("li «7» hoje", "li 7 hoje"),
        ("li 789» hoje", "li 789 hoje"),
        ("o «Tel. 213 456 789» não atende", "o Tel. 213 456 789 não atende"),
        ("li (o livro) hoje", "li o livro hoje"),
        ("a taxa subiu (0,02)", "a taxa subiu 0,02"),
        ("a taxa subiu «0,02»", "a taxa subiu 0,02"),
        ("tem de 1 a (2 cães)", "tem de 1 a 2 cães"),
        ("tem de 1 a «2» cães", "tem de 1 a 2 cães"),
        ("pesa (0,5 kg)", "pesa 0,5 kg"),
    ])
    def test_brackets_do_not_change_the_reading(self, phonemize, text, bare):
        assert phonemize(text) == phonemize(bare)

    def test_bracketed_decimal_unit_pt_br(self, phonemize):
        assert phonemize("o cano mede (0,05 m)", "pt-BR") == \
            phonemize("o cano mede 0,05 m", "pt-BR")

    @pytest.mark.parametrize("text, word", [
        ("o verbo (inf.) é", "ˈĩf"),
        ("a fotógrafa (Nan Goldin)", "ˈnɐ̃"),
        ("«Nan»", "ˈnɐ̃"),
    ])
    def test_bracketed_word_is_read_as_a_word(self, phonemize, text, word):
        assert word in phonemize(text).split()

    def test_bare_number_is_read(self, phonemize):
        # The reference sentence reads every number: "nove" is the last word
        # of 789 ("setecentos e oitenta e nove").
        assert "ˈnɔvɨ" in phonemize("o Tel. 213 456 789 não atende")


@pytest.mark.parametrize("text,expected", [
    ("Em 10x de R$ 129,99 sem juros.",
     "Em dez vezes de cento e vinte e nove reais e noventa e nove centavos sem juros."),
    ("Em até 12x sem juros.", "Em até doze vezes sem juros."),
    ("Parcele em 10 x de R$ 50.", "Parcele em dez vezes de cinquenta reais."),
    ("Em 12X sem juros.", "Em doze vezes sem juros."),
    ("Em 1x no cartão.", "Em uma vez no cartão."),
    ("É 2x mais rápido.", "É duas vezes mais rápido."),
    ("Zoom óptico 10x e digital 4x.", "Zoom óptico dez vezes e digital quatro vezes."),
    ("Compre em 6x.", "Compre em seis vezes."),
])
def test_a_number_with_x_and_no_second_factor_counts_times(text, expected):
    assert normalize_numbers(text, "pt-BR") == expected


def test_a_times_mark_reads_the_same_in_pt_pt():
    assert normalize_numbers("Zoom de 3x e 2x mais rápido.", "pt-PT") == "Zoom de três vezes e duas vezes mais rápido."


@pytest.mark.parametrize("text,expected", [
    ("Foto 10x15 cm.", "Foto dez por quinze centímetros."),
    ("Uma matriz 3 x 4.", "Uma matriz três vezes quatro."),
    ("Em 3x4 parcelas.", "Em três vezes quatro parcelas."),
    ("O x da questão.", "O x da questão."),
])
def test_a_product_and_the_letter_x_are_not_times_marks(text, expected):
    assert normalize_numbers(text, "pt-BR") == expected


@pytest.mark.parametrize("text", ["Honor 9X chegou.", "Modelo 5x Pro.", "O valor 0x1F.", "Versão 2.0x pronta."])
def test_a_label_with_x_stays_as_written(text):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UnreadFormWarning)
        assert normalize_numbers(text, "pt-BR") == text


# A bare "Nx" after a number, after a capitalised word inside a sentence or before an
# arithmetic sign is not read: the output and the warning are those of origin/dev.
@pytest.mark.parametrize("text, spoken", [
    ('Ryzen 5 5600x é ótimo.', 'Ryzen cinco 5600x é ótimo.'),
    ('Comprei um Redmi 9x.', 'Comprei um Redmi 9x.'),
    ('O Honor 9X de 128 GB chegou.', 'O Honor 9X de cento e vinte e oito gigabytes chegou.'),
    ('Resolva 2x + 3 = 7.', 'Resolva 2x + três igual a sete.'),
])
def test_a_times_mark_after_a_label_stays_unread(text, spoken):
    with pytest.warns(UnreadFormWarning):
        assert normalize_numbers(text, "pt-BR") == spoken


@pytest.mark.parametrize("text, spoken", [
    ("Pague 1x.", "Pague uma vez."),
    ("Foi. Pague 3x.", "Foi. Pague três vezes."),
])
def test_a_times_mark_after_a_sentence_start_word_reads(text, spoken):
    assert normalize_numbers(text, "pt-BR") == spoken


@pytest.mark.parametrize("text", ["Em 2 ou 3x sem juros.", "Em 1 ou 2x."])
def test_a_pair_with_a_times_mark_stays_as_on_dev(text):
    with pytest.warns(UnreadFormWarning):
        assert normalize_numbers(text, "pt-BR") == {
            "Em 2 ou 3x sem juros.": "Em dois ou 3x sem juros.", "Em 1 ou 2x.": "Em um ou 2x."}[text]


@pytest.mark.xfail(strict=True, reason="text2spoken leaves the pair '2 ou 3 vezes' as written")
def test_a_pair_with_ou_and_a_times_mark_reads_both_numbers():
    assert normalize_numbers("Em 2 ou 3x sem juros.", "pt-BR") == "Em dois ou três vezes sem juros."
