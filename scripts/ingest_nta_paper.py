#!/usr/bin/env python3
"""Adds NTA papers to the question bank, and checks the bank against NTA's answer keys.

    python scripts/ingest_nta_paper.py audit                         # mismatch_report.csv for the whole bank
    python scripts/ingest_nta_paper.py audit --key key.pdf           # the same, with one more key
    python scripts/ingest_nta_paper.py duplicates                    # near-duplicates across years
    python scripts/ingest_nta_paper.py tags                          # units that a person should check
    python scripts/ingest_nta_paper.py ingest paper.pdf --key key.pdf --year 2026 --cycle December --dry-run

See scripts/README.md. Only `ingest` without --dry-run changes data/, and only when every question is valid.
"""

import argparse
import csv
import json
import os
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pyq.bank import read_topic_notes  # noqa: E402
from pyq.model import CYCLES  # noqa: E402
from scripts.nta import audit, build, formatting, keys, papers, similarity, tagging  # noqa: E402
from scripts.nta.files import UnreadableFile  # noqa: E402

SUBJECTS = ("paper1", "yoga")
REVIEW_COLUMNS = ["nta_question_id", "question_no", "id", "nta_key", "problems", "question_text", "option_1", "option_2",
                  "option_3", "option_4", "passage", "correct_answer", "macro_unit", "micro_topic", "suggested_unit",
                  "suggested_topic", "tag_confidence", "tag_note", "near_duplicates", "detailed_explanation"]


def load_files(data: Path) -> dict[str, list[dict]]:
    """{file name without .json: its Paper 1 and Yoga questions}"""
    found = {}
    for path in sorted((data / "questions").glob("*.json")):
        questions = [q for q in json.loads(path.read_text(encoding="utf-8")) if q.get("subject") in SUBJECTS]
        if questions:
            found[path.stem] = questions
    return found


def write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:      # the BOM makes Excel show Devanagari
        writer = csv.DictWriter(f, columns)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {path} ({len(rows)} rows)")


def session_of(q: dict) -> str:
    return f"{q['exam_cycle']} {q['exam_year']}" if q.get("exam_year") else "Practice set"


def lexicon(data: Path, by_file: dict[str, list[dict]]) -> dict[str, str]:
    everything = [q for questions in by_file.values() for q in questions]
    sources = [t for q in everything for t in (q["detailed_explanation"], *formatting.texts(q))]
    sources += [p.read_text(encoding="utf-8") for p in sorted((data / "notes").glob("*.md"))]
    english = [t for q in everything if q["subject"] == "paper1" for t in formatting.texts(q)]
    return formatting.diacritic_lexicon(sources, plain=english)


# --- commands -----------------------------------------------------------------------------------

def cmd_audit(args) -> int:
    by_file = load_files(args.data)
    stored, crosswalk = audit.load_stored_keys(args.data / "nta_keys")
    for path in args.key:
        bound = [b for s in _sections(path, args.key_subject)
                 if (b := audit.bind(s, path.name, str(path), by_file, args.papers))]
        if not bound:
            print(f"{path.name}: none of its question IDs are in the bank. If its IDs are short, name the papers it answers "
                  "with --papers.", file=sys.stderr)
            return 2
        stored += bound
    rows, malformed = audit.run(by_file, stored, crosswalk)
    words = lexicon(args.data, by_file)
    practice_note = "practice question: NTA has no key for it"
    out = []
    for r in rows:
        q = r.question
        issues = "; ".join(map(str, formatting.check(q))) if q else ""
        missing = formatting.missing_diacritics(q, words) if q and q["subject"] == "yoga" else {}
        note = r.key_name or ("" if q is None else practice_note if not q.get("exam_year") else
                              "marked official_key, but that key file is not in data/nta_keys"
                              if q.get("answer_source") == "official_key" else "no NTA key file for this paper")
        out.append({
            "question_id": q["id"] if q else "", "our_answer": r.result.ours, "nta_key": r.result.nta,
            "status": r.result.status, "action_needed": r.result.action, "formatting_issues": issues,
            "missing_diacritics": "; ".join(f"{a} -> {b}" for a, b in missing.items()),
            "subject": q["subject"] if q else "", "session": session_of(q) if q else "", "paper": q.get("paper", "") if q else "",
            "question_no": q.get("question_no", "") if q else "", "nta_question_id": r.nta_id,
            "answer_source": q.get("answer_source", "") if q else "", "key_used": note, "file": r.file})
    write_csv(args.out / "mismatch_report.csv", list(out[0]), out)

    bank = [r for r in out if r["question_id"]]
    print(f"\n{len(bank)} questions: " + ", ".join(f"{n} {s}" for s, n in Counter(r["status"] for r in bank).most_common()))
    print(f"{len(out) - len(bank)} questions in NTA's keys are not in the bank")
    for r in bank:
        if r["action_needed"]:
            print(f"  {r['question_id']}: ours {r['our_answer']}, NTA {r['nta_key']}. {r['action_needed']}")
    broken = [r for r in bank if r["formatting_issues"]]
    print(f"{len(broken)} questions with formatting problems")
    for r in broken:
        print(f"  {r['question_id']}: {r['formatting_issues']}")
    print(f"{sum(bool(r['missing_diacritics']) for r in bank)} Yoga questions spell Sanskrit without diacritics")
    _print_malformed(malformed)
    return 0


def cmd_duplicates(args) -> int:
    questions = [q for qs in load_files(args.data).values() for q in qs]
    pairs = similarity.near_duplicates(questions, similarity.TextIndex(questions), args.threshold)
    rows = []
    for p in pairs:
        a, b = p.first, p.second
        rows.append({"similarity": f"{p.similarity:.2f}", "same_answer_text": "yes" if p.same_answer else "no",
                     "id_1": a["id"], "session_1": session_of(a), "id_2": b["id"], "session_2": session_of(b),
                     "same_session": "yes" if a.get("exam_year") and session_of(a) == session_of(b) else "no",
                     "question_1": a["question_text"], "answer_1": a["options"][a["correct_answer"] - 1],
                     "question_2": b["question_text"], "answer_2": b["options"][b["correct_answer"] - 1]})
    write_csv(args.out / "duplicates.csv", ["similarity", "same_answer_text", "id_1", "session_1", "id_2", "session_2", "same_session",
                                            "question_1", "answer_1", "question_2", "answer_2"], rows)
    exam = sum(bool(p.first.get("exam_year") and p.second.get("exam_year")) for p in pairs)
    print(f"{len(pairs)} pairs: {exam} between exam papers, {len(pairs) - exam} with a practice question. Nothing was merged.")
    return 0


def cmd_tags(args) -> int:
    by_file = load_files(args.data)
    questions = [q for qs in by_file.values() for q in qs]
    file_of = {q["id"]: f for f, qs in by_file.items() for q in qs}
    tags = tagging.Tagger(questions).check_all(lambda q: file_of[q["id"]])
    rows = []
    for q, t in zip(questions, tags):
        agrees = t.unit == q["macro_unit"]
        if not t.needs_review and agrees:
            continue
        rows.append({"question_id": q["id"], "session": session_of(q), "stored_unit": q["macro_unit"],
                     "suggested_unit": t.unit, "confidence": t.confidence,
                     "flag": "different unit, confident" if not t.needs_review else
                             f"{'different unit' if not agrees else 'same unit'}, {t.reason}",
                     "stored_topic": q["micro_topic"], "suggested_topic": t.topic, "question": q["question_text"]})
    rows.sort(key=lambda r: (not r["flag"].endswith(", confident"), r["flag"].startswith("same"), -r["confidence"]))
    write_csv(args.out / "tag_review.csv", ["question_id", "session", "stored_unit", "suggested_unit", "confidence", "flag",
                                            "stored_topic", "suggested_topic", "question"], rows)
    for subject in SUBJECTS:
        mine = [(q, t) for q, t in zip(questions, tags) if q["subject"] == subject]
        sure = [(q, t) for q, t in mine if not t.needs_review]
        right = sum(t.unit == q["macro_unit"] for q, t in sure)
        print(f"{subject}: confident on {len(sure)} of {len(mine)}; {right} ({right / max(1, len(sure)):.0%}) agree with the "
              "stored unit. The rest need a person.")
    return 0


def cmd_ingest(args) -> int:
    found = papers.load_paper(args.paper)
    if args.subject:
        found = [q if q.subject else replace(q, subject=args.subject) for q in found]
    entries, malformed = {}, []
    for path in args.key:
        for section in _sections(path, args.key_subject):
            entries.update(section.entries)
            malformed += [(path.name, m) for m in section.malformed]
    notes = _read_review(args.review)
    by_file = load_files(args.data)
    existing = [q for qs in by_file.values() for q in qs]
    topics, _ = read_topic_notes(args.data / "topics.json")
    session = build.Session(args.year, args.cycle, args.note or f"UGC NET {args.cycle} {args.year}. Answers follow NTA's "
                            "answer key, matched by question ID.", args.suffix)

    records, problems = [], {}
    for q in found:
        try:
            key = keys.resolve(entries[q.nta_id], q.option_ids) if q.nta_id in entries else None
        except keys.KeyProblem as e:
            key, problems[q.nta_id] = None, [str(e)]
        note = notes.get(q.nta_id, {})
        if key and (chosen := note.get("correct_answer")) and chosen not in map(str, key.scores):
            problems[q.nta_id] = [f"the review sheet says {chosen}, but NTA's key gives {key.label}"]
        records.append((q, key, build.build_record(q, key, session, note)))
    made = [r for _, _, r in records]
    tagger = tagging.Tagger(existing) if existing else None
    suggested = {}
    for _, _, r in records:
        tag = tagger.suggest(r) if tagger and r["question_text"] else tagging.Tag("", "", 0, True, "no text to go by")
        suggested[r["nta_question_id"]] = tag
        if not r["macro_unit"] and not tag.needs_review:
            r["macro_unit"] = tag.unit
    errors = build.validate(made, existing, topics)
    together = existing + made
    alike: dict[str, list[str]] = {}
    for p in similarity.near_duplicates(together, similarity.TextIndex(together)):
        if p.second.get("nta_question_id") in suggested:
            alike.setdefault(p.second["nta_question_id"], []).append(
                f"{p.first['id']} ({session_of(p.first)}, {p.similarity:.2f})")

    review = []
    for q, key, r in records:
        tag = suggested[q.nta_id]
        own = problems.get(q.nta_id, []) + errors.get(r["id"] or f"NTA {q.nta_id}", [])
        if not (r["question_text"] and all(r["options"])):
            own = list(q.problems) + [e for e in own if not e.startswith(("options: ", '"options"', '"question_text"'))]
        if not own:
            continue
        problems[q.nta_id] = own
        note = notes.get(q.nta_id, {})
        review.append({
            "nta_question_id": q.nta_id, "question_no": q.question_no, "id": r["id"], "nta_key": key.label if key else "",
            "problems": "; ".join(dict.fromkeys(own)), "question_text": note.get("question_text") or q.text,
            **{f"option_{n}": r["options"][n - 1] for n in (1, 2, 3, 4)}, "passage": r.get("passage", ""),
            "correct_answer": note.get("correct_answer", ""), "macro_unit": r["macro_unit"], "micro_topic": r["micro_topic"],
            "suggested_unit": tag.unit, "suggested_topic": tag.topic, "tag_confidence": tag.confidence, "tag_note": tag.reason,
            "near_duplicates": "; ".join(alike.get(q.nta_id, [])), "detailed_explanation": r["detailed_explanation"]})

    dropped = sum(bool(k and k.dropped) for _, k, _ in records)
    several = sum(bool(k and not k.dropped and len(k.options) > 1) for _, k, _ in records)
    print(f"{len(records)} questions read: {sum(k is not None for _, k, _ in records)} in the key, {dropped} dropped, "
          f"{several} with more than one right option, {len(alike)} similar to an earlier question")
    _print_malformed(malformed)
    if review:
        write_csv(args.out / "review.csv", REVIEW_COLUMNS, review)
        print(f"{len(review)} of {len(records)} questions are not ready. Fill in that file and pass it back with --review. "
              "Nothing in data/ was changed.")
        return 1
    if args.dry_run:
        print(f"Dry run: all {len(made)} questions are valid. Nothing in data/ was changed.")
        return 0
    return _write_papers(made, args)


def _write_papers(made: list[dict], args) -> int:
    targets = {}
    for subject in SUBJECTS:
        questions = [r for r in made if r["subject"] == subject]
        if questions:
            parts = [subject, str(args.year), args.cycle.lower(), args.suffix.lower(), "paper2" if subject == "yoga" else ""]
            targets[args.data / "questions" / ("-".join(p for p in parts if p) + ".json")] = questions
    if there := [p.name for p in targets if p.exists()]:
        print(f"{', '.join(there)} already exists and is not overwritten. Use --suffix for another shift.", file=sys.stderr)
        return 1
    for path, questions in targets.items():
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(questions, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        os.replace(temporary, path)
        print(f"Wrote {path} ({len(questions)} questions). Run the tests before you commit it.")
    return 0


def cmd_save_key(args) -> int:
    """Stores one subject and shift of a published key as a small CSV."""
    sections = _sections(args.file, args.key_subject)
    if len(sections) != 1:
        print(f"{len(sections)} sections match; narrow it with --key-subject: "
              + "; ".join(f"{s.subject} {s.exam_date} {s.shift}" for s in sections[:10]), file=sys.stderr)
        return 1
    _print_malformed([(args.file.name, m) for m in sections[0].malformed])
    args.to.parent.mkdir(parents=True, exist_ok=True)
    with args.to.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["question_id", "correct_option"])
        writer.writerows([e.question_id, e.label] for e in sorted(sections[0].entries.values(), key=lambda e: int(e.question_id)))
    print(f"Wrote {args.to} ({len(sections[0].entries)} questions)")
    return 0


# --- helpers ------------------------------------------------------------------------------------

def _sections(path: Path, subject: str) -> list[keys.KeySection]:
    """A key file often covers every subject; only the wanted one is used when the file names subjects."""
    sections = keys.load_key(path)
    named = [s for s in sections if s.subject]
    return [s for s in named if subject.lower() in s.subject.lower()] if named else sections


def _read_review(path: Path | None) -> dict[str, dict[str, str]]:
    if path is None:
        return {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        return {r["nta_question_id"].strip(): {k: (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)}


def _print_malformed(malformed) -> None:
    for name, m in malformed:
        print(f"  {name} line {m.line}: {m.reason}: {m.text}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    def command(name, run, help_text):
        p = commands.add_parser(name, help=help_text)
        p.set_defaults(run=run)
        p.add_argument("--data", type=Path, default=ROOT / "data", help="the app's data folder")
        p.add_argument("--out", type=Path, default=ROOT / "reports", help="where reports go (default: reports/)")
        p.add_argument("--key-subject", default="YOGA", help="subject to take from a key that covers many (default: YOGA)")
        return p

    p = command("audit", cmd_audit, "check every stored answer against NTA's keys")
    p.add_argument("--key", type=Path, action="append", default=[], help="another key file; can be repeated")
    p.add_argument("--papers", nargs="+", default=[], help="question files the key answers, such as yoga-2023-june-paper2")
    p = command("duplicates", cmd_duplicates, "list near-duplicate questions")
    p.add_argument("--threshold", type=float, default=similarity.NEAR_DUPLICATE)
    command("tags", cmd_tags, "list questions whose unit a person should check")
    p = command("ingest", cmd_ingest, "add a paper")
    p.add_argument("paper", type=Path, help="question paper: PDF, HTML, TXT, CSV, TSV or JSON")
    p.add_argument("--key", type=Path, action="append", default=[], help="NTA's answer key")
    p.add_argument("--year", type=int, required=True)
    p.add_argument("--cycle", choices=CYCLES, required=True)
    p.add_argument("--subject", choices=SUBJECTS, help="for questions whose subject the paper does not state")
    p.add_argument("--suffix", default="", help="tells two shifts of one session apart, such as S1")
    p.add_argument("--note", default="", help="where the paper came from, kept with every question")
    p.add_argument("--review", type=Path, help="a review.csv you have filled in")
    p.add_argument("--dry-run", action="store_true", help="validate everything and change nothing in data/")
    p = command("save-key", cmd_save_key, "store one subject of a key PDF as CSV")
    p.add_argument("file", type=Path)
    p.add_argument("to", type=Path)

    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except (UnreadableFile, FileNotFoundError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
