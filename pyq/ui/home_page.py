"""Home: the dashboard a signed-in student lands on. Carry on where you stopped, pick a paper by
syllabus unit, or pick an exam by year."""

import streamlit as st

from ..filters import ALL
from ..papers import PAPER1, Session, full_test, on_offer, sessions, timed_paper
from ..syllabus import SUBJECTS
from . import mock_page, state

SUBJECT_ORDER = ("paper1", "yoga", "iks")     # Paper 1 first, as in the exam
RECENT = 6                                    # exam cards shown before "Older papers"


def _hero(offered) -> None:
    exams = len({q.session_key for q in offered})
    units = 10 * len({q.subject for q in offered})
    years = [q.exam_year for q in offered]
    with st.container(key="home-hero"):
        st.title("UGC NET previous-year papers", anchor=False)
        st.markdown("Every question explained. Choose a syllabus unit or an exam and start.")
        st.html('<div class="hero-stats">'
                + "".join(f"<div><b>{n}</b><span>{what}</span></div>" for n, what in
                          ((f"{len(offered):,}", "past questions"), (exams, f"exams, {min(years)} to {max(years)}"),
                           (units, "syllabus units"))) + "</div>")


def _continue_card(bank) -> None:
    """Only what is waiting for this student; nothing at all on a first visit."""
    run, test = st.session_state.run, st.session_state.get("mock")
    going = run and run.deck and not run.finished and (run.answers or run.position)
    unfinished = test is not None and not test.submitted
    n_mistakes = len(state.mistakes(bank))
    if not (going or unfinished or n_mistakes):
        return
    with st.container(key="home-card-continue", horizontal=True, vertical_alignment="center"):
        if unfinished:
            st.markdown(f"**Unfinished test**  \n{test.title} · {len(test.answers)} of {len(test.question_ids)} answered")
        elif going:
            st.markdown(f"**Continue where you left off**  \n{run.filters.describe()} · question "
                        f"{run.position + 1} of {len(run.deck)}")
        else:
            st.markdown(f"**Welcome back**  \n{n_mistakes} question{'' if n_mistakes == 1 else 's'} to try again")
        if unfinished:
            st.button("Resume test", key="home-resume", type="primary", on_click=state.go, args=("mock",))
        if going:
            st.button("Continue practising", key="home-continue", type="secondary" if unfinished else "primary",
                      on_click=state.go, args=("practice",))
        if n_mistakes:
            st.button(f"Review mistakes ({n_mistakes})", key="home-review", on_click=state.go, args=("review",))


def _subject_cards(bank, offered) -> None:
    st.subheader("Practise by unit", anchor=False)
    subjects = [s for s in SUBJECT_ORDER if any(q.subject == s for q in offered)]
    for col, sid in zip(st.columns(max(2, len(subjects))), subjects):
        info = SUBJECTS[sid]
        total = sum(q.subject == sid for q in offered)
        mine = sum(q.subject == sid for q in bank.questions)
        full_access = state.has_full_access(sid)
        with col, st.container(key=f"home-card-subject-{sid}"):
            st.markdown(f"#### {'Paper 1: General' if sid == PAPER1 else f'Paper 2: {info.name}'}")
            st.markdown(f"**{total:,}** past questions · **{len(info.units)}** units"
                        + ("" if full_access or not mine else f"  \n:gray[{mine} free to practise]"))
            with st.container(horizontal=True):
                if mine:
                    st.button("Explore all units", key=f"home-go-{sid}", type="primary",
                              on_click=state.open_units, args=(sid,))
                if not full_access:
                    st.button("Unlock all", icon=":material/lock:", key=f"home-unlock-{sid}",
                              type="secondary" if mine else "primary", on_click=state.go, args=("plans",))
    for sid in SUBJECT_ORDER:
        if sid not in subjects and (n := sum(q.subject == sid for q in bank.questions)):
            st.button(f"{SUBJECTS[sid].name}: try {n} sample questions", key=f"home-go-{sid}", type="tertiary",
                      on_click=state.open_units, args=(sid,))


def _exam_card(exam: Session) -> None:
    with st.container(key=f"home-card-exam-{exam.key}"):
        st.markdown(f"#### {exam.label}")
        st.caption(f"{sum(s.total for s in exam.subjects)} questions" + (" · official answer key" if exam.official_key else ""))
        with st.container(horizontal=True, gap="small"):
            second = next((s.subject for s in exam.subjects if s.subject != PAPER1 and not s.locked), None)
            test = full_test(exam, second) if second else None
            if test:
                st.button(f"Full mock · {test.minutes} min", key=f"home-full-{exam.key}", type="primary",
                          on_click=mock_page.begin, args=(mock_page.FULL, test))
            for s in exam.subjects:
                name = SUBJECTS[s.subject].short
                if s.locked:
                    st.button(f"{name} · {s.total}", icon=":material/lock:", key=f"home-lock-{exam.key}-{s.subject}",
                              on_click=state.go, args=("plans",), help=f"Subscribe to {name} to open this paper.")
                else:
                    st.button(f"{name} · {len(s.open)}", key=f"home-exam-{exam.key}-{s.subject}",
                              on_click=state.open_units, args=(s.subject, exam.key))


def _grid(exams: list[Session]) -> None:
    for i in range(0, len(exams), 2):
        for col, exam in zip(st.columns(2), exams[i:i + 2]):
            with col:
                _exam_card(exam)


def _exams(bank) -> None:
    exams = sessions(state.get_full_bank().questions, bank.by_id.keys(), SUBJECT_ORDER)
    # On the free plan, the papers that are open come first instead of being buried among locked ones.
    if not state.is_admin() and not st.session_state.get("unlocked"):
        if free := [x for x in exams if x.open]:
            st.subheader("Free for you", anchor=False)
            _grid(free)
            exams = [x for x in exams if not x.open]
    st.subheader("Past papers by year", anchor=False)
    _grid(exams[:RECENT])
    if older := exams[RECENT:]:
        with st.expander(f"Older papers ({older[-1].label} to {older[0].label})"):
            _grid(older)
    st.button("More timed tests and your past scores", icon=":material/timer:", key="home-mocks", type="tertiary",
              on_click=state.go, args=("mock",))


def render() -> None:
    bank = state.get_bank()
    offered = on_offer(state.get_full_bank().questions)
    if offered:
        _hero(offered)
    _continue_card(bank)
    if offered:
        _subject_cards(bank, offered)
        _exams(bank)
