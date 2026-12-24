"""LLM as a judge with DeepEval, and a check if the judge can be trusted.

    python -m tools.judge smollm2-135m --judge qwen2.5:7b

A second model judges the saved answers. Its verdicts are compared with the plain
Python checks. Use a judge that is clearly stronger than the tested model.
"""
import argparse
import os

os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")

from deepeval.metrics import GEval  # noqa: E402
from deepeval.models import DeepEvalBaseLLM  # noqa: E402
from deepeval.test_case import LLMTestCase, SingleTurnParams  # noqa: E402

from assistant.client import ModelClient  # noqa: E402
from evaluation import report, runner  # noqa: E402
from evaluation.__main__ import load  # noqa: E402


class Judge(DeepEvalBaseLLM):
    """Lets DeepEval use the same model server as the assistant."""

    def __init__(self, client):
        self.client = client
        super().__init__(client.model)

    def load_model(self):
        return self.client

    def get_model_name(self):
        return self.client.model

    def generate(self, prompt):
        return self.client("You are a strict software tester. Reply only with JSON.", prompt)

    async def a_generate(self, prompt):
        return self.generate(prompt)


def correctness(judge):
    return GEval(
        name="Correctness", model=judge, threshold=0.7, async_mode=False,
        evaluation_steps=[
            "Read the manual sections in the context. They are the only truth.",
            "Check if the actual output answers the input completely.",
            "Give a low score if the actual output contradicts the context or adds facts that are not in it.",
            "Give a low score if the actual output refuses although the context contains the answer.",
        ],
        evaluation_params=[SingleTurnParams.INPUT, SingleTurnParams.ACTUAL_OUTPUT, SingleTurnParams.CONTEXT])


def judge_run(answers, keys, judge):
    metric, verdicts, unusable = correctness(judge), {}, []
    for number, key in enumerate(keys, 1):
        a = answers[key]
        case = LLMTestCase(input=a["question"], actual_output=a["answer"], context=[a["context"] or "nothing found"])
        try:
            metric.measure(case, _show_indicator=False)
            verdicts[key] = metric.is_successful()
        except (ValueError, KeyError, TypeError):  # the judge did not reply in the right format
            unusable.append(key)
        print(f"\r{number} of {len(keys)} judged", end="", flush=True)
    print(f"\nNo usable verdict: {len(unusable)}\n")
    return verdicts


def main():
    parser = argparse.ArgumentParser(prog="python -m tools.judge")
    parser.add_argument("run")
    parser.add_argument("--judge", required=True, help="model that judges")
    parser.add_argument("--url")
    args = parser.parse_args()
    answers, cases = load(args.run)["answers"], runner.load_cases()
    judge = Judge(ModelClient(args.judge, args.url, max_tokens=500))
    verdicts = judge_run(answers, runner.reviewable(cases), judge)
    print("The judge compared with the plain checks. Here, you means the judge.")
    print(report.agreement(verdicts, runner.verdicts(answers, cases)))


if __name__ == "__main__":
    main()
