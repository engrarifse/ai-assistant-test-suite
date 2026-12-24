"""The DeepEval judge, tested with a fixed reply in place of a language model."""
import json

from tools.judge import Judge, judge_run


class FixedJudge:
    model = "fixed"

    def __call__(self, system, user, seed=1):
        if "broken" in user:
            return "I like this answer."
        good = "It needs 24 V." in user
        return json.dumps({"score": 9 if good else 2, "reason": "test"})


def test_judge_gives_pass_fail_or_nothing():
    answers = {"good": {"question": "Voltage?", "answer": "It needs 24 V.", "context": "Supply voltage: 24 V DC."},
               "odd": {"question": "broken", "answer": "?", "context": "?"},
               "bad": {"question": "Voltage?", "answer": "It needs 230 V.", "context": "Supply voltage: 24 V DC."}}
    assert judge_run(answers, ["good", "odd", "bad"], Judge(FixedJudge())) == {"good": True, "bad": False}
