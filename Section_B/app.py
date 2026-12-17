"""
DAMM Hub – Investing and Learning. An AI-powered educational investing website.

Start it with:   streamlit run app.py

This file sets up the page style and the navigation bar across the top.
Each page lives in views/.
"""

import streamlit as st

from utils.config import APP_NAME, BASE_DIR
from utils.ui import init_state, inject_css, sidebar

st.set_page_config(page_title=f"{APP_NAME} – Investing and Learning", page_icon="🧭", layout="wide")
init_state()
inject_css()
st.logo(str(BASE_DIR / "assets" / "logo.svg"), size="large")

pages = [
    st.Page("views/home.py", title="Home", icon="🏠", default=True),
    st.Page("views/profile.py", title="Build my profile", icon="🐷"),
    st.Page("views/portfolio.py", title="My portfolio", icon="📊"),
    st.Page("views/manager.py", title="Portfolio manager", icon="🧰"),
    st.Page("views/sentiment.py", title="Market mood", icon="📰"),
    st.Page("views/learn.py", title="Learn & Ask AI", icon="📚"),
    st.Page("views/reviews.py", title="Reviews & updates", icon="⭐"),
]

navigation = st.navigation(pages, position="top")  # a tab for every section along the top
sidebar()
navigation.run()
