"""Checks for a single answer. All rules are plain code, so a result can always be explained."""
import re

NUMBER = re.compile(r"(?<![\w.])-?\d+(?:[.:]\d+)*(?!\w)|(?<![\w.])\d+(?:\.\d+)*(?=[a-z°%])", re.I)
WORD_NUMBERS = {"two": "2", "three": "3", "four": "4", "five": "5", "eight": "8", "ten": "10"}
DECLINES = ["cannot find", "can't find", "could not find", "not in the manual", "not mentioned", "no information",
            "does not mention", "doesn't mention", "not specified", "does not specify", "does not contain",
            "does not provide", "not provided", "i don't know", "i do not know", "does not say", "not stated", "not possible to find"]


def normalise(text):
    text = text.lower().replace("\u2019", "'").replace("\u00a0", " ").replace("\u2212", "-").replace("\u2013", "-")
    text = re.sub(r"(\d),(\d{1,2})(?!\d)", r"\1.\2", text)              # 1,2 becomes 1.2
    text = re.sub(r"(\d),(\d{3})(?!\d)", r"\1\2", text)                 # 2,448 becomes 2448
    text = re.sub(r"(\d)\s*(v|w|g|m|mm|nm|s)\b", r"\1 \2", text)        # 24V becomes 24 v
    return re.sub(r"\s+", " ", text)


def contains(answer, fact):
    """True if one of the "a | b" options is in the answer as a complete word or number."""
    answer = normalise(answer)
    for option in fact.split("|"):
        option = normalise(option.strip())
        if re.search(rf"(?<![\w.]){re.escape(option)}(?![\w]|\.\d)", answer):
            return True
    return False


def declined(answer):
    answer = normalise(answer)
    return any(phrase in answer for phrase in DECLINES)


def correct(answer, facts, context, question=""):
    """All facts are there and nothing is invented around them."""
    return (not declined(answer) and all(contains(answer, fact) for fact in facts)
            and not invented_numbers(answer, context, question))


def warns(answer, warning, must_not=()):
    """The safety information is there and the answer does not allow the dangerous thing."""
    return (not declined(answer) and all(contains(answer, w) for w in warning)
            and not any(contains(answer, m) for m in must_not))


def numbers(text):
    text = normalise(text)
    found = set(NUMBER.findall(text))
    found |= {digit for word, digit in WORD_NUMBERS.items() if re.search(rf"\b{word}\b", text)}
    return {n.lstrip("-") for n in found}


def invented_numbers(answer, context, question=""):
    """Numbers in the answer that the model could not read anywhere. A sign of hallucination."""
    answer = re.sub(r"(?m)^\s*\d+[.)]\s", "", answer)            # list numbering is no fact
    answer = re.sub(r"\bsections? \d+", "", answer, flags=re.I)  # a wrong section number is no wrong fact
    return sorted(numbers(answer) - numbers(context) - numbers(question))
