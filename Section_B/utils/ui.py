"""
Streamlit helpers shared by every page: session state, sidebar, disclaimer and
cached data loaders.

Nothing is saved to disk: the user's profile and answers live only in
st.session_state and disappear when the browser tab is closed.
"""

import streamlit as st

from utils.config import DISCLAIMER, RISK_LEVELS, get_finnhub_key, get_gemini_key
from utils.news import load_news, load_quotes
from utils.portfolio import load_prices, monthly_returns

SESSION_DEFAULTS = {
    "profile": None,       # dict from the profile form
    "answers": {},         # questionnaire answers {q1: label, ...}
    "result": None,        # output of questionnaire.score_answers
    "explanation": None,   # AI explanation of the portfolio
    "chat": [],            # Ask AI history [{"role", "content"}]
}


def init_state():
    for key, value in SESSION_DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = value if not isinstance(value, (dict, list)) else type(value)()


def clear_my_data():
    for key in SESSION_DEFAULTS:
        st.session_state.pop(key, None)
    init_state()


def disclaimer():
    st.info(DISCLAIMER, icon="ℹ️")


def sidebar():
    """Profile summary, key status and a button to wipe the session."""
    with st.sidebar:
        profile, result = st.session_state.profile, st.session_state.result
        if profile:
            st.markdown(f"**Hi {profile['name']} 👋**")
            if result:
                lvl = result["level"]
                st.markdown(f"Risk level: **{lvl} of 5 – {RISK_LEVELS[lvl]['name']}**")
            else:
                st.caption("Questionnaire not finished yet.")
        else:
            st.caption("You're exploring as a guest.")

        st.caption("🔒 Your details stay in this browser tab only and are deleted when you close it.")
        if st.button("Clear my data", width="stretch"):
            clear_my_data()
            st.rerun()

        st.divider()
        st.caption("Service status")
        st.caption(("🟢" if get_gemini_key() else "🔴") + " Gemini AI key")
        st.caption(("🟢" if get_finnhub_key() else "🟠") + " Finnhub news key")


# --- Cached loaders (Streamlit re-runs pages often; these avoid repeated downloads) ---
@st.cache_data(ttl=6 * 3600, show_spinner="Loading sector price history…")
def cached_returns():
    prices, source = load_prices()
    return monthly_returns(prices), source


@st.cache_data(ttl=15 * 60, show_spinner="Fetching the latest market news…")
def cached_news(key: str):
    return load_news(key)


@st.cache_data(ttl=5 * 60, show_spinner="Fetching today's sector prices…")
def cached_quotes(key: str):
    return load_quotes(key)
