"""The bar across the top of every signed-in page: four tabs, the question language and the account menu.

Every other page opens from inside one of the tabs; its tab stays lit while it is open.
"""

import streamlit as st

from . import legal, question_view, state

TABS = {"home": "Home", "study": "Study", "analytics": "My Progress", "plans": "Plans"}
ADMIN_TABS = {"admin": "Admin"}
# Pages without a tab of their own -> the tab they belong to.
PARENT = {"units": "home", "practice": "home", "mock": "home", "daily": "study", "notes": "study", "texts": "study",
          "knowledge": "study", "trends": "study", "bank": "study", "library": "study", "review": "analytics"}


def _account() -> None:
    from . import account
    ss = st.session_state
    with st.popover("Account", icon=":material/account_circle:", type="tertiary"):
        st.markdown(f"**{ss.get('user', '')}**" + (" · :blue-badge[admin]" if ss.get("is_admin") else ""))
        st.caption("Every answer is saved to your account.")
        if not account.dev_mode():
            st.button("Log out", icon=":material/logout:", on_click=st.logout)


def render(pages: dict, current: str) -> None:
    lit = PARENT.get(current, current)
    with st.container(key="topbar", horizontal=True, vertical_alignment="center", gap="small"):
        with st.container(key="topbar-tabs", horizontal=True, vertical_alignment="center", gap="small", width="content"):
            for key, label in {**TABS, **ADMIN_TABS}.items():
                if key in pages:
                    with st.container(key=f"tab-{key}-{'on' if key == lit else 'off'}", width="content"):
                        st.page_link(pages[key], label=label)
        with st.container(key="topbar-side", horizontal=True, vertical_alignment="center", gap="small",
                          horizontal_alignment="right"):
            question_view.language_toggle(compact=True)
            _account()


def footer() -> None:
    """Pricing and the policies, which must stay reachable from every main page."""
    with st.container(key="site-footer", horizontal=True, gap="small", horizontal_alignment="center"):
        for path, _, title, _ in legal.PAGES:
            st.button(title, key=f"foot-{path}", type="tertiary", on_click=state.go, args=(path,))
