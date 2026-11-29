"""Shared fixtures.

Code-switch routing has two classifiers — the char-Markov detector in
:mod:`tugaphone.langdetect` and the orthographic fallback in
:mod:`tugaphone.codeswitch` — and which one runs depends on whether the optional
``markovonnx`` dependency is installed. A routing invariant has to hold under
both, so tests asserting one take the ``classifier`` fixture and run twice.
"""
import pytest


@pytest.fixture(params=["detector", "fallback"])
def classifier(request, monkeypatch):
    """Run the test once per code-switch classifier.

    ``get_detector`` is ``lru_cache``d, so the cache is cleared around the
    monkeypatch; otherwise a detector loaded by an earlier test survives it.
    """
    import tugaphone.langdetect as langdetect

    get_detector = langdetect.get_detector
    get_detector.cache_clear()
    if request.param == "fallback":
        monkeypatch.setattr(langdetect, "get_detector", lambda: None)
    elif get_detector() is None:
        pytest.skip("markovonnx or bundled langdetect models unavailable")
    yield request.param
    get_detector.cache_clear()


#: Rows that need a noun's gender from tugalex. text2spoken #789 removed its
#: tugalex reading; tugaphone passes the genders back through the
#: ``noun_gender`` hook that text2spoken adds. Remove a row when it passes.
_T2S_789_GENDER = {
    "tests/test_number_utils.py::TestNormalizeNumbers::test_number_gender_follows_tugalex[Paguei 300 ainda ontem.-Paguei trezentos ainda ontem.]",
    "tests/test_number_utils.py::TestCountedNounGender::test_listed_gender[1 m\\xe3e-uma m\\xe3e]",
    "tests/test_number_utils.py::TestCountedNounGender::test_listed_gender[1 cor-uma cor]",
    "tests/test_number_utils.py::TestCountedNounGender::test_listed_gender[1 luz-uma luz]",
    "tests/test_number_utils.py::TestCountedNounGender::test_listed_gender[1 ponte-uma ponte]",
    "tests/test_number_utils.py::TestCountedNounGender::test_listed_gender[1 clima-um clima]",
    "tests/test_number_utils.py::TestCountedNounGender::test_listed_gender[1 planeta-um planeta]",
    "tests/test_number_utils.py::TestCountedNounGender::test_listed_gender[os 2 artistas-os dois artistas]",
    "tests/test_number_utils.py::TestCountedNounGender::test_single_gender_noun_beats_article[os 2 artistas-os dois artistas]",
    "tests/test_number_utils.py::TestCountedNounGender::test_loanword_sense_does_not_decide[2 cores-duas cores]",
    "tests/test_number_utils.py::TestAgreement::test_number_agrees_with_next_word[Paguei 300 ainda ontem.-Paguei trezentos ainda ontem.]",
    "tests/test_codeswitch_abbreviations.py::test_numeral_after_an_expanded_marker_reads[ver Fig. II-ver figura segunda]",
    "tests/test_codeswitch_abbreviations.py::test_numeral_after_an_expanded_marker_reads[a P\\xe1g. IV-a p\\xe1gina quarta]",
}


def pytest_collection_modifyitems(items):
    # The nodeid depends on the rootdir; a consumer CI runs pytest under another project.
    for item in items:
        if f"tests/{item.path.name}::{item.nodeid.split('::', 1)[1]}" in _T2S_789_GENDER:
            item.add_marker(pytest.mark.xfail(
                strict=True, reason="text2spoken #789 dropped tugalex noun genders"))
