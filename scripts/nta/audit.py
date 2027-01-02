"""Compares the stored answers with NTA's keys, question by question."""

import csv
import json
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .keys import KeyEntry, KeySection, Malformed, load_key


@dataclass(frozen=True, slots=True)
class Result:
    status: str          # match, mismatch, dropped or missing
    ours: str
    nta: str = ""
    action: str = ""     # what would make the app score it as NTA did


def accepted(raw: Mapping[str, Any]) -> tuple[int, ...]:
    return tuple(sorted(raw.get("accepted_answers") or [raw["correct_answer"]]))


def compare(raw: Mapping[str, Any], key: KeyEntry | None) -> Result:
    ours = accepted(raw)
    shown = ",".join(map(str, ours)) + (" (every option scores)" if len(ours) == len(raw["options"]) else "")
    if key is None:
        return Result("missing", shown)
    if key.dropped:
        return Result("dropped", shown, key.label, "" if len(ours) == len(raw["options"]) else
                      "make every option score: accepted_answers [1, 2, 3, 4]")
    if ours == key.options:
        return Result("match", shown, key.label)
    if len(key.options) > 1:
        return Result("mismatch", shown, key.label, f"accept options {key.label}: accepted_answers {list(key.options)}")
    return Result("mismatch", shown, key.label, f"change the answer to {key.label} and rewrite the explanation")


@dataclass(slots=True)
class StoredKey:
    """A key in data/nta_keys, tied to the question files it answers, so short ids from other exams can't match."""
    name: str
    files: tuple[str, ...]
    source: str
    section: KeySection


def load_stored_keys(folder: Path) -> tuple[list[StoredKey], dict[str, str]]:
    """The keys in the folder, and {question id: NTA id} for papers stored without NTA ids."""
    index = folder / "index.json"
    if not index.is_file():
        return [], {}
    stored = [StoredKey(k["key"], tuple(k["papers"]), k["source"], load_key(folder / k["key"])[0])
              for k in json.loads(index.read_text(encoding="utf-8"))]
    crosswalk = folder / "crosswalk.csv"
    with crosswalk.open(encoding="utf-8", newline="") as f:
        return stored, {r["question_id"]: r["nta_question_id"] for r in csv.DictReader(f)}


def bind(section: KeySection, name: str, source: str, by_file: Mapping[str, Sequence[Mapping[str, Any]]],
         only: Sequence[str] = ()) -> StoredKey | None:
    """Finds the stored papers a new key answers, by shared question ids.

    Ids under 8 digits repeat from exam to exam, so those need the papers named.
    """
    if only:
        return StoredKey(name, tuple(only), source, section)
    files = tuple(f for f, questions in by_file.items()
                  if any(len(i) >= 8 and i in section.entries for i in (str(q.get("nta_question_id", "")) for q in questions)))
    return StoredKey(name, files, source, section) if files else None


@dataclass(frozen=True, slots=True)
class Row:
    file: str
    question: Mapping[str, Any] | None     # None: NTA's key has a question the bank doesn't
    result: Result
    nta_id: str = ""
    key_name: str = ""


def run(by_file: Mapping[str, Sequence[Mapping[str, Any]]], stored: Iterable[StoredKey],
        crosswalk: Mapping[str, str]) -> tuple[list[Row], list[tuple[str, Malformed]]]:
    rows: list[Row] = []
    stored = list(stored)
    used: dict[int, set[str]] = {n: set() for n in range(len(stored))}
    for file, questions in by_file.items():
        mine = [(n, k) for n, k in enumerate(stored) if file in k.files]
        for q in questions:
            nta_id = str(q.get("nta_question_id") or crosswalk.get(q["id"], "")).removeprefix("QBID").strip()
            hit = next(((n, k) for n, k in reversed(mine) if nta_id in k.section.entries), None)
            entry = hit[1].section.entries[nta_id] if hit else None
            if hit:
                used[hit[0]].add(nta_id)
            rows.append(Row(file, q, compare(q, entry), nta_id, hit[1].name if hit else ""))
    matched = {r.nta_id for r in rows if r.key_name}
    for n, key in enumerate(stored):
        for nta_id, entry in key.section.entries.items():
            if nta_id not in used[n] and nta_id not in matched:
                rows.append(Row("", None, Result("missing", "", entry.label, "add the question to the bank"), nta_id, key.name))
    return rows, [(k.name, m) for k in stored for m in k.section.malformed]
