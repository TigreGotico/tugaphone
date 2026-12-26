"""Digits and vowel-less tokens that no earlier step reads are never dropped
and never read as a bare consonant cluster."""
import warnings

import pytest

from tugaphone.text_normalization import normalize_text

# Rows that origin/dev returns as written, or reads as a bare consonant.
FIXED = [
    ("Uma área de 12ha.", "Uma área de doze agá á."),
    ("Disjuntor de 25kA.", "Disjuntor de vinte e cinco cá á."),
    ("Tensão 380/220V.", "Tensão trezentos e oitenta duzentos e vinte volts."),
    ("Luz de 4000k.", "Luz de quatro mil cá."),
    ("Chegou às 12pm.", "Chegou às doze pê eme."),
    ("Nexus 5X e 6P.", "Nexus cinco xis e seis pê."),
    ("East 40th Street.", "East quarenta Street."),
    ("Gerador de 60kVA.", "Gerador de sessenta cá vê á."),
    ("Sinal de -13dBm.", "Sinal de menos treze dê bê eme."),
    ("Taxa de 3anos fixa.", "Taxa de três anos fixa."),
    ("Pegue o 3rd andar.", "Pegue o três andar."),
    ("Terra de 2,5ha ao sul.", "Terra de dois vírgula cinco agá á ao sul."),
    ("Bateria 12V 7Ah.", "Bateria doze volts sete á agá."),
    ("V. N. Conceição.", "vê. ene. Conceição."),
    ("Steven S. DeKnight dirigiu.", "Steven ésse. DeKnight dirigiu."),
    ("S.B.C.R.", "ésse bê cê érre."),
    ("Clara C chegou.", "Clara cê chegou."),
    ("Decreto n.", "Decreto ene."),
    ("R — Vá lá.", "érre — Vá lá."),
    ("Atlético-MG venceu.", "Atlético eme gê venceu."),
    ("Mr chegou cedo.", "eme érre chegou cedo."),
    ("Rcl é um tribunal.", "érre cê éle é um tribunal."),
    ("Silva Jr. chegou.", "Silva Júnior chegou."),
    ("Pedro Alves Jr.", "Pedro Alves Júnior."),
    ("Veja n. 5 da lista.", "Veja número cinco da lista."),
    ("AT&T anunciou.", "á tê e tê anunciou."),
    ("São Paulo x Red Bull.", "São Paulo versus Red Bull."),
    ("Por ex.: p. ex. isto.", "Por ex.: por exemplo isto."),
]
# Rows that origin/dev already reads and that must not change.
CONTROLS = [
    ("Mora em SP.", "Mora em ésse pê."),
    ("O DF e MG.", "O dê éfe e eme gê."),
    ("Motor de 90kW.", "Motor de noventa quilowatts."),
    ("Pagou 10 km por dia.", "Pagou dez quilômetros por dia."),
    ("Pesa 5 kg e 200g.", "Pesa cinco quilogramas e duzentos gramas."),
    ("Dura 2 h e 30 min.", "Dura duas horas e trinta minutos."),
    ("Mede 30 cm de largura.", "Mede trinta centímetros de largura."),
    ("10x de R$ 99,90 sem juros.", "dez vezes de noventa e nove reais e noventa centavos sem juros."),
    ("Pagou R$ 99,90 hoje.", "Pagou noventa e nove reais e noventa centavos hoje."),
    ("TV 4K nova.", "tê vê quatro cá nova."),
    ("Apartamento T2 no centro.", "Apartamento tê dois no centro."),
    ("Ouvi o mp3 ontem.", "Ouvi o eme pê três ontem."),
    ("Nasceu em 25/12/2023.", "Nasceu em vinte e cinco de dezembro de dois mil e vinte e três."),
    ("Chegou às 16:30 ontem.", "Chegou às dezesseis e trinta ontem."),
    ("Fica no 1.º andar.", "Fica no primeiro andar."),
    ("Foi a 2ª vez.", "Foi a segunda vez."),
    ("Quarto nº 5 do hotel.", "Quarto número cinco do hotel."),
    ("Ele é o Sr. Silva.", "Ele é o Senhor Silva."),
    ("Fale com D. Pedro.", "Fale com Dom Pedro."),
    ("Moro na R. Sete de Setembro.", "Moro na Rua Sete de Setembro."),
    ("Fale com V. Exa. amanhã.", "Fale com Vossa Excelência amanhã."),
    ("Frutas, etc. e tal.", "Frutas, et cetera e tal."),
    ("O CÃO FOI AO RJ.", "O CÃO FOI AO RJ."),
    ("ELE CHEGOU EM SP.", "ELE CHEGOU EM SP."),
    ("A senha do Wi-Fi é nova.", "A senha do Wi-Fi é nova."),
    ("Mande um e-mail agora.", "Mande um e-mail agora."),
    ("Placar de 2 x 1 ontem.", "Placar de dois vezes um ontem."),
    ("Tela 3x4 nova.", "Tela três vezes quatro nova."),
    ("Gás CO2 em excesso.", "Gás cê ó dois em excesso."),
    ("Área de 50 m2 útil.", "Área de cinquenta metros quadrados útil."),
    ("Faz 80 km/h na estrada.", "Faz oitenta quilômetros por hora na estrada."),
    ("Faz 30°C em Recife.", "Faz trinta graus Celsius em Recife."),
    ("Subiu 10% no mês.", "Subiu dez por cento no mês."),
    ("O século XV foi longo.", "O século quinze foi longo."),
    ("Luís XIV reinou.", "Luís Quatorze reinou."),
    ("Escreva para ana@exemplo.com hoje.", "Escreva para ana arroba exemplo ponto com hoje."),
    ("Plano C.", "Plano C."),
    ("A vitamina D ajuda.", "A vitamina D ajuda."),
    ("Bivolt 50/60Hz.", "Bivolt 50/60Hz."),
    ("Chegou às 25:00.", "Chegou às 25:00."),
    ("Hmm, não sei.", "Hmm, não sei."),
    ("Shh, silêncio.", "Shh, silêncio."),
    ("Brr, que frio.", "Brr, que frio."),
    ("Se isso acontecer debaixo d'água.", "Se isso acontecer debaixo d'água."),
]


@pytest.mark.parametrize("text,expected", FIXED)
def test_unread_form_is_read(text, expected):
    assert normalize_text(text, "pt-BR") == expected


@pytest.mark.parametrize("text,expected", CONTROLS)
def test_read_form_keeps_its_reading(text, expected):
    assert normalize_text(text, "pt-BR") == expected


@pytest.mark.parametrize("text", [t for t, _ in FIXED if any(c.isdigit() for c in t)])
def test_no_unread_digit_warning(text):
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        normalize_text(text, "pt-BR")
