"""The NTA ingestion and verification pipeline (scripts/ingest_nta_paper.py).

Fixtures copy the layout of real NTA files; the questions and ids in them are made up.
"""

import csv
import json
from pathlib import Path

import pytest

from scripts.ingest_nta_paper import main
from scripts.nta import audit, build, formatting, keys, papers, similarity, tagging

ROOT = Path(__file__).resolve().parent.parent

KEY_TEXT = """
                                   NATIONAL TESTING AGENCY
Exam Date : 08.12.2023                                                             Shift : 2
Subject :   100 - YOGA
Ques. ID  Correct Option Ques. ID  Correct Option Ques. ID  Correct Option
GENERAL PAPER               YOGA                        YOGA
99900000001      2       99900000004    1&2       99900000007    2,3 & 4
99900000002   Dropped    99900000005    3, 4      99900000008      D
99900000003      4       99900000006    4&2
                                                                   Page 41
"""

RESPONSE_SHEET = """
Candidate Name   SOMEBODY PRIVATE
Section : General Paper
 Q.1
   Options 1. 1
           2. 2
                Question Type : MCQ
                  Question ID : 99900000001
                 Option 1 ID : 88800000001
                 Option 2 ID : 88800000002
                 Option 3 ID : 88800000003
                 Option 4 ID : 88800000004
                      Status : Answered
               Chosen Option : 3
Section : Yoga
 Q.51
                  Question ID : 99900000004
                 Option 1 ID : 88800000013
                 Option 2 ID : 88800000014
                 Option 3 ID : 88800000015
                 Option 4 ID : 88800000016
"""

MASTER_PAPER = """
100 Yoga 08th DEC 2023 Shift 2
General Paper
Section Id : 227427195
Question Id : 99900000000 Question Type : COMPREHENSION Sub Question Shuffling Allowed : Yes
Question Numbers : (1 to 1)
Question Label : Comprehension
Read the passage and answer.
Sub questions
Question Number : 1 Question Id : 99900000001 Question Type : MCQ Option Shuffling : No Is
Question Mandatory : No Calculator : None Response Time : N.A Think Time : N.A Minimum
Instruction Time : 0
Correct Marks : 2 Wrong Marks : 0
What does the passage say?
1. One
2. Two
3. Three
4. Four
Options :
88800000001. 1
88800000002. 2
88800000003. 3
88800000004. 4
Yoga
Section Id : 227427196
Question Number : 51 Question Id : 99900000004 Question Type : MCQ Option Shuffling : No
Instruction Time : 0
Correct Marks : 2 Wrong Marks : 0
Given below are two statements:
Assertion (A) : The mind is steady.
Reason (R) : The breath is steady.
In the light of the above statements, choose the correct answer from the options given below:
1. Both (A) and (R) are true and (R) is the correct explanation of (A)
2. Both (A) and (R) are true but (R) is NOT the correct explanation of (A)
3. (A) is true but (R) is false
4. (A) is false but (R) is true
Options :
88800000013. 1
88800000014. 2
88800000015. 3
88800000016. 4
"""


def entry(answer: str) -> keys.KeyEntry:
    return keys.parse_answer("1", answer)


def record(**changes) -> dict:
    base = {
        "id": "YOGA-2023DEC-P2-Q001", "subject": "yoga", "exam_year": 2023, "exam_cycle": "December",
        "paper": "Paper 2", "question_no": 1, "nta_question_id": "99900000001",
        "source": {"type": "official", "note": "test"}, "answer_source": "official_key", "question_type": "mcq",
        "question_text": "Which vow comes first among the yamas?",
        "options": ["Ahimsa", "Satya", "Asteya", "Aparigraha"], "correct_answer": 1,
        "detailed_explanation": "**Answer: (1) Ahimsa.** YS 2.30.",
        "macro_unit": "Yoga Unit 4: Patanjala Yoga Sutra", "micro_topic": "Yama and Niyama"}
    return {**base, **changes}


# --- answer keys -----------------------------------------------------------------------------

def test_key_reads_every_column_of_a_published_key():
    [section] = keys.parse_key_text(KEY_TEXT)
    assert (section.subject, section.exam_date, section.shift) == ("100 - YOGA", "08.12.2023", "2")
    assert len(section.entries) == 8 and not section.malformed
    assert section.entries["99900000003"].options == (4,)


@pytest.mark.parametrize("qid, options", [
    ("99900000004", (1, 2)), ("99900000005", (3, 4)), ("99900000006", (2, 4)), ("99900000007", (2, 3, 4))])
def test_key_reads_every_way_nta_writes_several_correct_options(qid, options):
    [section] = keys.parse_key_text(KEY_TEXT)
    assert section.entries[qid].options == options and not section.entries[qid].dropped


@pytest.mark.parametrize("qid", ["99900000002", "99900000008"])
def test_dropped_questions_have_no_answer(qid):
    [section] = keys.parse_key_text(KEY_TEXT)
    assert section.entries[qid].dropped and section.entries[qid].options == ()


def test_malformed_key_rows_are_reported_and_do_not_shift_their_neighbours():
    text = "Subject : 100 - YOGA\n99900000001   7     99900000002   3\n99900000003         99900000004   1\n"
    [section] = keys.parse_key_text(text)
    assert {q: e.options for q, e in section.entries.items()} == {"99900000002": (3,), "99900000004": (1,)}
    assert [m.line for m in section.malformed] == [2, 3]


def test_a_question_listed_twice_with_different_answers_is_not_trusted():
    [section] = keys.parse_key_text("99900000001   2\n99900000001   3\n")
    assert "99900000001" not in section.entries
    assert "twice" in section.malformed[0].reason


def test_two_shifts_in_one_file_stay_apart():
    sections = keys.parse_key_text(KEY_TEXT + KEY_TEXT.replace("Shift : 2", "Shift : 1").replace("999", "777"))
    assert [(s.shift, len(s.entries)) for s in sections] == [("2", 8), ("1", 8)]


def test_option_id_keys_become_option_numbers(tmp_path):
    path = tmp_path / "key.csv"
    path.write_text("Question ID,Option 1 ID,Option 2 ID,Option 3 ID,Option 4 ID,Correct Option ID(s)\n"
                    "99900000001,11,12,13,14,13\n"
                    "99900000002,21,22,23,24,\"21, 24\"\n"
                    "99900000003,31,32,33,34,Dropped\n"
                    "99900000004,41,42,43,44,99\n"
                    ",51,52,53,54,51\n"
                    "99900000006,61,62\n", encoding="utf-8")
    [section] = keys.load_key(path)
    assert section.entries["99900000001"].options == (3,)
    assert section.entries["99900000002"].options == (1, 4)
    assert section.entries["99900000003"].dropped
    assert [m.line for m in section.malformed] == [5, 6, 7]


def test_option_ids_in_a_text_key_resolve_through_the_question_paper():
    [section] = keys.parse_key_text("Question ID   Correct Option ID\n99900000001   88800000003\n")
    found = section.entries["99900000001"]
    assert found.options == () and found.option_ids == ("88800000003",)
    ids = ("88800000001", "88800000002", "88800000003", "88800000004")
    assert keys.resolve(found, ids).options == (3,)
    with pytest.raises(keys.KeyProblem):
        keys.resolve(found, ("1", "2", "3", "4"))


# --- question papers ---------------------------------------------------------------------------

def test_response_sheet_gives_ids_but_no_personal_details():
    first, second = papers.parse_paper_text(RESPONSE_SHEET)
    assert (first.question_no, first.nta_id, first.subject) == (1, "99900000001", "paper1")
    assert first.option_ids == ("88800000001", "88800000002", "88800000003", "88800000004")
    assert (second.question_no, second.subject) == (51, "yoga")
    assert first.text == ""    # NTA prints the question as a picture on these sheets
    assert "SOMEBODY" not in repr([first, second])


def test_master_paper_gives_text_options_and_passage():
    first, second = papers.parse_paper_text(MASTER_PAPER)
    assert first.text == "What does the passage say?" and first.options == ("One", "Two", "Three", "Four")
    assert first.passage == "Read the passage and answer."
    assert second.passage == "" and second.subject == "yoga"
    assert second.options[2] == "(A) is true but (R) is false"


def test_csv_export_rows_with_missing_cells_are_reported(tmp_path):
    path = tmp_path / "paper.csv"
    path.write_text("Question No,Question ID,Question,Option 1,Option 2,Option 3,Option 4,Subject\n"
                    "51,99900000001,Which limb is first?,Yama,Niyama,Asana,Dhyana,yoga\n"
                    "52,99900000002,Which limb is last?,Yama,Niyama,,Dhyana,yoga\n", encoding="utf-8")
    good, bad = papers.load_paper(path)
    assert not good.problems
    assert any("option 3" in p for p in bad.problems)


# --- building records --------------------------------------------------------------------------

SESSION = build.Session(2023, "December", note="UGC NET December 2023, test paper")
NOTES = {"micro_topic": "Yama and Niyama", "macro_unit": "Yoga Unit 4: Patanjala Yoga Sutra",
         "detailed_explanation": "**Answer: (1) text.** Because."}


def paper_question(**changes) -> papers.PaperQuestion:
    base = dict(nta_id="99900000001", question_no=51, subject="yoga", text="Which limb is first?",
                options=("Yama", "Niyama", "Asana", "Dhyana"))
    return papers.PaperQuestion(**{**base, **changes})


def test_single_answer_record_matches_the_app_schema():
    made = build.build_record(paper_question(), entry("1"), SESSION, NOTES)
    assert made["id"] == "YOGA-2023DEC-P2-Q051" and made["correct_answer"] == 1
    assert "accepted_answers" not in made and made["answer_source"] == "official_key"
    assert build.validate([made], existing=[], topics={"yoga": {"Yama and Niyama": "note"}}) == {}


def test_every_option_nta_accepts_scores():
    from pyq.model import parse_question
    notes = {**NOTES, "detailed_explanation": "**Answer: (2) text.** Because."}
    q = parse_question(build.build_record(paper_question(), entry("4&2"), SESSION, notes))
    assert [n for n in (1, 2, 3, 4) if q.is_correct(n)] == [2, 4] and not q.dropped


def test_dropped_question_scores_every_option_once_a_person_picks_the_answer_to_show():
    from pyq.model import parse_question
    made = build.build_record(paper_question(), entry("Dropped"), SESSION, {**NOTES, "correct_answer": "1"})
    q = parse_question(made)
    assert q.dropped and all(q.is_correct(n) for n in (1, 2, 3, 4))


def test_dropped_question_without_a_chosen_answer_is_held_back():
    made = build.build_record(paper_question(), entry("D"), SESSION, NOTES)
    errors = build.validate([made], existing=[], topics={"yoga": {"Yama and Niyama": "note"}})
    assert any("dropped" in e for e in errors[made["id"]])


def test_missing_explanation_is_an_error_not_an_invention():
    made = build.build_record(paper_question(), entry("1"), SESSION, {**NOTES, "detailed_explanation": ""})
    errors = build.validate([made], existing=[], topics={"yoga": {"Yama and Niyama": "note"}})
    assert any("detailed_explanation" in e for e in errors[made["id"]])


def test_structure_of_assertion_reason_statements_and_match():
    ar = build.structure("Given below are two statements:\nAssertion (A) : Mind is steady.\nReason (R) : Breath is "
                         "steady.\nIn the light of the above statements, choose the correct answer:", ())
    assert ar["question_type"] == "assertion_reason" and ar["assertion"] == "Mind is steady."
    assert ar["reason"] == "Breath is steady." and ar["prompt"].startswith("In the light")
    st = build.structure("Which are yamas?\nA. Ahimsa\nB. Satya\nC. Tapas\nChoose the correct answer from the options "
                         "given below:", ("A, B only", "B, C only", "A, C only", "A, B, C"))
    assert st["question_type"] == "statements" and st["items"] == ["Ahimsa", "Satya", "Tapas"]
    ma = build.structure("Match List I with List II\nA. Yama   I. Restraint\nB. Asana   II. Posture\nChoose the correct "
                         "answer from the options given below:", ("A-I, B-II", "A-II, B-I"))
    assert ma["question_type"] == "match" and ma["lists"]["list_ii"]["items"] == ["Restraint", "Posture"]
    sq = build.structure("Arrange in order:\nA. Yama\nB. Niyama\nC. Asana", ("A, B, C", "B, A, C", "C, A, B", "C, B, A"))
    assert sq["question_type"] == "sequence"


# --- formatting --------------------------------------------------------------------------------

def codes(raw) -> set[str]:
    return {i.code for i in formatting.check(raw)}


def test_clean_question_has_no_issues():
    assert codes(record()) == set()


def test_broken_table_and_ocr_debris():
    assert "broken-table" in codes(record(table={"columns": ["a", "b"], "rows": [["1"]]}))
    assert "table-debris" in codes(record(question_text="Match List I [A |Yama | [Hatha | B. |Dhyana"))
    assert "table-debris" not in codes(record(question_text="If |x| = 2, what is x?"))


def test_list_text_left_in_the_question():
    lists = {"list_i": {"items": ["Surya Bhedana", "Ujjayi"]}, "list_ii": {"items": ["Pitta hara", "Vata hara"]}}
    options = ["A-I, B-II", "A-II, B-I", "A-I, B-I", "A-II, B-II"]
    assert "table-debris" in codes(record(question_type="match", lists=lists, options=options,
                                          question_text="Match List I with List II LISTI A. [Surya Bhedana [1 Pitta hara"))
    assert "table-debris" not in codes(record(question_type="match", lists=lists, options=options,
                                              question_text="Match List I with List II on Ujjayi"))


def test_half_open_intervals_are_not_debris():
    assert codes(record(question_text="How many are in the age groups [40-50) and [30-40) years?")) == set()


def test_option_codes_that_name_no_list_label():
    lists = {"list_i": {"items": ["a", "b", "c", "d"]}, "list_ii": {"items": ["p", "q", "r", "s"]}}
    good = ["A-I, B-II, C-III, D-IV"]
    assert "bad-option-code" in codes(record(question_type="match", lists=lists,
                                             options=good + ["A-IIl, B-IV, C-I, D-II"] + ["A-IV, B-I, C-II, D-III"]))
    assert "bad-option-code" not in codes(record(question_type="match", lists=lists,
                                                 options=good + ["A-II, B-IV, C-I, D-III"]))
    assert "bad-option-code" in codes(record(question_type="statements", items=["x", "y"],
                                             options=["A, B", "A, E only"]))


def test_mangled_assertion_reason():
    ok = dict(question_type="assertion_reason", assertion="Mind is steady.", reason="Breath is steady.")
    assert "assertion-reason" not in codes(record(**ok))
    assert "assertion-reason" in codes(record(**{**ok, "assertion": "Mind is steady. Reason (R): Breath is steady."}))
    assert "assertion-reason" in codes(record(question_text="Assertion (A): Mind. Reason (R): Breath."))


def test_explanation_naming_another_option_is_reported():
    assert "explanation-mismatch" in codes(record(correct_answer=2))


def test_broken_characters_and_duplicate_options():
    assert "broken-characters" in codes(record(question_text="Ha\ufffdha yoga"))
    assert "broken-characters" in codes(record(question_text="\u093fयोग"))
    assert "broken-characters" not in codes(record(question_text="सत्कारा ऽऽ सेवितो"))      # avagraha is a letter
    assert "duplicate-options" in codes(record(options=["Ahimsa", "Satya", "Satya", "Tapas"]))


def test_missing_diacritics_name_the_word_and_its_spelling():
    lexicon = formatting.diacritic_lexicon(["The haṭha texts teach prāṇāyāma."], plain=[])
    found = formatting.missing_diacritics(record(question_text="What does Hatha yoga say of pranayama?"), lexicon)
    assert found == {"Hatha": "haṭha", "pranayama": "prāṇāyāma"}
    assert formatting.missing_diacritics(record(question_text="What does haṭha yoga say?"), lexicon) == {}


def test_words_our_own_texts_write_plainly_are_not_called_wrong():
    ours = ["The first limb is yama; the haṭha texts list ten yama.", "A yāma is a watch of the night.", "The Vāshishtha text"]
    lexicon = formatting.diacritic_lexicon(ours)
    assert "yama" not in lexicon and "vashishtha" not in lexicon and lexicon["hatha"] == "haṭha"


# --- audit -------------------------------------------------------------------------------------

@pytest.mark.parametrize("stored, answer, status", [
    ({"correct_answer": 1}, "1", "match"),
    ({"correct_answer": 1}, "2", "mismatch"),
    ({"correct_answer": 1}, "1,3", "mismatch"),                                  # option 3 should score too
    ({"correct_answer": 1, "accepted_answers": [1, 3]}, "3&1", "match"),
    ({"correct_answer": 1}, "D", "dropped"),
    ({"correct_answer": 1, "accepted_answers": [1, 2, 3, 4]}, "D", "dropped"),
])
def test_audit_status(stored, answer, status):
    assert audit.compare(record(**stored), entry(answer)).status == status


def test_audit_says_when_a_dropped_question_is_still_scored():
    assert "every option" in audit.compare(record(), entry("D")).action
    assert audit.compare(record(accepted_answers=[1, 2, 3, 4]), entry("D")).action == ""


def test_audit_reports_questions_without_a_key_as_missing():
    got = audit.compare(record(), None)
    assert got.status == "missing" and got.nta == ""


# --- duplicates --------------------------------------------------------------------------------

def test_near_duplicates_across_years_keep_both_year_tags():
    filler = [record(id=f"F{i}", question_text=f"Unrelated subject number {w} about {w}ology", options=[w, w + "a", w + "b", w + "c"])
              for i, w in enumerate("zebra lion tiger camel horse goose snake eagle".split())]
    a = record(id="A", exam_year=2019)
    b = record(id="B", exam_year=2023, question_text="Which vow comes first among yamas?")
    bank = [a, b, *filler]
    [pair] = similarity.near_duplicates(bank, similarity.TextIndex(bank))
    assert {pair.first["id"], pair.second["id"]} == {"A", "B"}
    assert {pair.first["exam_year"], pair.second["exam_year"]} == {2019, 2023}
    assert pair.same_answer


def test_near_duplicates_with_different_answers_are_marked():
    a, b = record(id="A"), record(id="B", correct_answer=2, exam_year=2019)
    filler = [record(id=f"F{w}", question_text=f"{w} question", options=[w]*4) for w in "zebra lion tiger camel horse".split()]
    [pair] = similarity.near_duplicates([a, b, *filler], similarity.TextIndex([a, b, *filler]))
    assert not pair.same_answer


# --- tagging -----------------------------------------------------------------------------------

def tagged_bank():
    unit4, unit5 = "Yoga Unit 4: Patanjala Yoga Sutra", "Yoga Unit 5: Hatha Yoga Texts"
    out = []
    for i in range(8):
        out.append(record(id=f"S{i}", question_text=f"Patanjali sutra yama vow klesha samadhi {i}", macro_unit=unit4))
        out.append(record(id=f"H{i}", question_text=f"Svatmarama kumbhaka mudra bandha nauli {i}",
                          options=["nauli", "basti", "neti", "dhauti"], macro_unit=unit5, micro_topic="Shatkarma"))
    for q in out:
        del q["nta_question_id"]
    return out


def test_clear_question_is_tagged_and_vague_one_is_left_for_review():
    tagger = tagging.Tagger(tagged_bank())
    clear = tagger.suggest(record(id="N", question_text="Svatmarama on mudra and bandha", options=["nauli", "neti", "basti", "x"]))
    assert clear.unit == "Yoga Unit 5: Hatha Yoga Texts" and not clear.needs_review
    vague = tagger.suggest(record(id="V", question_text="Xylophone quantum?", options=["p", "q", "r", "s"]))
    assert vague.needs_review


def test_low_confidence_tags_block_ingestion_until_reviewed():
    made = build.build_record(paper_question(), entry("1"), SESSION, {**NOTES, "macro_unit": "", "micro_topic": ""})
    errors = build.validate([made], existing=[], topics={})
    assert any("macro_unit" in e for e in errors[made["id"]])


# --- the command line --------------------------------------------------------------------------

@pytest.fixture
def bank_dir(tmp_path):
    folder = tmp_path / "data"
    (folder / "questions").mkdir(parents=True)
    (folder / "questions" / "old.json").write_text(json.dumps(tagged_bank()), encoding="utf-8")
    (folder / "topics.json").write_text(json.dumps({"yoga": {"Yama and Niyama": "note", "Shatkarma": "note"}}), encoding="utf-8")
    return folder


def write_paper(tmp_path):
    paper, key = tmp_path / "paper.csv", tmp_path / "key.csv"
    paper.write_text("Question No,Question ID,Question,Option 1,Option 2,Option 3,Option 4,Subject\n"
                     "51,99900000001,Which limb is first?,Yama,Niyama,Asana,Dhyana,yoga\n", encoding="utf-8")
    key.write_text("Question ID,Correct Option\n99900000001,1\n", encoding="utf-8")
    return paper, key


def ingest(tmp_path, bank_dir, *extra):
    paper, key = write_paper(tmp_path)
    return main(["ingest", str(paper), "--key", str(key), "--year", "2023", "--cycle", "December",
                 "--data", str(bank_dir), "--out", str(tmp_path / "reports"), *extra])


def review_file(tmp_path):
    path = tmp_path / "review.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["nta_question_id", "macro_unit", "micro_topic", "detailed_explanation"])
        w.writeheader()
        w.writerow({"nta_question_id": "99900000001", **NOTES})
    return path


def snapshot(folder):
    return {p: p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_dry_run_changes_no_data_even_when_everything_is_valid(tmp_path, bank_dir):
    before = snapshot(bank_dir)
    assert ingest(tmp_path, bank_dir, "--review", str(review_file(tmp_path)), "--dry-run") == 0
    assert snapshot(bank_dir) == before


def test_invalid_questions_stop_the_whole_write(tmp_path, bank_dir):
    before = snapshot(bank_dir)
    assert ingest(tmp_path, bank_dir) == 1
    assert snapshot(bank_dir) == before
    rows = list(csv.DictReader((tmp_path / "reports" / "review.csv").open(encoding="utf-8-sig")))
    assert rows[0]["nta_question_id"] == "99900000001" and "detailed_explanation" in rows[0]["problems"]


def test_picture_questions_ask_for_their_text_once(tmp_path, bank_dir):
    sheet = tmp_path / "sheet.txt"
    sheet.write_text(RESPONSE_SHEET, encoding="utf-8")
    assert main(["ingest", str(sheet), "--year", "2023", "--cycle", "December", "--dry-run", "--data", str(bank_dir),
                 "--out", str(tmp_path / "reports")]) == 1
    text = (tmp_path / "reports" / "review.csv").read_text(encoding="utf-8-sig")
    assert text.count("is a picture on this paper") == 2 and "is empty" not in text
    assert "SOMEBODY" not in text


def test_reviewed_paper_is_written_and_loads_in_the_app(tmp_path, bank_dir):
    from pyq.bank import load_bank
    assert ingest(tmp_path, bank_dir, "--review", str(review_file(tmp_path))) == 0
    bank = load_bank(bank_dir / "questions", include_samples=False, topic_file=bank_dir / "topics.json")
    assert not bank.problems and bank["YOGA-2023DEC-P2-Q051"].correct_answer == 1


def test_a_reviewer_cannot_override_the_official_key(tmp_path, bank_dir):
    review = tmp_path / "review.csv"
    rows = {"nta_question_id": "99900000001", **NOTES, "correct_answer": "2",
            "detailed_explanation": "**Answer: (2) Niyama.** Because."}
    with review.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows))
        w.writeheader()
        w.writerow(rows)
    assert ingest(tmp_path, bank_dir, "--review", str(review)) == 1
    assert "NTA's key gives 1" in (tmp_path / "reports" / "review.csv").read_text(encoding="utf-8-sig")


def test_a_paper_already_in_the_bank_is_never_overwritten(tmp_path, bank_dir):
    review = str(review_file(tmp_path))
    assert ingest(tmp_path, bank_dir, "--review", review) == 0
    before = snapshot(bank_dir)
    assert ingest(tmp_path, bank_dir, "--review", review) == 1
    assert snapshot(bank_dir) == before


def test_audit_command_covers_every_question_in_the_real_bank(tmp_path):
    assert main(["audit", "--out", str(tmp_path)]) == 0
    rows = list(csv.DictReader((tmp_path / "mismatch_report.csv").open(encoding="utf-8-sig")))
    stored = [q for p in (ROOT / "data" / "questions").glob("*.json") for q in json.loads(p.read_text(encoding="utf-8"))
              if q["subject"] in ("yoga", "paper1")]
    ids = [r["question_id"] for r in rows if r["question_id"]]
    assert sorted(ids) == sorted(q["id"] for q in stored)
    assert {r["status"] for r in rows} <= {"match", "mismatch", "dropped", "missing"}
    by_id = {r["question_id"]: r for r in rows}
    assert by_id["YOGA-2025JUN-P2-Q095"]["status"] == "match" and by_id["YOGA-2025JUN-P2-Q095"]["nta_key"] == "3,4"
    assert by_id["YOGA-2023DEC-P2-Q076"]["status"] == "dropped"
