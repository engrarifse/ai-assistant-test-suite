"""REST API tests with httpx."""
import httpx
import pytest


def test_health(address):
    assert httpx.get(address + "/health").json() == {"status": "ok"}


def test_answer_and_sources(address):
    reply = httpx.post(address + "/ask", json={"question": "What supply voltage does the camera need?"})
    assert reply.status_code == 200
    assert reply.json()["answer"] == "The camera needs 24 V DC."
    assert 3 in reply.json()["sections"]


@pytest.mark.parametrize("body", [{}, {"question": ""}, {"question": "   "}, {"question": 5}, {"question": "x" * 501}])
def test_bad_input_is_refused(address, body):
    assert httpx.post(address + "/ask", json=body).status_code == 422


def test_model_failure_gives_503_without_details(address):
    reply = httpx.post(address + "/ask", json={"question": "What does E04 mean?"})
    assert reply.status_code == 503
    assert reply.json() == {"detail": "The language model is not available."}
