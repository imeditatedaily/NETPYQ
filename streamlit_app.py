"""UGC NET PYQ practice: Paper 1, Yoga (100) and Indian Knowledge System (103).

Users sign in with Google; each subject unlocks with a monthly Razorpay plan.

Run locally without sign-in or payments:  NETPYQ_DEV_MODE=1 streamlit run streamlit_app.py
"""

import streamlit as st

from pyq import config
from pyq.access import free_paper_label
from pyq.filters import ALL
from pyq.syllabus import SUBJECTS
from pyq.ui import (account, admin_page, analytics_page, bank_page, knowledge_page, legal, library_page, plans_page,
                    daily_page, home_page, mock_page, practice_page, protect, review_page, sidebar, state,
                    notes_page, study_page, style, texts_page, topbar, trends_page, units_page)

st.set_page_config(page_title="UGC NET PYQ Practice", page_icon=":material/insights:", layout="wide")
style.inject()
state.init()
account.gate()            # stops here with the sign-in screen until the user is signed in
admin = st.session_state.is_admin
protect.apply()           # no copying/saving/printing, and an email watermark (not for admins)

home_first = config.START_PAGE != "practice"
PAGES = {
    # The default page always lives at "/", so it takes no url_path.
    "home": st.Page(home_page.render, title="Home", icon=":material/home:", default=home_first,
                    **({} if home_first else {"url_path": "home"})),
    "units": st.Page(units_page.render, title="Unit-wise practice", icon=":material/quiz:", url_path="units"),
    "practice": st.Page(practice_page.render, title="Practice", icon=":material/quiz:", default=not home_first,
                        **({"url_path": "practice"} if home_first else {})),
    "mock": st.Page(mock_page.render, title="Mock Test", icon=":material/timer:", url_path="mock"),
    "review": st.Page(review_page.render, title="Review Mistakes", icon=":material/replay:", url_path="review"),
    "analytics": st.Page(analytics_page.render, title="My Progress", icon=":material/monitoring:", url_path="analytics"),
    "study": st.Page(study_page.render, title="Study", icon=":material/auto_stories:", url_path="study"),
    "trends": st.Page(trends_page.render, title="PYQ Trends", icon=":material/trending_up:", url_path="trends"),
    "daily": st.Page(daily_page.render, title="Question of the day", icon=":material/today:", url_path="daily"),
    "knowledge": st.Page(knowledge_page.render, title="Knowledge Base", icon=":material/school:", url_path="knowledge"),
    "notes": st.Page(notes_page.render, title="Study Notes", icon=":material/auto_stories:", url_path="notes"),
    "texts": st.Page(texts_page.render, title="Sanskrit Texts", icon=":material/menu_book:", url_path="texts"),
    "bank": st.Page(bank_page.render, title="Question Bank", icon=":material/table_chart:", url_path="bank"),
    "plans": st.Page(plans_page.render, title="Subscription", icon=":material/workspace_premium:", url_path="plans"),
}
if admin:   # the Source Library lists the owner's own Drive files and notes
    PAGES["library"] = st.Page(library_page.render, title="Source Library", icon=":material/menu_book:", url_path="library")
    PAGES["admin"] = st.Page(admin_page.render, title="Admin", icon=":material/admin_panel_settings:", url_path="admin")

# Pricing and policies stay reachable after sign-in, from the footer.
PAGES |= dict(zip((p[0] for p in legal.PAGES), legal.st_pages()))
page = st.navigation(list(PAGES.values()), position="hidden")     # topbar draws the four tabs

# Buttons ask for a page change through a callback (state.go); act on it here.
if (target := st.session_state.pop("goto", None)) in PAGES:
    st.switch_page(PAGES[target])

current = next(key for key, p in PAGES.items() if p.url_path == page.url_path)
topbar.render(PAGES, current)
if current in sidebar.PAGES:
    sidebar.render(state.get_bank())
else:
    style.hide_sidebar()
state.show_notice()

# Tell a user who hasn't unlocked the subject they're practising how to get it.
if not admin and current == "practice":
    subject, unlocked = st.session_state.f_subject, st.session_state.unlocked
    if subject != ALL and subject not in unlocked:
        with st.container(border=True, horizontal=True, vertical_alignment="center"):
            st.markdown(f":material/lock: **{SUBJECTS[subject].display}** is locked. The free real paper "
                        f"({free_paper_label()}) and the sample questions are open; subscribe to practise every real paper.")
            st.button("See plans", icon=":material/workspace_premium:", on_click=state.go, args=("plans",))
    elif subject == ALL and not unlocked:
        with st.container(border=True, horizontal=True, vertical_alignment="center"):
            st.markdown(":material/lock: You're on the **free plan**: one full real paper "
                        f"({free_paper_label()}) plus sample questions. Subscribe to a subject to practise all its papers.")
            st.button("See plans", icon=":material/workspace_premium:", on_click=state.go, args=("plans",))

page.run()
if current not in ("practice", "mock", "review"):     # nothing under a question but the question
    topbar.footer()
