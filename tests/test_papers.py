"""The year-wise exam list behind the Home page."""

from pyq import config
from pyq.access import is_book_sourced, visible_bank
from pyq.bank import load_bank
from pyq.papers import full_test, sessions

ORDER = ("paper1", "yoga", "iks")
BANK = load_bank(config.QUESTION_DIR, True, config.TOPIC_FILE)


def _sessions(**access):
    bank = visible_bank(BANK, **access)
    return {s.key: s for s in sessions(BANK.questions, bank.by_id.keys(), ORDER)}, bank


def test_newest_first_and_only_dated_papers():
    found, _ = _sessions(admin=True, unlocked=())
    years = [int(k[:4]) for k in found]
    assert years == sorted(years, reverse=True) and "2025-June" in found


def test_students_never_see_a_book_sourced_paper_they_cannot_buy():
    found, bank = _sessions(admin=False, unlocked={"yoga", "paper1"})
    assert "2016-July" not in found                               # only a book-sourced paper
    for s in found.values():
        for subject in s.subjects:
            assert subject.total == len(subject.open)             # nothing counted that stays closed
            assert all(q.id in bank for q in subject.open)
    assert not any(is_book_sourced(q) for q in found["2018-December"].subjects[0].open)


def test_full_test_pairs_papers_from_the_same_sitting():
    found, bank = _sessions(admin=True, unlocked=())
    test = full_test(found["2024-June"], "yoga")                  # two Yoga papers, one Paper 1: the re-exam pair
    papers = {bank[q].paper for q in test.question_ids}
    assert len(test.question_ids) == 150 and test.minutes == 180
    assert papers == {"Paper 1 (re-exam, 4 Sep 2024)", "Paper 2 (re-exam, 4 Sep 2024)"}
    assert [bank[q].subject for q in test.question_ids][:50] == ["paper1"] * 50
    assert full_test(found["2017-January"], "yoga") is None       # the old three-paper pattern
