"""
DAMM Hub – Investing and Learning. An AI-powered educational investing website.

Start it with:   streamlit run app.py

This file sets up the page style and the two-row navigation bar across the top.
Each page lives in views/.
"""

import streamlit as st

from utils.config import APP_NAME
from utils.tour import init_tour_state, maybe_show_tour
from utils.ui import init_state, inject_css, sidebar, site_script, top_nav

st.set_page_config(page_title=f"{APP_NAME} – Investing and Learning", page_icon="🧭", layout="wide")
init_state()
init_tour_state()
inject_css()
site_script()  # ↓ scroll button, 🌙/☀️ theme switch, chart redraw after a switch, guided tour

pages = [
    st.Page("views/home.py", title="Home", icon="🏠", default=True),
    st.Page("views/profile.py", title="Build my profile", icon="🐷"),
    st.Page("views/portfolio.py", title="My portfolio", icon="📊"),
    st.Page("views/manager.py", title="Portfolio manager", icon="🧰"),
    st.Page("views/sentiment.py", title="Market mood", icon="📰"),
    st.Page("views/learn.py", title="Learn & Ask AI", icon="📚"),
    st.Page("views/reviews.py", title="Reviews & updates", icon="⭐"),
]

# Streamlit's own menu is hidden; top_nav draws a two-row bar so every section is always visible
current = st.navigation(pages, position="hidden")
top_nav(pages, current)
sidebar()
maybe_show_tour(current)  # guided tour (spotlight): first visit to Home, or the sidebar button
current.run()
