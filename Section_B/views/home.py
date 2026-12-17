"""Welcome page: explains the service in plain words and points to the first step."""

import streamlit as st

from utils.ui import disclaimer

st.title("🧭 First Portfolio Guide")
st.subheader("Learn how a portfolio is built, step by step, for someone like you.")

st.markdown(
    "Investing can feel full of jargon. This website turns your situation and your "
    "comfort with risk into an **example portfolio**, shows how it's built, and uses AI "
    "to explain it in plain English. No sign-up, no account, and nothing is stored."
)

col1, col2, col3 = st.columns(3)
with col1:
    st.markdown("#### 1️⃣ Tell us about you")
    st.write("A short profile and 10 questions about your goals and how you feel about risk. About 3 minutes.")
with col2:
    st.markdown("#### 2️⃣ See your example portfolio")
    st.write("Your risk level, a cash safety buffer, and a split across 11 stock-market sectors, with charts.")
with col3:
    st.markdown("#### 3️⃣ Understand it")
    st.write("An AI explanation, today's market news mood, and a Learn page written from trusted sources.")

st.write("")
left, right, _ = st.columns([1.2, 1, 2])
with left:
    st.page_link("views/profile.py", label="**Start: build my profile →**", icon="📝")
with right:
    st.page_link("views/learn.py", label="Just browse the basics", icon="📚")

st.write("")
with st.expander("🔒 What happens to my details?"):
    st.markdown(
        "- Everything you enter stays **in this browser tab only**. Nothing is saved to a "
        "database or file, and it's deleted when you close the tab or click *Clear my data*.\n"
        "- When you ask for an AI explanation, we send your **answers and the example "
        "portfolio** to Google's Gemini AI. We **never send your name or gender**.\n"
        "- We use your answers only to build the example. We don't sell anything and "
        "don't share your data."
    )

with st.expander("🤔 Is this financial advice?"):
    st.markdown(
        "No. This is an **educational tool**. The example portfolio shows *how* a mix could be "
        "built for a profile like yours, so you can learn the ideas. It doesn't recommend "
        "buying or selling anything. For decisions about your own money, speak to a financial "
        "adviser authorised by the Central Bank of Ireland."
    )

disclaimer()
