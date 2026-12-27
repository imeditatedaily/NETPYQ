"""End-to-end tests: drive the real app with Streamlit's AppTest (no browser needed)."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "streamlit_app.py")


def click(at: AppTest, label: str, page: str | None = None) -> AppTest:
    """Clicks a button. AppTest forgets in-app page switches between runs for
    function-based pages, so pass `page` to stay on the page being tested."""
    for button in at.button:
        if button.label.startswith(label):
            if page:
                at.session_state["goto"] = page
            return button.click().run()
    raise AssertionError(f"no button starting {label!r}; have {[b.label for b in at.button]}")


def answer(at: AppTest, option: int, page: str | None = None) -> AppTest:
    at.radio[0].set_value(option)
    return click(at, "Submit answer", page)


def texts(at: AppTest) -> str:
    return "\n".join(m.value for m in at.markdown)


def captions(at: AppTest) -> str:
    return "\n".join(c.value for c in at.caption)


@pytest.fixture
def app() -> AppTest:
    """The app as it opens: every loaded question, real papers first."""
    app = AppTest.from_file(APP, default_timeout=60).run()
    assert not app.exception, [e.message for e in app.exception]
    return app


@pytest.fixture
def at(app) -> AppTest:
    """Scoped to the four built-in samples, so these flows do not depend on which papers are loaded."""
    app.selectbox(key="f_session").set_value("undated").run()
    assert not app.exception, [e.message for e in app.exception]
    return app


def test_real_paper_question_shows_its_source_answer_check_and_topic_note(app):
    app.selectbox(key="f_session").set_value("2017-January").run()
    md = texts(app)
    assert "Yoga Unit 1: Fundamentals of Yoga" in md and "Etymology and definitions of Yoga" in md
    assert "January 2017 · Paper II · Q1 · Official paper" in captions(app)
    app = answer(app, 3)
    assert app.success[0].value.startswith("**Correct.**")
    assert "published solved-papers key" in captions(app)
    md = texts(app)
    assert "dated question(s)" in md and "Pattern." in md   # counted frequency, then the note from topics.json


def test_passage_and_roman_labels_render_as_in_the_booklet(app):
    app.selectbox(key="f_session").set_value("2017-January").run()
    app.selectbox(key="f_topic").set_value("Shatkarma: practice and benefits").run()
    md = texts(app)
    passage, stem = md.find('"Shatkarmas" include six groups'), md.find("Shatkarma procedure for cleansing")
    assert 0 <= passage < stem   # the shared passage is shown above the question
    app.selectbox(key="f_topic").set_value("Siddha Siddhanta Paddhati").run()
    app.selectbox(key="f_qtype").set_value("statements").run()      # Q10, whose statements are numbered I–IV
    assert "**I.** Surya Chakra" in texts(app) and "**II.** Tālu Chakra" in texts(app)


def test_paper_1_data_table_renders_above_its_question(app):
    app.segmented_control(key="f_subject").set_value("paper1").run()
    app.selectbox(key="f_session").set_value("2016-July").run()
    app.selectbox(key="f_topic").set_value("Data interpretation: tables").run()
    assert not app.exception, [e.message for e in app.exception]
    md = texts(app)
    table, stem = md.find("| **Year** | **Percentage profit (%): A**"), md.find("In which year, the percentage profit")
    assert 0 <= table < stem
    assert "July 2016 · Paper I · Q1 · Official paper" in captions(app)


def test_first_question_shows_syllabus_tags(at):
    assert at.title[0].value == "Practice"
    md = texts(at)
    assert "Yoga Unit 4: Patanjala Yoga Sutra" in md
    assert "Kleshas and their removal" in md
    assert at.radio[0].options[2].startswith("(3)")


def test_submit_reveals_answer_explanation_and_trend_insight(at):
    at = answer(at, 1)  # wrong
    assert "Incorrect" in at.error[0].value and "(3)" in at.error[0].value
    md = texts(at)
    assert "Detailed explanation" in md and "Trend Insight" in md and "Frequency in loaded papers" in md
    assert at.metric[1].value == "0 / 1"  # score for this attempt


def test_full_loop_practice_review_to_100_percent_and_revision_plan(at):
    at = answer(at, 1)                      # Q1 wrong (kleśa)
    at = click(at, "Next question")
    at = answer(at, 2)                      # Q2 right (ṣaṭkarma)
    assert at.success[0].value.startswith("**Correct.**")

    at = click(at, "Review mistakes (1)")
    assert at.title[0].value == "Review Mistakes"
    at = click(at, "Start the review loop (1)", "review")
    at = answer(at, 1, "review")            # still wrong
    at = click(at, "Finish round 1", "review")
    assert at.metric[0].value == "2"        # round 2 holds the missed question
    at = answer(at, 3, "review")            # right this time
    at = click(at, "Finish round 2", "review")
    assert "100%" in at.success[0].value

    at = click(at, "My progress")
    assert at.title[0].value == "My Progress"
    assert any(h.value == "Topics to Revise" for h in at.header)
    md = texts(at)
    assert "Kleshas and their removal" in md          # 1 of 3 correct = 33%, flagged
    assert "1 of 3 correct" in "\n".join(str(p.proto.text) for p in at.get("progress"))


def test_same_quiz_can_be_retaken(at):
    first = int(at.metric[0].value.lstrip("#"))
    at = answer(at, 3)
    at = click(at, "Restart this quiz")
    assert at.metric[0].value == f"#{first + 1}"
    assert at.metric[1].value == "0 / 0"
    assert at.radio[0].value is None


def test_filters_scope_practice(at):
    at.segmented_control(key="f_subject").set_value("iks").run()
    assert "IKS Unit" in texts(at)
    at.selectbox(key="f_unit").set_value("IKS Unit 3: Astronomy").run()
    assert "Aryabhata and the Earth's rotation" in texts(at)
    assert at.metric[3].value == "1 of 1"


@pytest.mark.parametrize("page", ["home", "units", "study", "analytics", "bank", "knowledge", "texts", "notes", "library", "review", "mock", "trends", "daily",
                                  "plans", "admin"])
def test_every_page_renders_without_errors(at, page):
    at.session_state["goto"] = page
    at = at.run()
    assert not at.exception, [e.message for e in at.exception]
    assert at.title


def test_every_answer_is_followed_by_the_knowledge_base_box(app):
    app = answer(app, 1)
    md = texts(app)
    assert "Knowledge Base:" in md and "How this topic is asked" in md
    assert "Key facts for this topic are being written" not in md


def test_a_mock_test_runs_from_start_to_score(app):
    app.session_state["goto"] = "mock"
    app = click(app.run(), "Start the test", "mock")
    assert not app.exception, [e.message for e in app.exception]
    test = app.session_state["mock"]
    q = test.question_ids[0]
    app.radio(key=f"mock-{test.number}-{q}").set_value(1)
    app = click(app, "Save & Next", "mock")
    assert app.session_state["mock"].answers == {q: 1} and app.session_state["mock"].position == 1
    app = click(app, "Yes, submit", "mock")
    assert not app.exception, [e.message for e in app.exception]
    assert app.title[0].value == "Mock test result"
    assert any(a.mode == "mock" for a in app.session_state["log"])


def test_home_dashboard_opens_first_and_leads_to_practice(monkeypatch):
    import pyq.config as config
    monkeypatch.setattr(config, "START_PAGE", "home")
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception, [e.message for e in at.exception]
    assert at.title[0].value == "UGC NET previous-year papers"
    md = texts(at)
    assert "Paper 1: General" in md and "Paper 2: Yoga" in md and "June 2025" in md
    assert "Continue where you left off" not in md            # nothing unfinished on a first visit
    at = at.button(key="home-exam-2025-June-yoga").click().run()
    assert at.title[0].value == "Yoga: unit-wise practice"
    assert at.selectbox(key="un_session").value == "2025-June"
    assert any(b.label == "Practise all 100" for b in at.button)
    at.session_state["un_open"] = {"subject": "yoga", "session": "2025-June"}
    at = at.button(key="un-4").click().run()
    assert not at.exception, [e.message for e in at.exception]
    assert at.title[0].value == "Practice"
    assert "Yoga · 2025 June · Yoga Unit 4: Patanjala Yoga Sutra" in captions(at)


def test_the_top_bar_has_four_tabs_and_filters_survive_a_page_without_them(at):
    from pyq.ui import topbar
    assert list(topbar.TABS.values()) == ["Home", "Study", "My Progress", "Plans"]
    assert len(at.sidebar.selectbox) == 4
    at.session_state["goto"] = "study"
    at = at.run()
    assert at.title[0].value == "Study" and not at.sidebar.selectbox
    at.session_state["goto"] = "practice"
    at = at.run()
    assert at.selectbox(key="f_session").value == "undated"


def test_full_mock_runs_paper_1_and_paper_2_together(monkeypatch):
    import pyq.config as config
    monkeypatch.setattr(config, "START_PAGE", "home")
    at = AppTest.from_file(APP, default_timeout=60).run()
    at = at.button(key="home-full-2025-June").click().run()
    assert not at.exception, [e.message for e in at.exception]
    test = at.session_state["mock"]
    assert len(test.question_ids) == 150 and test.duration_s == 180 * 60
    # Starting another test keeps an unfinished one that has answers.
    test.answers[test.question_ids[0]] = 1
    at.session_state["goto"] = "home"
    at = at.run().button(key="home-full-2024-December").click().run()
    assert at.session_state["mock"].title == test.title
    at = click(at, "Yes, submit", "mock")
    assert not at.exception, [e.message for e in at.exception]
    assert at.title[0].value == "Mock test result"


def test_focus_mode_and_option_cards(at):
    at.toggle(key="focus").set_value(True).run()
    assert not at.exception
    at = answer(at, 1)
    md = texts(at)
    assert "correct answer" in md and "Knowledge Base" in md and "Detailed explanation" in md


def test_sanskrit_texts_page_finds_a_quoted_line_and_opens_on_a_chosen_text(at):
    at.session_state["goto"] = "texts"
    at = at.run()
    assert not at.exception, [e.message for e in at.exception]
    assert "Nārada Bhakti Sūtra" in str(at.selectbox(key="tx_text_yoga_1").options)
    # AppTest forgets the page between runs, so ask for it the way the Knowledge Base buttons do (state.open_text)
    at.session_state["goto"], at.session_state["tx_open"] = "texts", {"subject": "yoga", "query": "yogash chitta vritti"}
    at = at.run()
    assert "योगश्चित्तवृत्तिनिरोधः" in texts(at) and "Pātañjala Yoga Sūtra" in texts(at)
    at.session_state["goto"], at.session_state["tx_open"] = "texts", {"subject": "yoga", "text": "yoga-sutra"}
    at = at.run()
    assert "अथ योगानुशासनम्" in texts(at) and not at.exception
    assert "Quoted in Jul 2018 Q78" in texts(at)          # YS 1.2 is quoted in a previous paper: highlighted
    at.session_state["goto"], at.session_state["tx_open"] = "texts", {"subject": "yoga", "text": "yoga-sutra", "asked": True}
    at = at.run()
    assert not at.exception, [e.message for e in at.exception]
    md = texts(at)
    assert "समाधिभावनार्थः" in md and "अथ योगानुशासनम्" not in md    # only the asked lines (2.2 yes, 1.1 no)


def test_a_wrong_answer_shows_the_verse_the_question_comes_from(app):
    """Jan 2017 Q22 quotes Yoga Sūtra 2.2; after a wrong answer the verse is shown with a link to the Texts page."""
    app.selectbox(key="f_session").set_value("2017-January").run()
    app.selectbox(key="f_topic").set_value("Kriya Yoga").run()
    app = answer(app, 1)
    assert not app.exception, [e.message for e in app.exception]
    md = texts(app)
    assert "Where this question comes from" in md
    assert "Yoga Sūtra 2.2" in md and "समाधिभावनार्थः" in md
    assert any("in Sanskrit Texts" in b.label for b in app.button)


def test_a_wrong_unit6_answer_points_to_the_notes_section_that_marks_it(app):
    """Jan 2017 Q14 (Kretschmer's types) is marked in the Personality chapter; a wrong answer links there,
    and the notes page opens on that section with the question's PYQ badge."""
    app.selectbox(key="f_session").set_value("2017-January").run()
    app.selectbox(key="f_topic").set_value("Psychology: personality theories").run()
    assert "Kretschmer" in texts(app), texts(app)[:300]
    app = answer(app, 1)
    assert not app.exception, [e.message for e in app.exception]
    assert "Type theories" in texts(app)
    app = click(app, "Read this in Study Notes: Personality", page="notes")
    assert not app.exception, [e.message for e in app.exception]
    md = texts(app)
    assert "The part your question came from: 2. Type theories" in md
    assert "PYQ Jan 2017 Q14" in md
