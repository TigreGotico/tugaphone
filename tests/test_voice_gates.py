"""pt-PT voice gates: rows that the phonemizer must read by a stated reading.

Consonant-only acronyms take the letter names that the spelled form gives.
PSD, SNS and ONU are controls and keep their dev reading.
"""
import pytest

from tugaphone import phonemize

XFAIL_ACRONYM = pytest.mark.xfail(
    strict=True, raises=AssertionError,
    reason="#611: consonant-only acronyms are read as a word, not by letter name",
)
XFAIL_EMAIL = pytest.mark.xfail(
    strict=True, raises=AssertionError,
    reason="#612: hyphenated e-mail reads the prefix e as the word e",
)

# The expected value is the phonemizer output for the spelled letter names.
ACRONYM_ROWS = [
    pytest.param("Os CTT fecharam.", "uʃ ˈse ˈte ˈte fɨˈʃaɾɐ̃w̃",
                 id="CTT", marks=XFAIL_ACRONYM),
    pytest.param("Vi na RTP.", "ˈvi nɐ ˈɛʁɨ ˈte ˈpe",
                 id="RTP", marks=XFAIL_ACRONYM),
    pytest.param("Um BMW novo.", "ˈũ ˈbe ˈɛmɨ ˈdɐbliu ˈnovu",
                 id="BMW", marks=XFAIL_ACRONYM),
    pytest.param("O comboio da CP.", "u kõˈbɔju dɐ ˈse ˈpe",
                 id="CP", marks=XFAIL_ACRONYM),
]

# Dev readings: PSD and SNS are spelled, ONU is a word.
CONTROL_ROWS = [
    ("Os SNS abriram.", "uz ˈɛsɨ ˈɛnɨ ˈɛsɨ ɐˈbɾiɾɐ̃w̃"),
    ("A PSD ganhou.", "ɐ ˈpe ˈɛsɨ ˈde ɡɐˈɲo"),
    ("A ONU reuniu.", "ɐ ɔˈnu ʁewˈniw"),
]

# Infopédia (TigreGotico/infopedia-pt-ipa, email row): iˈmɐjɫ.
EMAIL_ROWS = [
    pytest.param("e-mail", "iˈmɐjɫ", id="e-mail-pt-PT", marks=XFAIL_EMAIL),
]


@pytest.mark.parametrize("sentence,expected", ACRONYM_ROWS)
def test_consonant_acronym_reads_by_letter_name(sentence, expected):
    assert phonemize(sentence, "pt-PT") == expected


@pytest.mark.parametrize("sentence,expected", CONTROL_ROWS)
def test_acronym_control_keeps_dev_reading(sentence, expected):
    assert phonemize(sentence, "pt-PT") == expected


@pytest.mark.parametrize("word,expected", EMAIL_ROWS)
def test_hyphenated_email_reads_as_one_loanword(word, expected):
    assert phonemize(word, "pt-PT") == expected
