"""
Pennywise – Investing and Learning. An AI-powered educational investing website.

Start it with:   streamlit run app.py

This file sets up the page style and the two-row navigation bar across the top.
Each page lives in views/.
"""

import streamlit as st

from utils import preload
from utils.config import APP_NAME, get_finnhub_key
from utils.tour import init_tour_state, maybe_show_tour
from utils.ui import init_state, inject_css, page_icon, sidebar, site_script, top_nav

st.set_page_config(page_title=f"{APP_NAME} – Investing and Learning", page_icon=page_icon(), layout="wide",
                   initial_sidebar_state="collapsed")
init_state()
init_tour_state()
inject_css()
site_script()  # ↓ scroll button, light/dark theme switch, chart redraw after a switch, guided tour

pages = [
    st.Page("views/home.py", title="Home", icon=":material/home:", default=True),
    st.Page("views/profile.py", title="Build my profile", icon=":material/savings:"),
    st.Page("views/portfolio.py", title="My portfolio", icon=":material/bar_chart:"),
    st.Page("views/markets.py", title="Markets", icon=":material/monitoring:"),
    st.Page("views/manager.py", title="Portfolio manager", icon=":material/tune:"),
    st.Page("views/sentiment.py", title="Market Sentiment", icon=":material/newspaper:"),
    st.Page("views/learn.py", title="Learn & Ask AI", icon=":material/menu_book:"),
    st.Page("views/reviews.py", title="Reviews & updates", icon=":material/star:"),
    st.Page("views/about.py", title="About us", icon=":material/groups:"),
]

# Streamlit's own menu is hidden; top_nav draws a two-row bar so every section is always visible
current = st.navigation(pages, position="hidden")
top_nav(pages, current)
sidebar()
if not st.session_state.get("preload_started"):   # first load of this visit: fetch Market Sentiment data in the background
    st.session_state.preload_started = True
    preload.warm(get_finnhub_key())
maybe_show_tour(current)  # guided tour (spotlight): first visit to Home, or the sidebar button
current.run()
