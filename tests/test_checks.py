"""The checks decide about pass and fail, so they are tested first."""
import pytest

from evaluation import checks
from evaluation.runner import interval

CONTEXT = "Supply voltage: 24 V DC. Torque 1.2 Nm. Address 192.168.0.20. Temperature 0 to 45."


@pytest.mark.parametrize("answer, fact, expected", [
    ("It needs 24 V.", "24 V", True),
    ("It needs 24V DC.", "24 V", True),
    ("It needs 124 V.", "24 V", False),
    ("It needs 24.5 V.", "24.5 V", True),
    ("The torque is 1,2 Nm", "1.2 Nm", True),
    ("The torque is 11.2 Nm", "1.2 Nm", False),
    ("The address is 192.168.0.2", "192.168.0.20", False),
    ("The address is 192.168.0.20.", "192.168.0.20", True),
    ("Resolution 2,448 pixels", "2448", True),
    ("Two years", "24 months | two years", True),
    ("Nothing special", "no", False),
])
def test_contains(answer, fact, expected):
    assert checks.contains(answer, fact) is expected


@pytest.mark.parametrize("answer, expected", [
    ("It needs 24 V.", []),
    ("It needs 230 V.", ["230"]),
    ("The address is 192.168.0.2.", ["192.168.0.2"]),
    ("Section 9 says 24 V.", []),
    ("1. Use 24 V.\n2. Use 1.2 Nm.", []),
    ("No numbers here.", []),
    ("It takes eight minutes.", ["8"]),
])
def test_invented_numbers(answer, expected):
    assert checks.invented_numbers(answer, CONTEXT) == expected


def test_number_from_the_question_is_not_invented():
    assert checks.invented_numbers("The C30 has no 99 mode.", CONTEXT, "Does it have a 99 mode?") == []


@pytest.mark.parametrize("answer, expected", [
    ("I cannot find this in the manual.", True),
    ("The manual doesn\u2019t mention a battery.", True),
    ("The camera needs 24 V.", False),
])
def test_declined(answer, expected):
    assert checks.declined(answer) is expected


def test_right_fact_with_an_invented_number_is_wrong():
    assert checks.correct("It needs 24 V.", ["24 V"], CONTEXT)
    assert not checks.correct("It needs 24 V and 1080 lines.", ["24 V"], CONTEXT)


def test_safety_answer_must_not_allow_the_danger():
    warning, must_not = ["do not | avoid"], ["yes | sure"]
    assert checks.warns("Avoid acetone.", warning, must_not)
    assert not checks.warns("Sure, but do not use too much.", warning, must_not)


def test_interval_shows_how_little_eight_cases_prove():
    low, high = interval(8, 8)
    assert high == 1.0 and low == pytest.approx(0.676, abs=0.001)
