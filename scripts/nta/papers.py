"""NTA question papers: response sheets, master papers and CSV/JSON exports.

NTA prints most questions as pictures, so a PDF often gives only the question
and option IDs. Those questions come back with empty text, to be filled in on
the review sheet. Candidate details and chosen options are never read.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import files, keys


@dataclass(frozen=True, slots=True)
class PaperQuestion:
    nta_id: str
    question_no: int | None = None
    subject: str = ""                       # "paper1" or "yoga"
    text: str = ""
    options: tuple[str, ...] = ()
    option_ids: tuple[str, ...] = ()
    passage: str = ""
    fields: dict = field(default_factory=dict)   # app fields given directly by a CSV/JSON export
    problems: tuple[str, ...] = ()


def parse_paper_text(text: str) -> list[PaperQuestion]:
    text = text.replace("\\.", ".").replace("\\[", "[").replace("\\]", "]")   # escapes left by Drive's text export
    if re.search(r"Question Number\s*:\s*\d+\s+Question Id\s*:", text):
        found = _master(text)
    elif re.search(r"QBID\s*:", text):
        found = _qbid(text)
    else:
        found = _response_sheet(text)
    # Bilingual papers print every question twice; the first (English) copy is kept.
    unique: dict[str, PaperQuestion] = {}
    for q in found:
        unique.setdefault(q.nta_id, q)
    return list(unique.values())


def _sections(text: str, pattern: str) -> list[tuple[int, str]]:
    return [(m.start(), "paper1" if "general" in m[1].lower() else "yoga") for m in re.finditer(pattern, text, re.M | re.I)]


def _subject_at(sections: list[tuple[int, str]], position: int) -> str:
    return next((s for start, s in reversed(sections) if start <= position), "")


def _response_sheet(text: str) -> list[PaperQuestion]:
    sections = _sections(text, r"Section\s*:\s*(General Paper|.*Yoga.*)$")
    out, last = [], 0
    for m in re.finditer(r"Question ID\s*:\s*(\d+)((?:\s*Option \d ID\s*:\s*\d+)*)", text):
        before = text[last:m.start()]
        numbers = re.findall(r"(?m)^\s*Q\.\s*(\d+)(?!\d)", before)
        ids = tuple(re.findall(r"Option \d ID\s*:\s*(\d+)", m[2]))
        body = re.split(r"(?m)^\s*Q\.\s*\d+", before)[-1]
        stem, _, listed = body.partition("Options")
        options = _numbered(listed.split("Question Type")[0])
        out.append(_question(m[1], int(numbers[-1]) if numbers else None, _subject_at(sections, m.start()),
                             _tidy(stem), options, ids))
        last = m.end()
    return out


def _master(text: str) -> list[PaperQuestion]:
    sections = _sections(text, r"^\s*(General Paper|Yoga)\s*$")
    passages: dict[int, str] = {}
    for m in re.finditer(r"Question Numbers\s*:\s*\((\d+) to (\d+)\)\s*Question Label\s*:\s*Comprehension\s*(.*?)"
                         r"(?=Question Number\s*:|\Z)", text, re.S):
        for n in range(int(m[1]), int(m[2]) + 1):
            passages.setdefault(n, _tidy(re.sub(r"(?mi)^\s*Sub questions\s*$", "", m[3])))
    out = []
    for m in re.finditer(r"Question Number\s*:\s*(\d+)\s+Question Id\s*:\s*(\d+)(.*?)"
                         r"(?=Question Number\s*:|Question Id\s*:|Section Id\s*:|\Z)", text, re.S):
        number, block = int(m[1]), m[3]
        body, _, listed = block.partition("Options :") if "Options :" in block else block.partition("Options:")
        body = re.split(r"Wrong Marks\s*:\s*[\d.]+", body)[-1]
        ids = tuple(i for i, _ in re.findall(r"(?m)^\s*(\d{5,})\s*[.,]\s*([1-4])\s*$", listed))
        stem, options = _split_options(body)
        out.append(_question(m[2], number, _subject_at(sections, m.start()), stem, options, ids, passages.get(number, "")))
    return out


def _qbid(text: str) -> list[PaperQuestion]:
    out = []
    for m in re.finditer(r"Sl\.? ?No\.?\s*(\d+)\s*QBID\s*:\s*(\d+)(.*?)(?=Sl\.? ?No\.?\s*\d+\s*QBID|\Z)", text, re.S):
        body = re.split(r"(?m)^\s*\(?(?:Option )?1\)? ?(?:\[|\)|1\b)", m[3])[0]
        stem, options = _split_options(body)
        ids = tuple(dict.fromkeys(re.findall(r"\[(?:Option ID\s*=?\s*)?(\d{4,})\]", m[3])))[:4]
        out.append(_question(m[2], int(m[1]), "", stem, options, ids))
    return out


def _question(nta_id, number, subject, text, options, option_ids, passage="") -> PaperQuestion:
    problems = []
    if len(option_ids) != 4:
        problems.append(f"{len(option_ids)} option IDs on the paper, not 4")
        option_ids = ()
    if options == ("1", "2", "3", "4"):       # only the numbers are text; the options are pictures
        options = ()
    if not text:
        problems.append("the question is a picture on this paper: type its text on the review sheet")
    elif len(options) != 4:
        problems.append(f"{len(options)} of 4 options read from the paper")
    return PaperQuestion(nta_id, number, subject, text, options, option_ids, passage, problems=tuple(problems))


def _numbered(text: str) -> tuple[str, ...]:
    return tuple(_tidy(t) for t in re.findall(r"(?ms)^\s*[1-4]\s*[.)]\s*(.*?)(?=^\s*[1-4]\s*[.)]|\Z)", text))


def _split_options(body: str) -> tuple[str, tuple[str, ...]]:
    """The last run of lines starting 1. 2. 3. 4. holds the options."""
    starts = [(int(m[1]), m.start(), m.end()) for m in re.finditer(r"(?m)^\s*([1-4])\s*[.)]\s*(?=\S)", body)]
    for i in range(len(starts) - 4, -1, -1):
        run = starts[i:i + 4]
        if [n for n, _, _ in run] == [1, 2, 3, 4]:
            ends = [s for _, s, _ in run[1:]] + [len(body)]
            return _tidy(body[:run[0][1]]), tuple(_tidy(body[e:stop]) for (_, _, e), stop in zip(run, ends))
    return _tidy(body), ()


def _tidy(text: str) -> str:
    lines = [re.sub(r"[ \t\f]+", " ", line).strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def _from_rows(rows: list[tuple[int, dict[str, object]]]) -> list[PaperQuestion]:
    out = []
    for line, row in rows:
        nta_id = re.sub(r"(?i)^qbid\s*:?\s*", "", files.pick(row, *keys.ID_COLUMNS))
        number = files.pick(row, "question no", "question number", "q no", "sl no")
        given = row.get("options")
        options = tuple(str(o).strip() for o in given) if isinstance(given, list) else tuple(
            files.pick(row, f"option {n}", f"option {n} text") for n in (1, 2, 3, 4))
        problems = [f"line {line}: {row['#cells']}"] if "#cells" in row else []
        problems += [f"line {line}: option {n} is empty" for n, o in enumerate(options, 1) if not o]
        if not nta_id.isdigit():
            problems.append(f"line {line}: no question ID")
        if not number.isdigit():
            problems.append(f"line {line}: no question number")
        text = files.pick(row, "question", "question text", "text")
        if not text:
            problems.append(f"line {line}: no question text")
        subject = files.pick(row, "subject", "section").lower()
        subject = "paper1" if subject in ("paper1", "paper 1", "general paper") else "yoga" if "yoga" in subject else ""
        # A JSON export may already carry the app's structured fields.
        extra = {name.replace(" ", "_"): row[name] for name in
                 ("question type", "items", "item style", "lists", "table", "assertion", "reason", "prompt") if row.get(name)}
        out.append(PaperQuestion(nta_id, int(number) if number.isdigit() else None, subject, text, options,
                                 keys.option_ids_of(row), files.pick(row, "passage"), extra, tuple(problems)))
    return out


def load_paper(path: Path) -> list[PaperQuestion]:
    if path.suffix.lower() in files.TABLES:
        found = _from_rows(files.read_rows(path))
    else:
        found = parse_paper_text(files.read_text(path))
    if not found:
        raise files.UnreadableFile(f"{path.name}: no questions found")
    return found
