"""The year-wise list of real papers on the Home page: one card per exam session. Nothing here imports Streamlit."""

import re
from collections.abc import Collection, Sequence
from dataclasses import dataclass

from .access import is_book_sourced, is_free
from .mock import PaperChoice
from .model import Question

PAPER1 = "paper1"
FULL_TEST = 150          # Paper 1 (50) + Paper 2 (100), sat together in 3 hours


@dataclass(frozen=True, slots=True)
class SubjectPapers:
    """One subject's questions in one exam session."""
    subject: str
    open: tuple[Question, ...]    # those this student can practise
    total: int                    # with a subscription to the subject

    @property
    def locked(self) -> bool:
        return not self.open


@dataclass(frozen=True, slots=True)
class Session:
    key: str                      # "2025-June"
    label: str                    # "June 2025"
    subjects: tuple[SubjectPapers, ...]

    @property
    def open(self) -> bool:
        return any(not s.locked for s in self.subjects)

    @property
    def official_key(self) -> bool:
        """Every question the student can open is scored by the official answer key."""
        questions = [q for s in self.subjects for q in s.open]
        return bool(questions) and all(q.answer_source == "official_key" for q in questions)


def _in_order(questions: Sequence[Question]) -> list[Question]:
    return sorted(questions, key=lambda q: (q.paper, q.question_no or 0, q.id))


def on_offer(questions: Sequence[Question]) -> list[Question]:
    """Real-paper questions a student has, or can get with a subscription."""
    return [q for q in questions if q.is_dated and (is_free(q) or not is_book_sourced(q))]


def sessions(everything: Sequence[Question], visible: Collection[str], subject_order: Sequence[str]) -> list[Session]:
    """Every exam session with a paper this student can open or unlock, newest first."""
    offered = {q.id for q in on_offer(everything)}
    grouped: dict[str, dict[str, list[Question]]] = {}
    first: dict[str, Question] = {}
    for q in everything:
        if q.is_dated and (q.id in visible or q.id in offered):
            grouped.setdefault(q.session_key, {}).setdefault(q.subject, []).append(q)
            first.setdefault(q.session_key, q)
    out = []
    for key in sorted(grouped, key=lambda k: -first[k].session_order):
        subjects = tuple(SubjectPapers(s, tuple(q for q in _in_order(grouped[key][s]) if q.id in visible), len(grouped[key][s]))
                         for s in subject_order if s in grouped[key])
        out.append(Session(key, first[key].session_label, subjects))
    return out


def _sitting(paper: str) -> str:
    """"Paper 2 (re-exam, 4 Sep 2024)" -> "re-exam, 4 Sep 2024"."""
    found = re.search(r"\((.*)\)", paper)
    return found.group(1) if found else ""


def full_test(session: Session, subject: str) -> PaperChoice | None:
    """Paper 1 and this subject's Paper 2 from the same sitting, as one 3-hour test.
    None unless the student can open both and it is clear which two belong together."""
    def by_paper(subject_id: str) -> dict[str, list[Question]]:
        found: dict[str, list[Question]] = {}
        for s in session.subjects:
            if s.subject == subject_id:
                for q in s.open:
                    found.setdefault(q.paper, []).append(q)
        return found

    first, second = by_paper(PAPER1), by_paper(subject)
    pairs = [(a, b) for a in first for b in second if _sitting(a) == _sitting(b)]
    if len(pairs) != 1:
        return None
    a, b = pairs[0]
    ids = tuple(q.id for q in first[a] + second[b])
    if len(first[a]) != 50 or len(ids) != FULL_TEST:
        return None
    return PaperChoice(f"full:{session.key}", f"{session.label} full test (Paper 1 + Paper 2)", ids)


def timed_paper(session: Session, subject: SubjectPapers) -> PaperChoice:
    """One subject's questions from the session as a timed test."""
    return PaperChoice(f"session:{session.label}", f"{session.label} paper ({len(subject.open)} questions)",
                       tuple(q.id for q in subject.open))
