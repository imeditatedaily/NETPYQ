# NTA paper pipeline

`scripts/ingest_nta_paper.py` adds NTA papers to the question bank and checks the bank against NTA's answer keys.
Reports go to `reports/` (not committed). Only `ingest` without `--dry-run` changes `data/`, and only when every question
in the paper is valid. Nothing here touches the live site until the change is merged to `main`.

```
pip install -r requirements-dev.txt
python scripts/ingest_nta_paper.py audit
python scripts/ingest_nta_paper.py duplicates
python scripts/ingest_nta_paper.py tags
python scripts/ingest_nta_paper.py ingest paper.pdf --key key.pdf --year 2026 --cycle December --dry-run
```

## audit: `mismatch_report.csv`

One row per Paper 1 and Yoga question, plus one for each question in NTA's keys that the bank doesn't have (blank
`question_id`).

| Status | Meaning |
|---|---|
| `match` | We accept exactly the options NTA accepts |
| `mismatch` | We accept a different option, or only some of NTA's |
| `dropped` | NTA dropped the question. `action_needed` is filled in if the app still marks some options wrong |
| `missing` | No NTA key covers it (`key_used` says why), or the question is not in the bank |

`formatting_issues` lists damaged text: unreadable characters, broken tables, table lines read as text, option codes that
name no list label, mangled Assertion–Reason, repeated options, and an explanation that opens with another option.
`missing_diacritics` shows Sanskrit words typed plainly, with the spelling our own texts use. NTA's English papers mostly
print them that way, so this is a list to choose from, not a list of errors.

The keys it uses are in `data/nta_keys/`: one CSV per key, `index.json` (which question files each key answers, and where
NTA published it) and `crosswalk.csv` (NTA question IDs for papers stored without them).

To check one more key without storing it, add `--key key.pdf`. IDs under 8 digits repeat between exams, so name the papers
too: `--papers paper1-2023-june yoga-2023-june-paper2`. To store a key for good:

```
python scripts/ingest_nta_paper.py save-key key.pdf data/nta_keys/2026-december-yoga.csv
```

then add it to `index.json`.

## ingest

1. Run it with `--dry-run`. The paper can be a master paper, a response sheet, or a CSV/JSON export with the columns
   `Question No`, `Question ID`, `Question`, `Option 1`–`Option 4` and `Subject`. The key can give option numbers or option
   IDs (`Option 1 ID`–`Option 4 ID` and `Correct Option ID`).
2. Open `reports/review.csv`. Every question that isn't ready is there with its `problems`. Fill in what is missing.
   NTA gives no explanations, so `detailed_explanation` is always yours to write. NTA prints most questions as pictures, so
   their text and options have to be typed in too; the script has no OCR.
3. Run it again with `--review` and the filled-in file, until the dry run says every question is valid. Then drop `--dry-run`.

Candidate names, roll numbers and chosen options on a response sheet are never read into the output. An existing paper or
question is never overwritten.

**Scoring** follows NTA's bulletin. Several correct options: each one scores. Dropped: every option scores, so you choose
which answer to show in `correct_answer`. An unattempted question scores nothing, dropped or not.

## Duplicates and tags

`duplicates.csv` lists pairs that share most of their wording. Nothing is merged and every question keeps its own year.
It compares words, so it can't match a Hindi question with its English version.

`tags` suggests a unit from the wording of the questions already tagged. Each question is tested without using its own paper.
A tag counts as confident only when two methods agree; the command prints how often those agree with the stored unit.
Everything else goes to `tag_review.csv`, or to `review.csv` when adding a paper. Stored tags are never changed.
