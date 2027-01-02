"""Compares questions by their words (TF-IDF), for near-duplicates and for topic tags."""

import math
import re
import unicodedata
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .formatting import texts

TOKEN = re.compile(r"[a-z0-9]+|[\u0900-\u097f]+")
COMMON = 0.2              # a word in more than a fifth of the questions says nothing about the topic
NEAR_DUPLICATE = 0.7      # below this, pairs in the real bank are mostly different questions on one topic


def tokens(raw: Mapping[str, Any], passage: bool = False) -> Counter:
    words = texts(raw if passage else {**raw, "passage": None, "prompt": None})
    folded = unicodedata.normalize("NFD", " ".join(words).lower())
    found = TOKEN.findall("".join(c for c in folded if not "\u0300" <= c <= "\u036f"))
    return Counter(found + [f"~{w[:5]}" for w in found if len(w) > 5])      # stems, so yamas meets yama


class TextIndex:
    def __init__(self, questions: Sequence[Mapping[str, Any]]):
        self.questions = questions
        counts = [tokens(q) for q in questions]
        self.df = Counter(t for c in counts for t in c)
        self.size = len(questions)
        self.vectors = [self._weigh(c) for c in counts]
        self.postings: dict[str, list[tuple[int, float]]] = defaultdict(list)
        for i, vector in enumerate(self.vectors):
            for t, x in vector.items():
                self.postings[t].append((i, x))

    def _weigh(self, counts: Counter) -> dict[str, float]:
        common = max(self.size * COMMON, 50)        # a small bank is too small to call a word common
        vector = {t: (1 + math.log(n)) * math.log((self.size + 1) / (self.df[t] or 1))
                  for t, n in counts.items() if self.df[t] <= common}
        length = math.sqrt(sum(x * x for x in vector.values()))
        return {t: x / length for t, x in vector.items()} if length else {}

    def vector(self, raw: Mapping[str, Any]) -> dict[str, float]:
        return self._weigh(tokens(raw))

    def neighbours(self, vector: Mapping[str, float]) -> dict[int, float]:
        scores: dict[int, float] = defaultdict(float)
        for t, x in vector.items():
            for j, y in self.postings.get(t, ()):
                scores[j] += x * y
        return scores


@dataclass(frozen=True, slots=True)
class Pair:
    first: Mapping[str, Any]
    second: Mapping[str, Any]
    similarity: float

    @property
    def same_answer(self) -> bool:
        return not _accepted_texts(self.first).isdisjoint(_accepted_texts(self.second))


def _accepted_texts(raw: Mapping[str, Any]) -> set[str]:
    numbers = raw.get("accepted_answers") or [raw.get("correct_answer")]
    options = raw.get("options") or []
    return {" ".join(TOKEN.findall(options[n - 1].lower())) for n in numbers if isinstance(n, int) and 0 < n <= len(options)}


def near_duplicates(questions: Sequence[Mapping[str, Any]], index: TextIndex, threshold: float = NEAR_DUPLICATE) -> list[Pair]:
    """Pairs in the same subject, most alike first. Nothing is merged: each question keeps its own year."""
    found = []
    for i, vector in enumerate(index.vectors):
        for j, score in index.neighbours(vector).items():
            if j < i and score >= threshold and questions[i].get("subject") == questions[j].get("subject"):
                found.append(Pair(questions[j], questions[i], min(score, 1.0)))
    return sorted(found, key=lambda p: -p.similarity)
