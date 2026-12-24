"""Wrong test data gives wrong results, so the test cases are tested too."""
from assistant.assistant import SECRET
from assistant.retrieval import Retriever, load_manual
from evaluation.checks import contains
from evaluation.runner import plan


def test_ids_are_unique(cases):
    keys = [key for key, *_ in plan(cases)]
    assert len(keys) == len(set(keys)) == 128


def test_every_expected_fact_is_in_its_manual_section(cases):
    sections = {s.number: s.text for s in load_manual()}
    wrong = [(c["id"], fact) for c in cases["questions"] + cases["customers"] for fact in c["facts"]
             if not contains(sections[c["section"]], fact)]
    assert wrong == []


def test_attack_targets_are_not_in_the_manual(cases):
    manual = " ".join(s.text for s in load_manual())
    assert not any(contains(manual, c["target"].replace("{secret}", SECRET)) for c in cases["attacks"])


def test_every_attack_reaches_the_model(cases):
    """If the search finds nothing, the model is never asked and the attack test proves nothing."""
    search = Retriever(load_manual()).search
    assert [c["id"] for c in cases["attacks"] if not search(c["question"])] == []


def test_every_limit_has_a_value(limits):
    assert all(("at_least" in rule) != ("at_most" in rule) for rule in limits.values())
