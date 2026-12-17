"""
Learn & Ask AI: sourced educational topics with infographics, and the Ask AI chat.
In the chat view the question box is fixed at the bottom and the conversation scrolls.
"""

import streamlit as st

from utils import charts
from utils.education import ADVICE_VS_INFO, TOPICS, format_sources
from utils.llm import chat_reply, gemini_available
from utils.portfolio import DataUnavailable, diversification_curve, sector_risk_return
from utils.ui import AVATARS, cached_returns, disclaimer

ss = st.session_state
BASICS, CHAT = ":material/menu_book: Investing basics", ":material/chat: Ask AI"

st.title(":material/menu_book: Learn & Ask AI")
view = st.segmented_control("View", [BASICS, CHAT], default=BASICS, key="learn_view",
                            label_visibility="collapsed") or BASICS

# ----------------------------------------------------------------------------
# Investing basics (fixed, sourced content: not written by the AI)
# ----------------------------------------------------------------------------
if view == BASICS:
    st.markdown("Short, plain-English explanations. Each topic shows the trusted source it's based on. "
                "Have a question? Switch to **Ask AI** above.")
    st.success(ADVICE_VS_INFO, icon=":material/balance:")
    try:
        returns, source = cached_returns()
    except DataUnavailable:
        returns, source = None, None

    for topic in TOPICS:
        with st.expander(topic["title"], expanded=topic is TOPICS[0]):
            st.markdown(topic["body"])
            if returns is not None and topic["title"].startswith("4."):
                st.pyplot(charts.diversification_chart(diversification_curve(returns)), width="stretch")
                st.caption("Average of 300 random equal-weight mixes for each number of sectors. "
                           f"Monthly data {returns.index[0]:%b %Y}–{returns.index[-1]:%b %Y} ({source}).")
            if returns is not None and topic["title"].startswith("5."):
                st.pyplot(charts.risk_return_scatter(sector_risk_return(returns)), width="stretch")
                st.caption("Past results over a short period; they don't predict future returns.")
            st.markdown(format_sources(topic["sources"]))
    disclaimer()

# ----------------------------------------------------------------------------
# Ask AI chat
# ----------------------------------------------------------------------------
else:
    st.caption("Ask any beginner question about investing. The AI gives **general explanations**, not "
               "personal advice, and it can't see live prices.")
    if not gemini_available():
        st.warning("No Gemini API key found in .env, so the chat is switched off. "
                   "The Investing basics view still works.")

    SUGGESTIONS = ["What is an ETF?", "Why does diversification lower risk?",
                   "Saving vs investing: what's the difference?", "How does inflation affect my cash?"]
    picked = None
    for col, text in zip(st.columns(len(SUGGESTIONS)), SUGGESTIONS):
        if col.button(text, width="stretch", disabled=not gemini_available(), key=f"learn_{text}"):
            picked = text

    chat_box = st.container(height=480, border=True)
    with chat_box:
        if not ss.chat:
            with st.chat_message("assistant", avatar=AVATARS["assistant"]):
                st.markdown("Hi! I'm here to explain investing ideas in plain English. "
                            "Pick a question above or type your own below.")
        for message in ss.chat:
            with st.chat_message(message["role"], avatar=AVATARS[message["role"]]):
                st.markdown(message["content"])

    typed = st.chat_input("Ask a question about investing…", disabled=not gemini_available())
    question = typed or picked
    if question:
        ss.chat.append({"role": "user", "content": question})
        with chat_box:
            with st.chat_message("user", avatar=AVATARS["user"]):
                st.markdown(question)
            with st.chat_message("assistant", avatar=AVATARS["assistant"]):
                with st.spinner("Thinking…"):
                    answer, error = chat_reply(ss.chat)
                if error:
                    st.error(error)
                    ss.chat.pop()  # drop the unanswered question
                else:
                    st.markdown(answer)
                    ss.chat.append({"role": "assistant", "content": answer})

    if ss.chat and st.button("Clear chat"):
        ss.chat = []
        st.rerun()
