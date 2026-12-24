"""Finds the manual sections that fit a question (BM25 ranking, no AI model)."""
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

MANUAL = Path(__file__).parent.parent / "data" / "manual.md"
STOP = set("a an and are as at be by can do does for from have how i in is it my of on or the this to what when "
           "where which who with you your camera norvek c20 mean".split())


@dataclass
class Section:
    number: int
    title: str
    text: str


def load_manual(path=MANUAL):
    parts = re.split(r"^## (\d+) (.+)$", Path(path).read_text(encoding="utf-8"), flags=re.M)[1:]
    return [Section(int(parts[i]), parts[i + 1].strip(), parts[i + 2].strip()) for i in range(0, len(parts), 3)]


def words(text):
    found = re.findall(r"[a-z0-9]+(?:\.[0-9]+)*", text.lower())
    # simple stemming, so that "screws" finds "screw" and "cleaning" finds "clean"
    return [re.sub(r"(ing|ed|es|s)$", "", w) if len(w) > 4 else w for w in found if w not in STOP]


class Retriever:
    def __init__(self, sections):
        self.sections = sections
        self.counts = [Counter(words(f"{s.title} {s.title} {s.text}")) for s in sections]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.mean = sum(self.lengths) / len(self.lengths)
        self.seen_in = Counter(w for c in self.counts for w in c)

    def search(self, question, top=3):
        scores = []
        for section, count, length in zip(self.sections, self.counts, self.lengths):
            score = 0.0
            for w in set(words(question)):
                if w in count:
                    rarity = math.log(1 + (len(self.sections) - self.seen_in[w] + 0.5) / (self.seen_in[w] + 0.5))
                    score += rarity * count[w] * 2.5 / (count[w] + 1.5 * (0.25 + 0.75 * length / self.mean))
            scores.append((score, section))
        ranked = sorted(scores, key=lambda s: (-s[0], s[1].number))
        return [section for score, section in ranked[:top] if score > 0]
