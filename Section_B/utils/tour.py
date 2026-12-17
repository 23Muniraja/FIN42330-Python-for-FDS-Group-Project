"""
Guided tour: a short series of pop-up cards shown the first time someone opens the home page,
with Back / Next and a "Skip tour" button on every card.

* Shown once per browser session (closing it with ✕, Esc or a click outside also counts as done).
* "Take the tour" in the sidebar starts it again from any page.
* Built with st.dialog: each Back/Next only redraws the pop-up (a "fragment"), not the whole page.
"""

import streamlit as st

TOUR_STEPS = [
    {"icon": "👋", "title": "Welcome to DAMM Hub",
     "text": "DAMM Hub helps you **learn how a portfolio is built** for someone like you, step by step. "
             "This quick tour takes about 30 seconds. You can skip it at any time."},
    {"icon": "🧭", "title": "Find your way around",
     "text": "The **tabs at the top** take you to every part of the site. The highlighted tab shows where "
             "you are. Your name and risk level appear in the **sidebar** once you've built your profile."},
    {"icon": "🐷", "title": "1. Build my profile",
     "text": "A few quick cards about you and your goal, then **10 friendly questions**, one at a time. "
             "Each answer drops a coin in the **piggy bank**; fill it to unlock your portfolio. "
             "Not sure what an option means? Tap the **ℹ️** button."},
    {"icon": "📊", "title": "2. My portfolio",
     "text": "Your **risk level**, a cash safety buffer and a split across 9 stock-market sector groups. "
             "**Why this mix?** explains every share, **Compare** shows the levels either side, and the "
             "**target planner** estimates how long your goal might take. Hover over any chart to see values."},
    {"icon": "🤖", "title": "Ask the AI about it",
     "text": "At the bottom of *My portfolio*, chat with the AI: tap **Explain my example portfolio** or type "
             "your own question. It explains the numbers; it never chooses them, and it **never sees your "
             "name or gender**."},
    {"icon": "🧰", "title": "3. Portfolio manager",
     "text": "**Download** your portfolio as a file and **load it later** to see how it has drifted from "
             "its target mix, with examples of how to rebalance. The file stays with you."},
    {"icon": "📰", "title": "4. Market mood and learning",
     "text": "**Market mood** shows today's sector moves and the mood of the latest news, plus a 5-day trend. "
             "**Learn & Ask AI** explains the basics from trusted sources and answers beginner questions. "
             "Tell us what you think in **Reviews & updates**."},
    {"icon": "🔒", "title": "Your privacy, and one reminder",
     "text": "No sign-up. Your details stay **in this browser tab only** and are deleted when you close it. "
             "DAMM Hub is **educational, not financial advice**.\n\nReady to fill your piggy bank?"},
]


def init_tour_state():
    st.session_state.setdefault("tour_done", False)
    st.session_state.setdefault("tour_step", 0)
    st.session_state.setdefault("tour_force", False)


def _finish_tour():
    """Called by Skip, Finish, or closing the pop-up (✕ / Esc / click outside)."""
    st.session_state.tour_done = True
    st.session_state.tour_force = False
    st.session_state.tour_step = 0


def restart_tour():
    """Sidebar button: show the tour again from the first card."""
    st.session_state.tour_done = False
    st.session_state.tour_force = True
    st.session_state.tour_step = 0


@st.dialog("Quick tour", width="medium", on_dismiss=_finish_tour)
def _tour_dialog():
    ss = st.session_state
    n = len(TOUR_STEPS)
    step = min(ss.tour_step, n - 1)
    card = TOUR_STEPS[step]

    st.progress((step + 1) / n, text=f"Step {step + 1} of {n}")
    st.markdown(f"### {card['icon']} {card['title']}")
    st.markdown(card["text"])
    st.write("")

    if step < n - 1:
        skip, back, nxt = st.columns([1.2, 1, 1])
        if skip.button("Skip tour", key="tour_skip", width="stretch"):
            _finish_tour()
            st.rerun()
        if back.button("← Back", key="tour_back", width="stretch", disabled=step == 0):
            ss.tour_step = step - 1
            st.rerun(scope="fragment")
        if nxt.button("Next →", key="tour_next", type="primary", width="stretch"):
            ss.tour_step = step + 1
            st.rerun(scope="fragment")
    else:
        back, own, start = st.columns([1, 1.3, 1.6])
        if back.button("← Back", key="tour_back_last", width="stretch"):
            ss.tour_step = step - 1
            st.rerun(scope="fragment")
        if own.button("Explore on my own", key="tour_explore", width="stretch"):
            _finish_tour()
            st.rerun()
        if start.button("🐷 Build my profile →", key="tour_start", type="primary", width="stretch"):
            _finish_tour()
            ss.tour_goto = "views/profile.py"  # app.py switches page on the next full run
            st.rerun()


def maybe_show_tour(current_page) -> None:
    """Open the tour on the first visit to the home page, or whenever the sidebar button asks for it."""
    ss = st.session_state
    goto = ss.pop("tour_goto", None)
    if goto:
        st.switch_page(goto)
    on_home = current_page.url_path in ("", "home")
    if not ss.tour_done and (on_home or ss.tour_force):
        _tour_dialog()
