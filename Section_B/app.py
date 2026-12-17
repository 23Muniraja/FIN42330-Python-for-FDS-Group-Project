"""
First Portfolio Guide – an AI-powered educational investing website.

Start it with:   streamlit run app.py

This file only sets up the page navigation. Each page lives in views/.
"""

import streamlit as st

from utils.ui import init_state, sidebar

st.set_page_config(page_title="First Portfolio Guide", page_icon="🧭", layout="wide")
init_state()

pages = [
    st.Page("views/home.py", title="Welcome", icon="🏠", default=True),
    st.Page("views/profile.py", title="Profile & questionnaire", icon="📝"),
    st.Page("views/portfolio.py", title="My example portfolio", icon="📊"),
    st.Page("views/sentiment.py", title="Market sentiment", icon="📰"),
    st.Page("views/learn.py", title="Learn & Ask AI", icon="📚"),
]

navigation = st.navigation(pages)
sidebar()
navigation.run()
