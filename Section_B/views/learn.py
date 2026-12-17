"""Learn page: sourced educational topics, data-based infographics and the Ask AI chat."""

import streamlit as st

from utils import charts
from utils.education import ADVICE_VS_INFO, TOPICS, format_sources
from utils.llm import chat_reply, gemini_available
from utils.portfolio import DataUnavailable, diversification_curve, sector_risk_return
from utils.ui import cached_returns, disclaimer

st.title("📚 Learn the basics & Ask AI")

learn_tab, chat_tab = st.tabs(["📖 Investing basics", "💬 Ask AI"])

# ----------------------------------------------------------------------------
# Investing basics (fixed, sourced content: not written by the AI)
# ----------------------------------------------------------------------------
with learn_tab:
    st.markdown("Short, plain-English explanations. Each topic shows the trusted source it's based on.")
    st.success(ADVICE_VS_INFO, icon="⚖️")

    try:
        returns, source = cached_returns()
    except DataUnavailable:
        returns, source = None, None

    for topic in TOPICS:
        with st.expander(topic["title"], expanded=topic is TOPICS[0]):
            st.markdown(topic["body"])
            # Infographics built from real sector data
            if returns is not None and topic["title"].startswith("4."):
                st.pyplot(charts.diversification_chart(diversification_curve(returns)),
                          width="stretch")
                st.caption("Average of 300 random equal-weight mixes for each number of sectors. "
                           f"Monthly data {returns.index[0]:%b %Y}–{returns.index[-1]:%b %Y} ({source}).")
            if returns is not None and topic["title"].startswith("5."):
                st.pyplot(charts.risk_return_scatter(sector_risk_return(returns)),
                          width="stretch")
                st.caption("Past results over a short period; they don't predict future returns.")
            st.markdown(format_sources(topic["sources"]))

# ----------------------------------------------------------------------------
# Ask AI chat
# ----------------------------------------------------------------------------
with chat_tab:
    st.markdown("Ask any beginner question about investing. The AI gives **general explanations**, "
                "not personal advice, and it can't see live prices.")
    if not gemini_available():
        st.warning("No Gemini API key found in .env, so the chat is switched off. "
                   "The Investing basics tab still works.")

    SUGGESTIONS = ["What is an ETF?", "Why does diversification lower risk?",
                   "What's the difference between saving and investing?",
                   "How does inflation affect my cash?"]
    picked = None
    cols = st.columns(len(SUGGESTIONS))
    for col, text in zip(cols, SUGGESTIONS):
        if col.button(text, width="stretch", disabled=not gemini_available()):
            picked = text

    for message in st.session_state.chat:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    typed = st.chat_input("Ask a question about investing…", disabled=not gemini_available())
    question = typed or picked
    if question:
        st.session_state.chat.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Thinking…"):
                answer, error = chat_reply(st.session_state.chat)
            if error:
                st.error(error)
                st.session_state.chat.pop()  # drop the unanswered question
            else:
                st.markdown(answer)
                st.session_state.chat.append({"role": "assistant", "content": answer})

    if st.session_state.chat and st.button("Clear chat"):
        st.session_state.chat = []
        st.rerun()

disclaimer()
