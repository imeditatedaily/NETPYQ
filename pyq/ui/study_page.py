"""Study: one place for everything to read, instead of a tab for each."""

import streamlit as st

from . import state

CARDS = [
    ("notes", ":material/auto_stories:", "Study Notes", "Chapters to read like a book, with past questions marked."),
    ("knowledge", ":material/school:", "Knowledge Base", "Key facts and common traps for every topic."),
    ("texts", ":material/menu_book:", "Sanskrit Texts", "The source texts line by line, with the lines NTA has asked."),
    ("trends", ":material/trending_up:", "PYQ Trends", "Which units and topics are asked most, paper by paper."),
    ("daily", ":material/today:", "Question of the day", "One real question every day, ready to share."),
    ("bank", ":material/table_chart:", "Question Bank", "How many questions there are from each unit and exam."),
]
ADMIN_CARDS = [("library", ":material/folder_open:", "Source Library", "Your own PDFs and source texts. Only admins see this.")]


def render() -> None:
    st.title("Study", anchor=False)
    cards = CARDS + (ADMIN_CARDS if state.is_admin() else [])
    for i in range(0, len(cards), 2):
        for col, (page, icon, title, about) in zip(st.columns(2), cards[i:i + 2]):
            with col, st.container(key=f"home-card-study-{page}"):
                st.markdown(f"#### {icon} {title}")
                st.caption(about)
                st.button(f"Open {title}", key=f"study-{page}", on_click=state.go, args=(page,))
