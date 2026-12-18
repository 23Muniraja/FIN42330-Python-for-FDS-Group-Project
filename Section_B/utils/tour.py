"""
Guided tour (v1.6): a spotlight that points at each part of the page in turn, with a speech bubble
(Skip tour / Back / Next). Replaces the pop-up cards of v1.4.

* Starts automatically the first time someone opens Home in a browser session.
* "Take the tour" in the sidebar starts it again from any page.
* Python decides WHEN to start; the drawing and the Back/Next buttons run in the browser
  (window.pennywiseTour in utils/ui.py: site_script), so moving through the tour doesn't reload the page.
* Each step names a CSS selector (or a list of selectors) for the parts of the page to highlight
  (Streamlit gives every element with a key the class "st-key-<key>"). A list highlights all of them at
  once, for example a top-bar button and the Home card that opens the same page; targets that are not on
  the current page are skipped. A step with no target is shown in the centre.
"""

import json

import streamlit as st

TOUR_STEPS = [
    {"title": "Welcome to Pennywise", "target": None,
     "text": "Learn how a portfolio is built for someone like you, step by step. This tour points out each "
             "part of the site. It takes about 30 seconds, and you can skip it at any time."},
    {"title": "Find your way around", "target": ".st-key-topnav",
     "text": "These buttons take you to every part of the site. The highlighted one shows where you are."},
    {"title": "Build my profile", "target": [".st-key-nav_profile", ".st-key-home_card_profile"],
     "text": "Start here, from the top bar or the Home card (both open the same page): a few quick cards about "
             "you, then a few friendly questions (2 to 7, depending on your answers). Each answer drops a coin in the piggy bank; fill it to unlock "
             "your portfolio."},
    {"title": "My portfolio", "target": ".st-key-nav_portfolio",
     "text": "Your risk level, cash buffer and split across 9 sector groups, why the mix looks that way, how "
             "long a target might take (for goals that have one), and a chat with the AI about it."},
    {"title": "Markets", "target": ".st-key-nav_markets",
     "text": "The top performing stocks of each sector group by our score and by return, and the lists of companies in the "
             "S&P 500, the S&P SmallCap 600 and the sector indices. Ranked screens of past data, not advice."},
    {"title": "Portfolio manager", "target": ".st-key-nav_manager",
     "text": "Download your example portfolio as a file, load it later and see how it has drifted, with "
             "examples of how to get back on track."},
    {"title": "Market Sentiment", "target": [".st-key-nav_sentiment", ".st-key-home_card_sentiment"],
     "text": "Top bar or Home card, the same page: today's moves for the US sector groups and the sentiment of the "
             "latest news that matters to them, rated by AI, plus a 5-day trend."},
    {"title": "Learn & Ask AI", "target": [".st-key-nav_learn", ".st-key-home_card_ask"],
     "text": "Top bar or the Learn & Ask AI card on Home, the same page: investing basics in plain English from trusted "
             "sources, and an AI that answers beginner questions."},
    {"title": "Reviews & updates", "target": ".st-key-nav_reviews",
     "text": "Tell us what works and what doesn't, and see what the developers changed."},
    {"title": "About us", "target": ".st-key-nav_about",
     "text": "Meet the four creators (with a link to each LinkedIn profile) and read what every part of the site does."},
    {"title": "Your profile", "target": ".st-key-nav_me",
     "text": "Change your details, goal, target (if your goal has one) or regular plan here at any time. Everything updates straight away."},
    {"title": "Light or dark", "target": ".st-key-nav_theme",
     "text": "Switch between light and dark mode whenever you like."},
    {"title": "Ready?", "target": ".st-key-home_card_profile",
     "text": "No sign-up: your details stay in this browser tab only. Pennywise is educational, not financial "
             "advice. Ready to fill your piggy bank?",
     "finish": "Build my profile", "go": ".st-key-nav_profile button"},
]


def init_tour_state():
    st.session_state.setdefault("tour_done", False)   # shown once per browser session
    st.session_state.setdefault("tour_force", False)  # set by the sidebar button


def restart_tour():
    """Sidebar button: show the tour again."""
    st.session_state.tour_force = True


def maybe_show_tour(current_page) -> None:
    """Start the tour on the first visit to Home, or when the sidebar button asks for it."""
    ss = st.session_state
    on_home = current_page.url_path in ("", "home")
    if (on_home and not ss.tour_done) or ss.tour_force:
        ss.tour_done, ss.tour_force = True, False
        steps = json.dumps(TOUR_STEPS)
        # Wait until the browser script and the navigation bar exist, then start
        st.html(f"""
<script>
(function go(n) {{
  if (window.pennywiseTour && document.querySelector('.st-key-topnav')) {{ setTimeout(() => window.pennywiseTour.start({steps}), 600); }}
  else if (n < 60) {{ setTimeout(() => go(n + 1), 150); }}
}})(0);
</script>
""", unsafe_allow_javascript=True)
