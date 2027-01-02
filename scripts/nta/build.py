"""Turns a parsed question, its key entry and the reviewer's notes into a record the app loads."""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from pyq.bank import build_bank

from . import formatting
from .keys import KeyEntry
from .papers import PaperQuestion

PAPER = {"yoga": ("YOGA", "P2", "Paper 2", 3), "paper1": ("P1", "", "Paper 1", 2)}
ALLOWED = {"id", "subject", "exam_year", "exam_cycle", "paper", "question_no", "nta_question_id", "source", "answer_source",
           "question_type", "question_text", "lists", "items", "item_style", "passage", "table", "assertion", "reason",
           "prompt", "options", "correct_answer", "accepted_answers", "detailed_explanation", "macro_unit", "micro_topic",
           "trend_analysis", "references", "source_ids"}
# Formatting problems that would mislead a student; the rest are reported but don't stop a paper.
BLOCKING = {"broken-characters", "broken-table", "table-debris", "bad-option-code", "assertion-reason", "options",
            "explanation-mismatch"}


@dataclass(frozen=True, slots=True)
class Session:
    year: int
    cycle: str
    note: str
    suffix: str = ""        # tells two papers of one session apart, e.g. "S1"

    def question_id(self, subject: str, number: int) -> str:
        prefix, paper, _, width = PAPER[subject]
        parts = [prefix, f"{self.year}{self.cycle[:3].upper()}", self.suffix, paper, f"Q{number:0{width}d}"]
        return "-".join(p for p in parts if p)


def build_record(q: PaperQuestion, key: KeyEntry | None, session: Session, notes: Mapping[str, str]) -> dict[str, Any]:
    """Nothing is guessed: what neither the paper, the key nor the reviewer gives stays empty and fails validation."""
    text = notes.get("question_text") or q.text
    options = [notes.get(f"option_{n}") or (q.options[n - 1] if len(q.options) >= n else "") for n in (1, 2, 3, 4)]
    structured = dict(q.fields) or structure(text, options)
    structured.setdefault("question_text", text)
    record: dict[str, Any] = {
        "id": session.question_id(q.subject, q.question_no) if q.subject in PAPER and q.question_no else "",
        "subject": q.subject, "exam_year": session.year, "exam_cycle": session.cycle,
        "paper": PAPER[q.subject][2] if q.subject in PAPER else "", "question_no": q.question_no,
        "nta_question_id": q.nta_id, "source": {"type": "official", "note": session.note},
        "answer_source": "official_key" if key else "unverified", **structured, "options": options}
    if passage := notes.get("passage") or q.passage:
        record["passage"] = passage
    scores = key.scores if key else ()
    chosen = notes.get("correct_answer", "").strip()
    if chosen.isdigit():
        record["correct_answer"] = int(chosen)
    elif scores and not key.dropped:
        record["correct_answer"] = scores[0]
    else:
        record["correct_answer"] = None
    if len(scores) > 1:
        record["accepted_answers"] = list(scores)
    for name in ("detailed_explanation", "macro_unit", "micro_topic"):
        record[name] = notes.get(name, "").strip()
    return record


LETTERED = re.compile(r"(?m)^\s*\(?([A-F])[.)]\s*(.+?)\s*$")
PROMPT = re.compile(r"(?im)^\s*((?:in the light of|choose the|select the|नीचे दिए गए|उपर्युक्त कथन).*)\Z", re.S)


def structure(text: str, options: Sequence[str]) -> dict[str, Any]:
    """Splits the running text of a question into the app's fields for its format."""
    prompt = ""
    if (found := PROMPT.search(text)) and found.start() > 0:
        prompt, text = " ".join(found[1].split()), text[:found.start()].strip()
    out: dict[str, Any] = {"question_type": "mcq", "question_text": text}

    ar = re.search(r"(?:Assertion|अभिकथन)\s*(?:\(\s*A\s*\)|\bA\b)?\s*[:：]\s*(.+?)\s*(?:Reasons?|तर्क|कारण)\s*(?:\(\s*R\s*\)|\bR\b)?\s*[:：]\s*(.+)\Z",
                   text, re.S | re.I)
    pairs = re.findall(r"(?m)^\s*\(?([A-F])[.)]\s*(.+?)\s{2,}\(?(I{1,3}|IV|V|VI)[.)]\s*(.+?)\s*$", text)
    items = LETTERED.findall(text)
    if ar:
        out.update(question_type="assertion_reason", assertion=" ".join(ar[1].split()), reason=" ".join(ar[2].split()),
                   question_text=text[:ar.start()].strip() or "Given below are two statements: one is labelled as "
                                 "Assertion (A) and the other is labelled as Reason (R).")
    elif re.search(r"\blist[ -]*(?:I|1)\b|सूची", text, re.I) and (pairs or any(re.search(r"A\s*-\s*I", o) for o in options)):
        first = re.search(r"(?m)^\s*\(?A[.)]", text)
        out.update(question_type="match", question_text=text[:first.start()].strip() if first else text,
                   lists={"list_i": {"title": "List I", "items": [p[1] for p in pairs]},
                          "list_ii": {"title": "List II", "items": [p[3] for p in pairs]}})
    elif len(items) >= 2 and [letter for letter, _ in items] == list("ABCDEF"[:len(items)]):
        letters = [re.findall(r"\b[A-F]\b", o) for o in options]
        ordered = len(options) > 1 and all(sorted(x) == sorted(letters[0]) and len(x) == len(items) for x in letters)
        out.update(question_type="sequence" if ordered else "statements", items=[t for _, t in items],
                   question_text=text[:LETTERED.search(text).start()].strip())
    if prompt:
        out["prompt"] = prompt
    return out


def validate(records: Sequence[dict[str, Any]], existing: Sequence[dict[str, Any]],
             topics: Mapping[str, Mapping[str, str]]) -> dict[str, list[str]]:
    """{question id: errors}, using the app's own loader, so a record passes here only if the app would show it."""
    errors: dict[str, list[str]] = {}

    def add(record, *messages: str) -> None:
        errors.setdefault(record["id"] or f"NTA {record.get('nta_question_id')}", []).extend(messages)

    taken_ids = {q["id"] for q in existing}
    taken_nta = {str(q["nta_question_id"]): q["id"] for q in existing if q.get("nta_question_id")}
    seen: set[str] = set()
    for record in records:
        if unknown := sorted(set(record) - ALLOWED):
            add(record, f"fields the app does not know: {', '.join(unknown)}")
        if record.get("correct_answer") is None:
            add(record, "NTA dropped this question: put the answer to show students in correct_answer"
                if len(record.get("accepted_answers", [])) == 4 else "no answer in the key")
        if record["id"] in taken_ids:
            add(record, "already in the question bank; it is not overwritten")
        elif record.get("nta_question_id") in taken_nta:
            add(record, f"NTA question ID is already in the bank as {taken_nta[record['nta_question_id']]}")
        if record["id"] in seen:
            add(record, "two questions in this paper get the same id")
        seen.add(record["id"])
        if record.get("subject") not in ("yoga", "paper1"):
            add(record, "subject is unknown: pass --subject yoga or --subject paper1")
        for issue in formatting.check(record):
            if issue.code in BLOCKING:
                add(record, str(issue))
        for problem in build_bank([(record, "")], topic_notes=topics).problems:
            add(record, *(e for e in problem.errors if not (e.startswith('"correct_answer"') and record["correct_answer"] is None)))
    return errors


