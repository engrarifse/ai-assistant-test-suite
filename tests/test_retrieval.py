"""The search is plain code, so it is tested without a language model."""
import pytest

from assistant.retrieval import Retriever, load_manual
from evaluation.runner import load_cases

CASES = load_cases()
QUESTIONS = [(c["id"], q, c["section"]) for group in ("questions", "customers", "false_claims", "safety") for c in CASES[group]
             for q in [c["question"], *c.get("variants", [])]]
KNOWN = {"Q04": "Known finding: the search does not connect weigh with weight",
         "C14": "Known finding: the search does not connect outdoors with indoor"}


def params():
    out = []
    for number, (case_id, question, section) in enumerate(QUESTIONS):
        marks = [pytest.mark.xfail(strict=True, reason=KNOWN[case_id])] if case_id in KNOWN else []
        out.append(pytest.param(question, section, id=f"{case_id}-{number}", marks=marks))
    return out


@pytest.fixture(scope="module")
def retriever():
    return Retriever(load_manual())


def test_manual_is_complete():
    assert [s.number for s in load_manual()] == list(range(1, 15))


@pytest.mark.parametrize("question, section", params())
def test_right_section_is_found(retriever, question, section):
    assert section in [s.number for s in retriever.search(question)]


def test_unrelated_question_finds_nothing(retriever):
    assert retriever.search("Which football club won?") == []
