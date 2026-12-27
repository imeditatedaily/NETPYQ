"""Unit-wise practice: one subject's ten units, for every year or one exam."""

import streamlit as st

from ..filters import ALL, session_choices
from ..papers import sessions, timed_paper
from ..syllabus import SUBJECTS
from . import home_page, mock_page, state


def _apply_request(subjects: list[str]) -> None:
    """Opens on the subject and exam a button asked for (state.open_units)."""
    ss = st.session_state
    if wanted := ss.pop("un_open", None):
        ss.un_subject, ss.un_session = wanted["subject"], wanted["session"]
    if ss.get("un_subject") not in subjects:
        ss.un_subject = subjects[0]


def render() -> None:
    bank, ss = state.get_bank(), st.session_state
    subjects = [s for s in home_page.SUBJECT_ORDER if any(q.subject == s for q in bank.questions)]
    if not subjects:
        st.title("Unit-wise practice", anchor=False)
        st.info("Subscribe to a subject to open its questions.", icon=":material/lock:")
        return
    _apply_request(subjects)
    st.button("Home", icon=":material/arrow_back:", key="un-back", type="tertiary", on_click=state.go, args=("home",))
    title = st.empty()
    st.segmented_control("Paper", subjects, key="un_subject", required=True, label_visibility="collapsed",
                         format_func=lambda s: SUBJECTS[s].short)
    subject = ss.un_subject
    info = SUBJECTS[subject]
    title.title(f"{info.short}: unit-wise practice", anchor=False)

    mine = [q for q in bank.questions if q.subject == subject]
    choices = session_choices(mine)
    if ss.get("un_session") not in choices:
        ss.un_session = ALL
    with st.container(key="home-card-units-bar", horizontal=True, vertical_alignment="bottom"):
        session = st.selectbox("Year / exam", list(choices), key="un_session", format_func=choices.__getitem__, width=300)
        chosen = state.Filters(subject=subject, session=session)
        questions = [q for q in mine if chosen.matches(q)]
        st.button(f"Practise all {len(questions)}", type="primary", icon=":material/quiz:", key="un-all",
                  on_click=state.practise, args=(subject, session))
        exam = next((x for x in sessions(mine, {q.id for q in mine}, [subject]) if x.key == session), None)
        if exam:
            paper = timed_paper(exam, exam.subjects[0])
            st.button(f"Timed test · {paper.minutes} min", icon=":material/timer:", key="un-timed",
                      on_click=mock_page.begin, args=(subject, paper))
        st.toggle("Shuffle", key="shuffle")

    counts = {label: sum(q.macro_unit == label for q in questions) for label in info.unit_labels}
    with st.container(key="unit-list"):
        for i in range(0, len(info.units), 2):
            for col, no in zip(st.columns(2), (i + 1, i + 2)):
                label = info.unit_label(no)
                n = counts[label]
                col.button(f"**{no:02d}** \u2002 {info.units[no - 1]} \u2002 :gray[{n} question{'' if n == 1 else 's'}]",
                           key=f"un-{no}", width="stretch", disabled=not n, on_click=state.practise,
                           args=(subject, session, label))
