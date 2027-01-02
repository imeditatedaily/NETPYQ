"""Suggests a syllabus unit and micro-topic, and says when a person should decide.

Two simple methods vote: the most similar tagged questions, and the average
wording of each unit. A tag is accepted only when both agree and their combined
share is at least CONFIDENT. The `tags` command measures how often such tags
agree with the tags already in the bank.
"""

import math
from collections import defaultdict
from collections.abc import Callable, Container, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .similarity import TextIndex

CONFIDENT = 0.55
NEIGHBOURS = 12
MIN_OVERLAP = 0.15        # nearest question must share at least this much wording


@dataclass(frozen=True, slots=True)
class Tag:
    unit: str
    topic: str
    confidence: float
    needs_review: bool
    reason: str = ""


class Tagger:
    def __init__(self, questions: Sequence[Mapping[str, Any]], index: TextIndex | None = None):
        self.questions = questions
        self.index = index or TextIndex(questions)
        self.sums: dict[tuple[str, str], dict[str, float]] = defaultdict(lambda: defaultdict(float))
        self.lengths: dict[tuple[str, str], float] = {}
        self._count(range(len(questions)), 1)

    def _count(self, members: Iterable[int], sign: int) -> None:
        """Adds questions to (or takes them out of) the average wording of their units."""
        changed = set()
        for i in members:
            key = self.questions[i]["subject"], self.questions[i]["macro_unit"]
            changed.add(key)
            for t, x in self.index.vectors[i].items():
                self.sums[key][t] += sign * x
        for key in changed:
            self.lengths[key] = math.sqrt(sum(x * x for x in self.sums[key].values()))

    def suggest(self, raw: Mapping[str, Any], skip: Container[int] = ()) -> Tag:
        subject, vector = raw.get("subject"), self.index.vector(raw)
        near = sorted(((score, i) for i, score in self.index.neighbours(vector).items()
                       if self.questions[i]["subject"] == subject and i not in skip), reverse=True)[:NEIGHBOURS]
        by_unit: dict[str, float] = defaultdict(float)
        for score, i in near:
            by_unit[self.questions[i]["macro_unit"]] += score * score
        by_wording = {}
        for (s, unit), total in self.sums.items():
            if s == subject and self.lengths[s, unit] > 1e-9:
                by_wording[unit] = (sum(x * total.get(t, 0) for t, x in vector.items()) / self.lengths[s, unit]) ** 2
        a, b = sum(by_unit.values()), sum(by_wording.values())
        if not a or not b:
            return Tag("", "", 0, True, "no similar question in the bank")
        share = {u: (by_unit.get(u, 0) / a + by_wording[u] / b) / 2 for u in by_wording}
        unit = max(share, key=share.get)
        topics: dict[str, float] = defaultdict(float)
        for score, i in near:
            if self.questions[i]["macro_unit"] == unit:
                topics[self.questions[i]["micro_topic"]] += score * score
        reason = ""
        if max(by_unit, key=by_unit.get) != max(by_wording, key=by_wording.get):
            reason = "the two methods disagree"
        elif near[0][0] < MIN_OVERLAP:
            reason = "no closely similar question"
        elif share[unit] < CONFIDENT:
            reason = "low confidence"
        return Tag(unit, max(topics, key=topics.get, default=""), round(share[unit], 2), bool(reason), reason)

    def check_all(self, paper_of: Callable[[Mapping[str, Any]], object]) -> list[Tag]:
        """A suggestion for every question, made as if its own paper were not in the bank."""
        papers: dict[object, set[int]] = defaultdict(set)
        for i, q in enumerate(self.questions):
            papers[paper_of(q)].add(i)
        out: dict[int, Tag] = {}
        for members in papers.values():
            self._count(members, -1)
            out.update({i: self.suggest(self.questions[i], skip=members) for i in members})
            self._count(members, 1)
        return [out[i] for i in range(len(self.questions))]
