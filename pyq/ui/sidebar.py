"""Sidebar: the question filters, shown only on the pages they apply to."""

import streamlit as st

from ..bank import Bank
from ..filters import ALL, apply, session_choices, topic_choices, type_choices, unit_choices
from ..syllabus import SUBJECTS
from . import state

PAGES = ("practice", "bank", "library")      # the pages these filters apply to


def _select(label: str, choices: dict[str, str], key: str, **kwargs) -> str:
    # A dependent filter can lose its current value (say, a unit of the other
    # subject); fall back to "all" before the widget is drawn.
    if st.session_state.get(key) not in choices:
        st.session_state[key] = ALL
    return st.selectbox(label, list(choices), format_func=choices.__getitem__, key=key, **kwargs)


def render(bank: Bank) -> None:
    questions = bank.questions
    with st.sidebar:
        st.header("Filters", anchor=False)
        subject = st.segmented_control(
            "Subject", [ALL, *SUBJECTS], key="f_subject", required=True,
            format_func=lambda s: "All" if s == ALL else SUBJECTS[s].short,
        )
        in_subject = [q for q in questions if subject in (ALL, q.subject)]
        _select("Exam year / session", session_choices(in_subject), "f_session",
                help="Only dated papers appear by year. The built-in samples are undated.")
        unit = _select("Syllabus unit", unit_choices(in_subject, subject), "f_unit")
        _select("Micro-topic", topic_choices(questions, subject, unit), "f_topic")
        _select("Question format", type_choices(), "f_qtype")
        st.toggle("Shuffle questions", key="shuffle", help="Applies when a new attempt starts.")
        matched = len(apply(questions, state.current_filters()))
        st.caption(f"**{matched}** of {len(questions)} questions match")
