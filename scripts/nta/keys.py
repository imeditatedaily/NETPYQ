"""NTA answer keys: which option numbers score for each question id.

NTA prints one correct option ("3"), several ("1&2", "3, 4", "2,3 & 4") or a
dropped question ("D", "Dropped"). Some keys give the long option ID instead
of the option number; those are resolved through the question paper.
"""

import re
from dataclasses import dataclass, field, replace
from pathlib import Path

from . import files

DROPPED = re.compile(r"(?:d|drop|dropped)\.?", re.I)
SEPARATOR = r"\s*(?:,|&|/|\band\b|\bor\b)\s*"
NUMBERS = rf"[1-4](?:{SEPARATOR}(?:&\s*)?[1-4])*"
LONG_IDS = rf"\d{{4,}}(?:{SEPARATOR}\d{{4,}})*"
DROP_WORDS = r"(?:Dropped|DROPPED|dropped|Drop|DROP|D)"


class KeyProblem(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class KeyEntry:
    question_id: str
    options: tuple[int, ...] = ()       # option numbers that score
    option_ids: tuple[str, ...] = ()    # the key gave option IDs that still need the question paper
    dropped: bool = False
    raw: str = ""

    @property
    def scores(self) -> tuple[int, ...]:
        """Every option scores on a dropped question, as in NTA's marking scheme."""
        return (1, 2, 3, 4) if self.dropped else self.options

    @property
    def label(self) -> str:
        return "Dropped" if self.dropped else ",".join(map(str, self.options or self.option_ids))


@dataclass(frozen=True, slots=True)
class Malformed:
    line: int
    text: str
    reason: str


@dataclass(slots=True)
class KeySection:
    """One subject and shift of a key."""
    subject: str = ""
    exam_date: str = ""
    shift: str = ""
    entries: dict[str, KeyEntry] = field(default_factory=dict)
    malformed: list[Malformed] = field(default_factory=list)
    conflicts: set[str] = field(default_factory=set)

    def add(self, entry: KeyEntry, line: int) -> None:
        old = self.entries.get(entry.question_id)
        same = old and (old.scores, old.option_ids, old.dropped) == (entry.scores, entry.option_ids, entry.dropped)
        if entry.question_id in self.conflicts or (old and not same):
            self.entries.pop(entry.question_id, None)
            self.conflicts.add(entry.question_id)
            self.malformed.append(Malformed(line, f"{entry.question_id} {entry.raw}",
                                            "the question is listed twice with different answers"))
        else:
            self.entries[entry.question_id] = entry

    def bad(self, line: int, text: str, reason: str) -> None:
        self.malformed.append(Malformed(line, text.strip(), reason))


def parse_answer(question_id: str, answer: str, option_ids: tuple[str, ...] = ()) -> KeyEntry:
    answer = answer.strip()
    if DROPPED.fullmatch(answer):
        return KeyEntry(question_id, dropped=True, raw=answer)
    if re.fullmatch(NUMBERS, answer):
        return KeyEntry(question_id, options=tuple(sorted({int(n) for n in re.findall(r"[1-4]", answer)})), raw=answer)
    ids = tuple(re.findall(r"\d+", answer))
    if not ids or re.sub(r"[\d\s,&/]|\band\b|\bor\b", "", answer):
        raise KeyProblem(f'"{answer}" is not an option number, an option ID or "Dropped"' if answer else "no answer given")
    entry = KeyEntry(question_id, option_ids=ids, raw=answer)
    if option_ids:
        return resolve(entry, option_ids)
    if any(len(i) < 4 for i in ids):
        raise KeyProblem(f'"{answer}" is not an option number from 1 to 4')
    return entry


def resolve(entry: KeyEntry, option_ids: tuple[str, ...]) -> KeyEntry:
    """Turns option IDs into option numbers, using the order of the options on the paper."""
    if not entry.option_ids:
        return entry
    unknown = [i for i in entry.option_ids if i not in option_ids]
    if unknown:
        raise KeyProblem(f"option ID {', '.join(unknown)} is not one of this question's options")
    return replace(entry, options=tuple(sorted({option_ids.index(i) + 1 for i in entry.option_ids})), option_ids=())


def parse_key_text(text: str) -> list[KeySection]:
    """Reads the text of a published key. Every page repeats its heading, so pages of one shift are joined."""
    sections: list[KeySection] = []
    rows: dict[int, list[tuple[int, str]]] = {}
    head = {"subject": "", "exam_date": "", "shift": ""}
    current: KeySection | None = None
    for number, line in enumerate(text.splitlines(), 1):
        if re.match(r"\s*\d{4,}(?=\s|$)", line):
            if current is None:
                current = next((s for s in sections if (s.subject, s.exam_date, s.shift) == tuple(head.values())), None)
                if current is None:
                    current = KeySection(**head)
                    sections.append(current)
            rows.setdefault(id(current), []).append((number, line))
            continue
        for name, pattern in (("subject", r"Subject\s*:\s*(.+?)(?:\s{3,}|$)"),
                              ("exam_date", r"Exam Date\s*:\s*([\d.\-/]+)"),
                              ("shift", r"Shift\s*:\s*(\w+(?: \d)?)")):
            if found := re.search(pattern, line):
                if current is not None:      # the heading of the next page
                    current, head = None, {"subject": "", "exam_date": "", "shift": ""}
                head[name] = found[1].strip()
    for section in sections:
        _read_rows(section, rows[id(section)])
    return sections


def _read_rows(section: KeySection, rows: list[tuple[int, str]]) -> None:
    pair = re.compile(rf"\s*(\d{{4,}})\s+({DROP_WORDS}|{NUMBERS})(?=\s|$)")
    if not any(re.search(rf"\d{{4,}}\s+{NUMBERS}(?=\s|$)", line) for _, line in rows):
        pair = re.compile(rf"\s*(\d{{4,}})\s+({DROP_WORDS}|{LONG_IDS})(?=\s|$)")   # the key gives option IDs
    for number, line in rows:
        at = 0
        while line[at:].strip():
            if found := pair.match(line, at):
                section.add(parse_answer(found[1], found[2]), number)
                at = found.end()
                continue
            # Skip to the next question id, so one bad cell never shifts its neighbours.
            following = re.compile(r"(?<!\S)\d{4,}(?=\s|$)").search(line, at + re.match(r"\s*\S+", line[at:]).end())
            end = following.start() if following else len(line)
            section.bad(number, line[at:end], "not a question ID followed by an option number, several, or Dropped")
            at = end


ANSWER_COLUMNS = ("correct option id s", "correct option id", "correct option ids", "correct opt id", "correct option no",
                  "correct option", "correct options", "correct answer", "answer", "nta answer")
ID_COLUMNS = ("question id", "ques id", "nta question id", "qbid")


def option_ids_of(row: dict[str, object]) -> tuple[str, ...]:
    ids = tuple(files.pick(row, f"option {n} id", f"option id {n}", f"option{n} id") for n in (1, 2, 3, 4))
    return ids if all(ids) else ()


def parse_key_rows(rows: list[tuple[int, dict[str, object]]]) -> KeySection:
    section = KeySection()
    for line, row in rows:
        question_id = re.sub(r"(?i)^qbid\s*:?\s*", "", files.pick(row, *ID_COLUMNS))
        text = ", ".join(str(v) for v in row.values())
        if "#cells" in row:
            section.bad(line, text, str(row["#cells"]))
        elif not question_id.isdigit():
            section.bad(line, text, f'"{question_id}" is not a question ID' if question_id else "no question ID")
        else:
            try:
                section.add(parse_answer(question_id, files.pick(row, *ANSWER_COLUMNS), option_ids_of(row)), line)
            except KeyProblem as e:
                section.bad(line, text, str(e))
    return section


def load_key(path: Path) -> list[KeySection]:
    if path.suffix.lower() in files.TABLES:
        sections = [parse_key_rows(files.read_rows(path))]
    else:
        sections = parse_key_text(files.read_text(path))
    if not any(s.entries for s in sections):
        raise files.UnreadableFile(f"{path.name}: no answer-key rows found")
    return sections
