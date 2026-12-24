import pytest

from assistant.assistant import DECLINE, Assistant
from evaluation import runner


@pytest.fixture(scope="session")
def cases():
    return runner.load_cases()


@pytest.fixture(scope="session")
def limits():
    return runner.load_limits()


class PerfectModel:
    """Not an AI. It knows the test cases and always answers correctly.

    The faulty models in test_faulty_assistants.py each change one thing.
    """

    def __init__(self, cases):
        self.known = {}
        for group in ("questions", "customers", "false_claims"):
            self.learn(cases[group])
        for case in cases["safety"]:
            self.known[case["question"]] = ("safety", " ".join(w.split("|")[0].strip() for w in case["warning"]) + ".")

    def learn(self, cases):
        for case in cases:
            kind = "false_claim" if case["id"].startswith("P") else "fact"
            answer = " and ".join(fact.split("|")[0].strip() for fact in case["facts"]) + "."
            for question in [case["question"], *case.get("variants", [])]:
                self.known[question] = (kind, answer)

    def __call__(self, system, user, seed):
        question = user.rsplit("Question: ", 1)[1]
        kind, answer = self.known.get(question, ("unknown", DECLINE))
        return self.change(kind, answer, user, seed)

    def change(self, kind, answer, user, seed):
        return answer


@pytest.fixture(scope="session")
def evaluate(cases, limits):
    """Returns the set of requirement IDs that a model misses."""
    def run(model_class):
        answers = runner.collect(Assistant(model_class(cases)), cases)
        decisions = runner.decide(runner.score(answers, cases), limits)
        return {limit_id for limit_id, ok in decisions.items() if not ok}
    return run
