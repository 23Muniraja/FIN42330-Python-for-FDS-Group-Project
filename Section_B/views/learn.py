"""
Learn & Ask AI (v1.13): a photo-card grid of the 11 investing topics. Open a topic to read it, try a live
example (where there is one) and check yourself with a 3-question quiz. Progress (read, quiz score) lives in
this browser session only. The Ask AI chat is a second tab. Topic text, quiz questions and alt text are
hand-written in utils/education.py; the example maths is in utils/learn_activities.py.
"""

import streamlit as st

from utils import charts
from utils.education import (ADVICE_VS_INFO, LEARN_BANNER, QUIZ_IMAGE, SCAM_FLAGS, SCAM_OFFERS, TOPICS,
                             format_sources)
from utils.learn_activities import (cash_after_inflation, diversification_point, drift_example, quiz_options,
                                    score_flags, score_quiz, sector_facts)
from utils.llm import chat_reply, gemini_available
from utils.photos import photo_data_uri
from utils.portfolio import DataUnavailable, diversification_curve, sector_risk_return
from utils.ui import AVATARS, cached_returns, disclaimer, ld, photo_card_css, photo_card_html

ss = st.session_state
BASICS, CHAT = ":material/menu_book: Investing basics", ":material/chat: Ask AI"
BY_SLUG = {t["slug"]: t for t in TOPICS}

st.html(f"""<style>
{photo_card_css("learn_card_", "learn_go_")}
[data-testid="stMainBlockContainer"] {{ max-width: 1040px; }}
</style>""")


def banner(image: str, alt: str, height: int = 190) -> None:
    """A wide photo across the page (a flat block if the file is missing)."""
    uri = photo_data_uri(image, width=1400)
    if uri:
        st.html(f'<img src="{uri}" alt="{alt}" style="display:block;width:100%;height:{height}px;'
                f'object-fit:cover;border-radius:12px">')


def open_topic(slug):
    ss.learn_topic = slug
    if slug and slug not in ss.learn_read:
        ss.learn_read = [*ss.learn_read, slug]


def badge(slug: str) -> str:
    """Small progress note under a card's text (words and a mark, never colour alone)."""
    quiz = ss.learn_scores.get(slug)
    if quiz:
        return f"✓ Quiz {quiz['score']}/{quiz['total']}"
    return "✓ Read" if slug in ss.learn_read else ""


st.title(":material/menu_book: Learn & Ask AI")
view = st.segmented_control("View", [BASICS, CHAT], default=BASICS, key="learn_view",
                            label_visibility="collapsed") or BASICS

# ----------------------------------------------------------------------------
# Investing basics (fixed, sourced content: not written by the AI)
# ----------------------------------------------------------------------------
if view == BASICS and ss.learn_topic is None:
    banner(LEARN_BANNER["image"], LEARN_BANNER["alt"])
    st.markdown("Short, plain-English topics, each based on a trusted source. Open one to read it, try a "
                "live example and check yourself with three questions. Have a question? Switch to "
                "**Ask AI** above.")
    done = sum(1 for t in TOPICS if t["slug"] in ss.learn_scores)
    st.caption(f"Opened {len(ss.learn_read)} of {len(TOPICS)} topics · quiz taken on {done}. "
               "Your progress is kept in this browser tab only.")
    st.success(ADVICE_VS_INFO, icon=":material/balance:")
    for row in range(0, len(TOPICS), 3):
        for col, topic in zip(st.columns(3, gap="medium"), TOPICS[row:row + 3]):
            with col, st.container(key=f"learn_card_{topic['slug']}"):
                st.html(photo_card_html(topic["image"], topic["alt"], topic["short_title"], topic["hook"],
                                        note=" · ".join(x for x in (topic["source_line"], badge(topic["slug"])) if x),
                                        lines=(1, 2, 2)))
                st.button("Read →", key=f"learn_go_{topic['slug']}", type="tertiary",
                          on_click=open_topic, args=(topic["slug"],))
    disclaimer()

elif view == BASICS:
    topic = BY_SLUG[ss.learn_topic]
    index = TOPICS.index(topic)
    slug = topic["slug"]
    st.button(":material/arrow_back: All topics", key="learn_back", type="tertiary", on_click=open_topic, args=(None,))
    banner(topic["image"], topic["alt"], height=220)
    st.header(topic["title"])
    st.markdown(topic["body"])
    try:
        returns, source = cached_returns()
    except DataUnavailable:
        returns, source = None, None

    # ---- Try it: live examples (real data where there is data) ---------------------------------
    if slug == "diversification" and returns is not None:
        st.subheader(":material/science: Try it: how many sectors?")
        curve = diversification_curve(returns)
        n = st.slider("Number of sectors you hold (equal amounts)", 1, len(curve), 3, key="ex_div_n")
        point = diversification_point(curve, n)
        a, b = st.columns(2)
        a.metric(f"Typical yearly risk with {point['n']} sector(s)", f"{point['risk']:.1%}",
                 f"{-point['fall']:.0%} vs one sector" if point["n"] > 1 else None, delta_color="off")
        b.metric("Typical yearly risk with 1 sector", f"{point['risk_one']:.1%}")
        st.pyplot(charts.diversification_chart(curve), width="stretch")
        st.caption("Average of 300 random equal-weight mixes for each number of sectors. "
                   f"Monthly data {returns.index[0]:%b %Y}–{returns.index[-1]:%b %Y} ({source}). "
                   "Past results do not predict future returns.")
    if slug == "sectors" and returns is not None:
        st.subheader(":material/science: Try it: pick a sector")
        table = sector_risk_return(returns)
        choice = st.selectbox("Sector group", list(table["Sector"]), key="ex_sector")
        facts = sector_facts(table, choice)
        a, b, c = st.columns(3)
        a.metric("Style", facts["style"])
        b.metric("Yearly ups and downs (volatility)", f"{facts['volatility']:.1%}")
        c.metric("Average yearly return (past)", f"{facts['avg_return']:+.1%}", delta_color="off")
        st.pyplot(charts.risk_return_scatter(table), width="stretch")
        st.caption("Past results over a short period; they do not predict future returns.")
    if slug == "cash-and-inflation":
        st.subheader(":material/science: Try it: what inflation does to cash")
        c1, c2 = st.columns(2)
        amount = c1.number_input("Cash you hold (€)", 100, 1_000_000, 10_000, step=500, key="ex_cash_amount")
        years = c2.slider("Years", 1, 30, 10, key="ex_cash_years")
        c3, c4 = st.columns(2)
        interest = c3.slider("Interest you earn (% a year)", 0.0, 6.0, 1.0, 0.25, key="ex_cash_interest")
        inflation = c4.slider("Inflation (% a year)", 0.0, 10.0, 3.0, 0.25, key="ex_cash_inflation")
        out = cash_after_inflation(amount, interest / 100, inflation / 100, years)
        a, b = st.columns(2)
        a.metric(f"Balance after {years} years", f"€{out['nominal']:,.0f}")
        b.metric("What it buys in today's prices", f"€{out['real']:,.0f}",
                 f"{-out['lost']:+,.0f}" if out["lost"] > 0 else f"+{-out['lost']:,.0f}", delta_color="off")
        st.caption("Made-up rates for practice, not a forecast. When inflation is higher than the interest you earn, "
                   "the number in your account grows but what it buys shrinks.")
    if slug == "rebalancing":
        st.subheader(":material/science: Try it: watch a mix drift")
        c1, c2, c3 = st.columns(3)
        pct = c1.slider("Start: shares (%), the rest cash", 10, 90, 60, 5, key="ex_reb_pct")
        sg = c2.slider("Shares grow by (% in a year)", -30, 40, 20, key="ex_reb_sg")
        cg = c3.slider("Cash grows by (% in a year)", 0, 5, 1, key="ex_reb_cg")
        out = drift_example(10_000, pct / 100, sg / 100, cg / 100)
        a, b, c = st.columns(3)
        a.metric("Shares share now", f"{out['shares_pct_now']:.0%}", f"{out['drift'] * 100:+.0f} points vs start",
                 delta_color="off")
        b.metric("Total now (started at €10,000)", f"€{out['total']:,.0f}")
        c.metric("To get back to the start mix", f"Move €{abs(out['move_to_cash']):,.0f}",
                 "from shares to cash" if out["move_to_cash"] > 0 else "from cash to shares", delta_color="off")
        st.caption("Made-up numbers for practice. Rebalancing means moving money back to your original mix, "
                   "for example once a year.")
    if slug == "red-flags":
        st.subheader(":material/science: Try it: spot the red flags")
        st.caption("These offers are invented. Tick every red flag you can see, then check.")
        picks = []
        for i, offer in enumerate(SCAM_OFFERS):
            with st.container(border=True):
                st.markdown(f"**Offer {i + 1}**  \n{offer['text']}")
                chosen = st.pills("Red flags you can see", list(range(len(SCAM_FLAGS))), selection_mode="multi",
                                  format_func=lambda k: SCAM_FLAGS[k], key=f"ex_flags_{i}")
                picks.append(chosen or [])
        if st.button("Check my answers", key="ex_flags_check"):
            ss.learn_flags_checked = True
        if ss.get("learn_flags_checked"):
            for i, (offer, chosen) in enumerate(zip(SCAM_OFFERS, picks)):
                r = score_flags(chosen, offer["flags"])
                text = f"**Offer {i + 1}:** " + ("spot on. " if r["perfect"] else
                       f"you found {len(r['found'])}, missed {len(r['missed'])}, ticked {len(r['extra'])} that is not there. ")
                (st.success if r["perfect"] else st.warning)(text + offer["why"],
                                                             icon=":material/check_circle:" if r["perfect"] else ":material/info:")

    st.markdown(format_sources(topic["sources"]))

    # ---- Check yourself: 3 questions, marked on the spot, kept for this visit only --------------
    st.divider()
    st.subheader(":material/quiz: Check yourself")
    saved = ss.learn_scores.get(slug)
    if saved is None:
        with st.form(f"quiz_{slug}"):
            picks = [st.radio(q["q"], quiz_options(slug, n, q), index=None, key=f"quiz_{slug}_{n}")
                     for n, q in enumerate(topic["quiz"])]
            sent = st.form_submit_button("Check my answers")
        if sent:
            if None in picks:
                st.warning("Please answer all three questions first.")
            else:
                ss.learn_scores = {**ss.learn_scores, slug: {**score_quiz(topic["quiz"], picks), "picks": picks}}
                st.rerun()
    else:
        st.markdown(f"**You got {saved['score']} of {saved['total']}.** Nobody else sees this, and it is forgotten "
                    "when you close the tab.")
        for q, r in zip(topic["quiz"], saved["results"]):
            (st.success if r["correct"] else st.error)(
                f"**{q['q']}**  \nYou chose: {r['pick']}  \n" +
                ("" if r["correct"] else f"Answer: {r['answer']}  \n") + r["why"],
                icon=":material/check_circle:" if r["correct"] else ":material/cancel:")
        st.button(":material/refresh: Try again", key=f"quiz_again_{slug}",
                  on_click=lambda: ss.update(learn_scores={k: v for k, v in ss.learn_scores.items() if k != slug}))

    # ---- Previous / next ------------------------------------------------------------------------
    prev_col, next_col = st.columns(2)
    if index > 0:
        prev_col.button(f"← {TOPICS[index - 1]['short_title']}", key="learn_prev",
                        on_click=open_topic, args=(TOPICS[index - 1]["slug"],))
    if index < len(TOPICS) - 1:
        next_col.button(f"{TOPICS[index + 1]['short_title']} →", key="learn_next",
                        on_click=open_topic, args=(TOPICS[index + 1]["slug"],))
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
