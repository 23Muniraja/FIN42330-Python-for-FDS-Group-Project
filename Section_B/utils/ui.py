"""
Streamlit helpers shared by every page: session state, styling (CSS), the piggy-bank
progress graphic, the sidebar, the disclaimer and cached data loaders.

Nothing personal is saved to disk: the profile and answers live only in
st.session_state and disappear when the browser tab is closed.
"""

import base64

import streamlit as st

from utils.config import (APP_NAME, APP_TAGLINE, BASE_DIR, COLOURS, DISCLAIMER, RISK_LEVELS,
                          get_finnhub_key, get_gemini_key)
from utils.news import load_news, load_quotes
from utils.portfolio import group_returns, load_prices, monthly_returns
from utils.tour import restart_tour

SESSION_DEFAULTS = {
    "profile": None,        # dict from the profile cards
    "answers": {},          # questionnaire answers {q1: label, ...}
    "result": None,         # output of questionnaire.score_answers
    "step": 0,              # which card of the profile wizard is showing
    "prev_coins": 0,        # piggy-bank coins last time (for the fill animation)
    "portfolio_chat": [],   # chat about the user's portfolio [{"role", "content"}]
    "chat": [],             # Ask AI chat on the Learn page
}


def init_state():
    for key, value in SESSION_DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = type(value)() if isinstance(value, (dict, list)) else value


def clear_my_data():
    for key in SESSION_DEFAULTS:
        st.session_state.pop(key, None)
    init_state()


# ----------------------------------------------------------------------------
# Styling
# ----------------------------------------------------------------------------
def inject_css():
    """Site-wide CSS for design option C ("Calm Clarity"): teal buttons, white cards, card animation."""
    st.html(f"""
<style>
/* Less empty space above the page content */
[data-testid="stMainBlockContainer"] {{ padding-top: 4.4rem; }}
[data-testid="stHeader"] {{ background: transparent; }}  /* only the menu button stays visible */

/* Two-row navigation bar: rounded pill buttons */
.st-key-topnav button {{ border-radius: 999px; font-weight: 600; min-height: 42px; }}
.st-key-topnav [data-testid="stHorizontalBlock"] {{ gap: .4rem; }}
.st-key-topnav hr {{ margin: .3rem 0; }}

/* Build my profile: the piggy bank column on the right stays in view while you scroll (v1.5) */
[data-testid="stColumn"]:has(.st-key-piggy_side) {{ align-self: stretch; }}
.st-key-piggy_side {{ position: sticky; top: 1rem; }}

/* Floating "scroll down" button (v1.5), shown by the script in scroll_button() */
#damm-scroll-btn {{
  position: fixed; right: 28px; bottom: 28px; z-index: 1000; width: 52px; height: 52px;
  border-radius: 50%; border: none; background: {COLOURS['brand']}; color: #fff; font-size: 24px;
  cursor: pointer; box-shadow: 0 6px 18px rgba(18,49,58,.3); transition: opacity .25s, transform .25s;
}}
#damm-scroll-btn:hover {{ background: {COLOURS['brand_dark']}; }}
#damm-scroll-btn.hidden {{ opacity: 0; transform: translateY(12px); pointer-events: none; }}

/* Headings in deep teal */
h1, h2, h3 {{ color: {COLOURS['brand_dark']}; letter-spacing: -0.02em; }}

/* Bordered containers become soft white cards */
[data-testid="stVerticalBlockBorderWrapper"] {{ background: #ffffff; border-radius: 18px; }}

/* Big call-to-action buttons on the home page (same size, side by side) */
.st-key-cta_start button, .st-key-cta_browse button {{
    height: 72px; font-size: 1.15rem; font-weight: 800; border-radius: 14px;
}}
.st-key-cta_start button {{ background: {COLOURS['brand']}; color: #ffffff; border: none;
                            box-shadow: 0 6px 18px rgba(36,91,112,.25); }}
.st-key-cta_start button:hover {{ background: {COLOURS['brand_dark']}; color: #ffffff; }}
.st-key-cta_browse button {{ background: #ffffff; color: {COLOURS['brand']};
                             border: 2px solid {COLOURS['brand']}; }}
.st-key-cta_browse button:hover {{ background: {COLOURS['brand_tint']}; color: {COLOURS['brand_dark']};
                                   border-color: {COLOURS['brand_dark']}; }}

/* Profile wizard cards: slide in each time the step changes.
   Two identical animations with different names, so the browser replays it every step. */
@keyframes dammSlideA {{ from {{ opacity: 0; transform: translateX(40px); }}
                         to   {{ opacity: 1; transform: none; }} }}
@keyframes dammSlideB {{ from {{ opacity: 0; transform: translateX(40px); }}
                         to   {{ opacity: 1; transform: none; }} }}
[class*="st-key-card_0_"] {{ animation: dammSlideA .45s ease-out; }}
[class*="st-key-card_1_"] {{ animation: dammSlideB .45s ease-out; }}
[class*="st-key-card_"] {{ border-radius: 18px; padding: 8px 6px; box-shadow: 0 10px 30px rgba(18,49,58,.08); }}
@media (prefers-reduced-motion: reduce) {{ [class*="st-key-card_"] {{ animation: none; }} }}

/* Answer options inside the question cards look like tappable cards */
[class*="st-key-opt_"] button {{ justify-content: flex-start; text-align: left; min-height: 52px;
                                 border-radius: 12px; font-size: 1rem; }}
</style>
""")


def piggy_bank(coins: int, previous: int, total: int = 10):
    """
    Piggy bank that fills with gold as questions are answered (one coin per answer).
    The fill animates from the previous level to the new one, and a coin drops in
    when a new answer is added.

    st.html removes inline <svg> for safety, so the picture is sent as an <img> holding the
    SVG as a data URI; the CSS animation inside the SVG still plays.
    """
    def offset(n):  # how far the gold layer is pushed down (100 = empty, 0 = full)
        return 100 * (1 - n / total)

    coin_drop = coins > previous
    full = coins >= total
    status = ("🎉 Your piggy bank is full! Unlock your portfolio below." if full
              else f"🪙 {coins} / {total} coins: answer all {total} questions to unlock your portfolio")
    coin = ('<circle class="coin" cx="101" cy="14" r="9" fill="#f2a600" stroke="#c98500" stroke-width="2"/>'
            if coin_drop else "")
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="170" height="128" viewBox="0 0 200 150">
<style>
@keyframes fill {{ from {{ transform: translateY({offset(previous)}px); }} to {{ transform: translateY({offset(coins)}px); }} }}
@keyframes drop {{ 0% {{ transform: translateY(-20px); opacity: 0; }} 30% {{ opacity: 1; }}
                  100% {{ transform: translateY(28px); opacity: 0; }} }}
.gold {{ transform: translateY({offset(coins)}px); animation: fill .9s ease-out; }}
.coin {{ opacity: 0; animation: drop .8s ease-in; }}
@media (prefers-reduced-motion: reduce) {{ .gold, .coin {{ animation: none; }} }}
</style>
<defs><clipPath id="body"><ellipse cx="100" cy="85" rx="70" ry="50"/></clipPath></defs>
{coin}
<path d="M32 78 q-14 -6 -10 -16 q4 -8 10 0" fill="none" stroke="#e78fa3" stroke-width="3"/>
<rect x="58" y="120" width="14" height="20" rx="4" fill="#f7b6c2" stroke="#e78fa3" stroke-width="2"/>
<rect x="84" y="124" width="14" height="18" rx="4" fill="#f7b6c2" stroke="#e78fa3" stroke-width="2"/>
<rect x="112" y="124" width="14" height="18" rx="4" fill="#f7b6c2" stroke="#e78fa3" stroke-width="2"/>
<rect x="136" y="120" width="14" height="20" rx="4" fill="#f7b6c2" stroke="#e78fa3" stroke-width="2"/>
<ellipse cx="100" cy="85" rx="70" ry="50" fill="#fde2e6"/>
<g clip-path="url(#body)"><rect class="gold" x="28" y="35" width="144" height="100" fill="#f2b600" opacity=".9"/></g>
<ellipse cx="100" cy="85" rx="70" ry="50" fill="none" stroke="#e78fa3" stroke-width="3"/>
<path d="M128 44 L142 22 L152 50 Z" fill="#f7b6c2" stroke="#e78fa3" stroke-width="2"/>
<ellipse cx="168" cy="88" rx="15" ry="12" fill="#f7b6c2" stroke="#e78fa3" stroke-width="2"/>
<circle cx="164" cy="88" r="2.5" fill="#a85066"/><circle cx="172" cy="88" r="2.5" fill="#a85066"/>
<circle cx="146" cy="70" r="4" fill="#333"/>
<rect x="86" y="37" width="30" height="6" rx="3" fill="#8a4b5a"/>
</svg>"""
    src = "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")
    st.html(f"""
<div style="display:flex;align-items:center;gap:18px;justify-content:center;">
  <img src="{src}" width="170" height="128" alt="Piggy bank, {coins} of {total} coins">
  <div style="font-size:1.05rem;max-width:330px;color:{COLOURS['text']};">{status}</div>
</div>
""")


def top_nav(pages: list, current) -> None:
    """
    Navigation bar in two rows so every section is always visible (Streamlit's own top bar
    hides tabs behind "N more" when the window is narrow). The current page is highlighted.
    """
    def nav_button(col, page):
        active = page.url_path == current.url_path
        label = f"{page.icon}  {page.title}"
        if col.button(label, key=f"nav_{page.url_path or 'home'}", width="stretch",
                      type="primary" if active else "tertiary") and not active:
            st.switch_page(page)

    with st.container(key="topnav"):
        widths = [1.5, 0.9, 1.15, 1.05, 1.25, 1.15]
        first = st.columns(widths, vertical_alignment="center")
        first[0].image(str(BASE_DIR / "assets" / "logo.svg"), width=210)
        for col, page in zip(first[1:5], pages[:4]):
            nav_button(col, page)
        with first[5]:
            profile_editor()  # 👤 My profile: view and edit from any page
        second = st.columns(widths, vertical_alignment="center")
        for col, page in zip(second[1:4], pages[4:]):
            nav_button(col, page)
    st.divider()


# Chat avatars (v1.5): simple, professional icons instead of the default robot / face
AVATARS = {"user": ":material/person:", "assistant": ":material/auto_awesome:"}


def scroll_button():
    """
    A round "↓" button fixed at the bottom right. It scrolls to the end of the page, hides when you
    are at the bottom and comes back when you scroll up. Added once; a small script checks the
    scroll position twice a second.
    """
    st.html("""
<script>
(function () {
  if (window.__dammScroll) return;           // only once per browser tab
  window.__dammScroll = true;
  const doc = window.document;
  function scroller() {                       // the element that actually scrolls in Streamlit
    const c = [doc.querySelector('[data-testid="stMain"]'), doc.querySelector('[data-testid="stAppViewContainer"]'),
               doc.scrollingElement];
    return c.find(e => e && e.scrollHeight - e.clientHeight > 5) || doc.scrollingElement;
  }
  const btn = doc.createElement('button');
  btn.id = 'damm-scroll-btn'; btn.className = 'hidden'; btn.type = 'button';
  btn.setAttribute('aria-label', 'Scroll to the bottom of the page'); btn.title = 'Scroll down';
  btn.textContent = '↓';
  btn.addEventListener('click', () => { const s = scroller(); s.scrollTo({top: s.scrollHeight, behavior: 'smooth'}); });
  doc.body.appendChild(btn);
  setInterval(() => {
    const s = scroller();
    const left = s.scrollHeight - s.clientHeight - s.scrollTop;
    btn.classList.toggle('hidden', left < 80);  // hide near the bottom, show again when scrolling up
  }, 500);
})();
</script>
""", unsafe_allow_javascript=True)


PROFILE_WIDGET_KEYS = ("p_name", "p_age", "p_gender", "p_occupation", "p_goal", "p_target", "p_year",
                       "p_start", "p_monthly", "plan_target", "plan_start", "plan_monthly")


def save_profile_changes(changes: dict) -> None:
    """
    Update the profile and make sure nothing shows the old values: widgets that hold a copy of a
    profile value (the profile cards and the target planner) are reset so they read the new value.
    Everything else (sidebar, charts, AI facts, files) reads st.session_state.profile on every run.
    """
    st.session_state.profile = {**(st.session_state.profile or {}), **changes}
    for key in PROFILE_WIDGET_KEYS:
        st.session_state.pop(key, None)


def profile_editor():
    """The "👤 My profile" pop-up in the top bar: view and change the profile from any page (v1.5)."""
    from datetime import date
    from utils.profile_options import GENDERS, GOALS, OCCUPATIONS, index_of

    ss = st.session_state
    profile = ss.profile
    label = f"👤 {profile['name']}" if profile else "👤 My profile"
    with st.popover(label, width="stretch"):
        if not profile:
            st.markdown("You haven't built a profile yet.")
            if st.button("🐷 Build my profile", key="pe_build", type="primary", width="stretch"):
                st.switch_page("views/profile.py")
            return
        with st.form("profile_edit_form", border=False):
            st.markdown("**My profile** · changes apply everywhere straight away")
            name = st.text_input("First name", value=profile.get("name", ""), max_chars=40)
            c1, c2 = st.columns(2)
            age = c1.number_input("Age", 18, 100, int(profile.get("age", 25)))
            gender = c2.selectbox("Gender (optional)", GENDERS, index=index_of(GENDERS, profile.get("gender")))
            occupation = st.selectbox("Occupation", OCCUPATIONS, index=index_of(OCCUPATIONS, profile.get("occupation")))
            goal = st.selectbox("Investing for", GOALS, index=index_of(GOALS, profile.get("goal")))
            this_year = date.today().year
            c3, c4 = st.columns(2)
            target = c3.number_input("Target portfolio value (€)", 100, 10_000_000, step=500,
                                     value=int(profile.get("target_amount", 10_000)))
            year = c4.number_input("Target year", this_year + 1, this_year + 50,
                                   int(profile.get("target_year", this_year + 5)))
            c5, c6 = st.columns(2)
            start = c5.number_input("Starting amount (€)", 0, 10_000_000, step=100,
                                    value=int(profile.get("start_amount", 1_000)))
            monthly = c6.number_input("Every month (€)", 0, 100_000, step=25, value=int(profile.get("monthly", 100)))
            saved = st.form_submit_button("Save changes", type="primary", width="stretch")
        if saved:
            if not name.strip():
                st.error("Please enter a first name.")
            elif target <= start:
                st.error("The target should be bigger than the starting amount.")
            else:
                save_profile_changes({"name": name.strip(), "age": int(age), "gender": gender,
                                      "occupation": occupation, "goal": goal, "target_amount": float(target),
                                      "target_year": int(year), "start_amount": float(start),
                                      "monthly": float(monthly)})
                st.toast("Profile updated everywhere ✅")
                st.rerun()
        if st.button("✏️ Change my questionnaire answers", key="pe_answers", width="stretch"):
            ss.step = 2  # first question card
            st.switch_page("views/profile.py")


def disclaimer():
    st.info(DISCLAIMER, icon="ℹ️")


def sidebar():
    """Profile summary, key status and a button to wipe the session."""
    with st.sidebar:
        st.markdown(f"### 🧭 {APP_NAME}\n*{APP_TAGLINE}*")
        profile, result = st.session_state.profile, st.session_state.result
        if profile:
            st.markdown(f"**Hi {profile['name']} 👋**")
            if result:
                lvl = result["level"]
                st.markdown(f"Risk level: **{lvl} of 5 – {RISK_LEVELS[lvl]['name']}**")
            else:
                st.caption("Questionnaire not finished yet.")
        else:
            st.caption("You're exploring as a guest.")

        st.button("🧭 Take the tour", width="stretch", on_click=restart_tour,
                  help="A 30-second walk through every part of DAMM Hub.")
        st.caption("🔒 Your details stay in this browser tab only and are deleted when you close it.")
        if st.button("Clear my data", width="stretch"):
            clear_my_data()
            st.rerun()

        st.divider()
        st.caption("Service status")
        st.caption(("🟢" if get_gemini_key() else "🔴") + " Gemini AI key")
        st.caption(("🟢" if get_finnhub_key() else "🟠") + " Finnhub news key")


# ----------------------------------------------------------------------------
# Cached loaders (Streamlit re-runs pages often; these avoid repeated downloads)
# ----------------------------------------------------------------------------
@st.cache_data(ttl=6 * 3600, show_spinner="Loading sector price history…")
def cached_returns():
    """Monthly returns of the 9 sector groups (built from the 11 ETFs' prices)."""
    prices, source = cached_prices()
    return group_returns(monthly_returns(prices)), source


@st.cache_data(ttl=6 * 3600, show_spinner="Loading sector prices…")
def cached_prices():
    """Month-end prices (used by the portfolio manager)."""
    return load_prices()


@st.cache_data(ttl=15 * 60, show_spinner="Fetching the latest market news…")
def cached_news(key: str):
    return load_news(key)


@st.cache_data(ttl=5 * 60, show_spinner="Fetching today's sector prices…")
def cached_quotes(key: str):
    return load_quotes(key)
