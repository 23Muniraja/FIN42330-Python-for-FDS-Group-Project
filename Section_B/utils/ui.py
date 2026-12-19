"""
Streamlit helpers shared by every page: session state, styling (CSS), the piggy-bank
progress graphic, the sidebar, the disclaimer and cached data loaders.

Nothing personal is saved to disk: the profile and answers live only in
st.session_state and disappear when the browser tab is closed.
"""

import base64

import streamlit as st

from utils.config import (APP_NAME, APP_TAGLINE, BASE_DIR, COLOURS, DARK_COLOURS, DISCLAIMER, RISK_LEVELS, SURFACE,
                          get_finnhub_key, get_gemini_key)
from utils import preload
from utils.photos import logo_data_uri, logo_icon, photo_data_uri
from utils.portfolio import group_returns, monthly_returns
from utils.tour import restart_tour

SESSION_DEFAULTS = {
    "profile": None,        # dict from the profile cards
    "answers": {},          # questionnaire answers {q1: label, ...}
    "result": None,         # output of questionnaire.score_answers
    "step": 0,              # which card of the profile wizard is showing
    "prev_coins": 0,        # piggy-bank coins last time (for the fill animation)
    "portfolio_chat": [],   # chat about the user's portfolio [{"role", "content"}]
    "chat": [],             # Ask AI chat on the Learn page
    "stock_edits": {},      # {portfolio kind: {ticker: weight the user typed}} (v2 weight editing)
    "stock_swaps": {},      # {portfolio kind: {old ticker: new ticker}} stocks the user replaced (v2)
    "news_note": "",        # last result of "Load news for these stocks" (v2 M6)
    "stock_edit_rev": {},   # {portfolio kind: number}, makes the weight table start fresh after each edit
    "profile_rev": 0,       # bumped whenever the profile changes elsewhere, so the My profile pop-up draws fresh widgets
    "learn_topic": None,    # slug of the Learn topic being read (None = the card grid)
    "learn_read": [],       # slugs of topics opened this visit
    "learn_scores": {},     # slug -> {"score", "total", "picks"} from the "Check yourself" quizzes
}


def init_state():
    for key, value in SESSION_DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = type(value)() if isinstance(value, (dict, list)) else value


MANAGER_STATE = ("loaded_record", "upload_id", "upload_error")   # what the Portfolio manager keeps between runs


def reset_portfolio_manager() -> None:
    """
    The Reset button on the Portfolio manager: forget the portfolio that was loaded (from an uploaded file or the demo),
    any upload error, and so everything the page shows below. The file box and the sliders are given a new key (the
    revision number is part of their key), so they come back empty and at their starting values.
    Meant to be used as the button's on_click, which runs before the page is drawn again.
    """
    for key in MANAGER_STATE:
        st.session_state.pop(key, None)
    st.session_state.manager_rev = st.session_state.get("manager_rev", 0) + 1


def clear_my_data():
    for key in SESSION_DEFAULTS:
        st.session_state.pop(key, None)
    init_state()


# ----------------------------------------------------------------------------
# The logo (v2.1.3): one helper for every place the logo is shown
# ----------------------------------------------------------------------------
LOGO_HEIGHTS = {"header": 48, "sidebar": 36}      # pixels tall, per place; the width follows from the aspect ratio
LOGO_ALT = f"{APP_NAME} logo"


def current_theme() -> str:
    """"dark" or "light": the theme the page is being drawn in. Streamlit reports it (st.context.theme.type) on every
    run, and the theme button in the top bar forces a rerun after a switch, so the logo follows the theme."""
    try:
        return "dark" if st.context.theme.type == "dark" else "light"
    except Exception:                      # an older Streamlit without st.context.theme: use the light logo
        return "light"


def show_logo(location: str = "header") -> None:
    """
    Draw the Pennywise logo for the current theme (the dark logo in dark mode, the light logo in light mode) at the fixed
    height of `location` ("header" 48 px, "sidebar" 36 px), keeping its aspect ratio. Every page gets its logo through
    this one function (the top bar and the sidebar are drawn in utils/ui.py, so every page shows it). If the logo file is
    missing the site name is shown as text instead, so a missing file never breaks a page.
    """
    if location not in LOGO_HEIGHTS:
        raise ValueError(f"Unknown logo location {location!r}; use one of {sorted(LOGO_HEIGHTS)}.")
    height, theme = LOGO_HEIGHTS[location], current_theme()
    logo = logo_data_uri(theme, height)
    if logo is None:
        st.html(f'<div style="font-family:inherit;font-size:{round(height * 0.5)}px;font-weight:800;line-height:{height}px;'
                f'color:{ld("ink")}">{APP_NAME}</div>')
        return
    uri, _aspect = logo
    st.html(f'<img src="{uri}" alt="{LOGO_ALT}" data-logo-theme="{theme}" '
            f'style="display:block;height:{height}px;width:auto;border-radius:8px">')


def page_icon():
    """The tab icon for st.set_page_config: the logo's emblem on the current theme's background, or the old Material
    icon if the logo file can't be read."""
    return logo_icon(current_theme()) or ":material/explore:"


# ----------------------------------------------------------------------------
# Styling
# ----------------------------------------------------------------------------
def ld(key: str) -> str:
    """CSS colour that follows the theme: light-dark(<light value>, <dark value>)."""
    return f"light-dark({COLOURS[key]}, {DARK_COLOURS[key]})"


def photo_card_css(card_prefix: str, link_prefix: str) -> str:
    """CSS for the photo cards used on Home and Learn: flat, 12px corners, 0.5px outline, no shadow.
    `card_prefix` / `link_prefix` are the start of the Streamlit container and link-button keys."""
    return f"""
[class*="st-key-{card_prefix}"] {{
    background: light-dark(#ffffff, #18272b); border: 0.5px solid {ld('card_border')}; border-radius: 12px;
    overflow: hidden; gap: 0; height: 100%;
}}
[class*="st-key-{card_prefix}"] > div {{ width: 100%; }}
[class*="st-key-{link_prefix}"] button {{
    color: {ld('action')}; font-size: 15px; font-weight: 500; padding: 0 18px 18px; min-height: 0;
    justify-content: flex-start; background: transparent; border: none;
}}
[class*="st-key-{link_prefix}"] button, [class*="st-key-{link_prefix}"] button > div {{
    width: 100%; justify-content: flex-start; text-align: left; }}
[class*="st-key-{link_prefix}"] button:hover {{ background: transparent; text-decoration: underline; color: {ld('action')}; }}
"""


def metric_box_css(key: str) -> str:
    """CSS that turns the st.metric tiles inside the container with this key into a highlighted box: a soft blue panel
    holding white tiles with an action-blue edge (light and dark mode). Colour is decoration only; every tile has a label."""
    return f"""
.st-key-{key} {{
    background: {ld('brand_tint')}; border: 0.5px solid {ld('card_border')}; border-radius: 16px; padding: 22px 22px 14px;
}}
.st-key-{key} [data-testid="stMetric"] {{
    background: light-dark(#ffffff, #18272b); border: 0.5px solid {ld('card_border')}; border-left: 5px solid {ld('action')};
    border-radius: 12px; padding: 16px 18px 14px; height: 100%; min-height: 118px;
}}
.st-key-{key} [data-testid="stMetricLabel"] {{ color: {ld('muted')}; font-size: 14px; font-weight: 500; }}
.st-key-{key} [data-testid="stMetricValue"] {{ color: {ld('ink')}; font-size: 30px; font-weight: 600; line-height: 1.2; }}
.st-key-{key} [data-testid="stMetricDelta"] {{ color: {ld('muted')}; font-size: 13px; }}
.st-key-{key} [data-testid="stHorizontalBlock"] {{ margin-bottom: 8px; }}
"""


def photo_card_html(image: str, alt: str, title: str, text: str, note: str = "", height: int = 190,
                    lines: tuple[int, int, int] = (0, 0, 0)) -> str:
    """The picture and words of one photo card. If the photo is missing, a flat block with the title shows.
    `lines` = (title, text, note) lines to reserve, so cards in one row end at the same height."""
    from html import escape
    uri = photo_data_uri(image)
    if uri:
        photo = (f'<img src="{uri}" alt="{escape(alt, quote=True)}" '
                 f'style="display:block;width:100%;height:{height}px;object-fit:cover">')
    else:
        photo = (f'<div role="img" aria-label="{escape(alt, quote=True)}" style="height:{height}px;'
                 f'background:{ld("card_border")};color:{ld("ink")};display:flex;align-items:center;'
                 f'justify-content:center;font-weight:500">{escape(title)}</div>')
    t_min, x_min, n_min = (f"min-height:{round(lines[0] * 24.7)}px;", f"min-height:{round(lines[1] * 21.7)}px;",
                           f"min-height:{round(lines[2] * 18.2)}px;")
    note_html = (f'<p style="margin:8px 0 0;font-size:13px;line-height:1.4;{n_min}color:{ld("eyebrow")}">'
                 f'{escape(note)}</p>' if note else "")
    return f"""
        <div style="font-family:inherit">{photo}
          <div style="padding:16px 18px 6px">
            <h2 style="margin:0 0 6px;{t_min}font-size:19px;line-height:1.3;font-weight:500;color:{ld('ink')};letter-spacing:0">
              {escape(title)}</h2>
            <p style="margin:0;{x_min}font-size:15px;line-height:1.45;color:{ld('muted')}">{escape(text)}</p>{note_html}
          </div>
        </div>"""


def inject_css():
    """
    Site-wide CSS for the photo-led design (v1.10; colours come from utils/config.py).
    Every custom colour uses light-dark(), which the browser resolves from the app's current
    light/dark mode, so custom parts switch at the same moment as Streamlit's own widgets.
    """
    surface = f"light-dark({SURFACE['light']}, {SURFACE['dark']})"
    st.html(f"""
<style>
/* Less empty space above the page content */
[data-testid="stMainBlockContainer"] {{ padding-top: 4.4rem; }}
[data-testid="stHeader"] {{ background: transparent; }}  /* only the menu button stays visible */

/* Two-row navigation bar: rounded pill buttons */
.st-key-topnav button {{ border-radius: 999px; font-weight: 600; min-height: 42px; }}
.st-key-topnav [data-testid="stHorizontalBlock"] {{ gap: .4rem; }}
.st-key-topnav hr {{ margin: .3rem 0; }}

/* Theme switch in the top bar (v1.6) */
#pennywise-theme-btn {{
  width: 100%; min-height: 42px; border-radius: 999px; cursor: pointer; font: inherit; font-weight: 600;
  background: transparent; color: {ld('brand_dark')}; border: 1px solid {ld('axis')};
}}
#pennywise-theme-btn:hover {{ border-color: {ld('brand')}; color: {ld('brand')}; }}
.st-key-theme_sync {{ display: none; }}  /* hidden button the script clicks to redraw charts after a switch */

/* Build my profile: the piggy bank sits centred in the right half and stays in view (v1.6) */
[data-testid="stColumn"]:has(.st-key-piggy_side) {{ align-self: stretch; }}
.st-key-piggy_side {{ position: sticky; top: 22vh; }}

/* Floating scroll buttons: "down" (v1.5) and "up" (v2.1.2). They share one spot: the up button takes the place of the
   down button once you reach the bottom of the page. */
#pennywise-scroll-btn, #pennywise-top-btn {{
  position: fixed; right: 28px; bottom: 28px; z-index: 1000; width: 52px; height: 52px;
  border-radius: 50%; border: none; background: {ld('brand')}; color: {ld('on_brand')}; font-size: 24px;
  cursor: pointer; box-shadow: 0 6px 18px rgba(0,0,0,.3); transition: opacity .25s, transform .25s;
}}
#pennywise-scroll-btn:hover, #pennywise-top-btn:hover {{ filter: brightness(1.1); }}
#pennywise-scroll-btn.hidden, #pennywise-top-btn.hidden {{ opacity: 0; transform: translateY(12px); pointer-events: none; }}
@media (prefers-reduced-motion: reduce) {{ #pennywise-scroll-btn, #pennywise-top-btn {{ transition: none; }} }}

/* Guided tour (v1.6): spotlight around the section being explained, with a speech bubble */
#pennywise-tour-dim {{ position: fixed; left: 0; top: 0; width: 100vw; height: 100vh; z-index: 10001;
  background: rgba(0,0,0,.55); pointer-events: none; }}          /* dims the page; holes are cut with clip-path */
.pennywise-tour-ring {{ position: fixed; z-index: 10001; border-radius: 14px; pointer-events: none;
  box-shadow: 0 0 0 4px {ld('brand')}; transition: all .3s ease; }}
#pennywise-tour-tip {{
  position: fixed; z-index: 10002; width: min(360px, 90vw); padding: 18px 20px 14px; border-radius: 16px;
  background: {surface}; color: {ld('text')}; box-shadow: 0 12px 40px rgba(0,0,0,.35); font-family: inherit;
  transition: top .3s ease, left .3s ease;
}}
#pennywise-tour-tip .count {{ font-size: 12px; color: {ld('text_secondary')}; margin-bottom: 4px; }}
#pennywise-tour-tip h4 {{ margin: 0 0 6px; font-size: 18px; color: {ld('brand_dark')}; }}
#pennywise-tour-tip p {{ margin: 0 0 14px; font-size: 15px; line-height: 1.45; }}
#pennywise-tour-tip .row {{ display: flex; gap: 8px; justify-content: space-between; align-items: center; }}
#pennywise-tour-tip button {{ font: inherit; font-size: 14px; border-radius: 10px; padding: 7px 14px; cursor: pointer;
  border: 1px solid {ld('axis')}; background: transparent; color: {ld('text')}; }}
#pennywise-tour-tip button.primary {{ background: {ld('brand')}; border-color: {ld('brand')}; color: {ld('on_brand')}; font-weight: 700; }}
#pennywise-tour-tip button:disabled {{ opacity: .4; cursor: default; }}

/* Visible keyboard focus: 3px action-blue ring (3:1 against the page) */
button:focus-visible, [role="button"]:focus-visible, a:focus-visible {{ outline: 3px solid {ld('brand')}; outline-offset: 2px; }}

/* Headings in navy ink (light) / near-white (dark) */
h1, h2, h3 {{ color: {ld('brand_dark')}; letter-spacing: -0.02em; }}

/* Bordered containers become soft cards */
[data-testid="stVerticalBlockBorderWrapper"] {{ background: {surface}; border-radius: 12px; }}

/* Profile wizard cards: slide in each time the step changes.
   Two identical animations with different names, so the browser replays it every step. */
@keyframes pennywiseSlideA {{ from {{ opacity: 0; transform: translateX(40px); }}
                         to   {{ opacity: 1; transform: none; }} }}
@keyframes pennywiseSlideB {{ from {{ opacity: 0; transform: translateX(40px); }}
                         to   {{ opacity: 1; transform: none; }} }}
[class*="st-key-card_0_"] {{ animation: pennywiseSlideA .45s ease-out; }}
[class*="st-key-card_1_"] {{ animation: pennywiseSlideB .45s ease-out; }}
[class*="st-key-card_"] {{ border-radius: 12px; padding: 8px 6px; box-shadow: 0 6px 18px rgba(20,33,61,.1); }}
@media (prefers-reduced-motion: reduce) {{ [class*="st-key-card_"], .pennywise-tour-ring, #pennywise-tour-tip {{ animation: none; transition: none; }} }}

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
    status = ("Your piggy bank is full! Unlock your portfolio below." if full
              else f"{coins} / {total} coins: answer all {total} questions to unlock your portfolio")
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
    # Centred: piggy bank on top, the coin count underneath (v1.6)
    st.html(f"""
<div style="display:flex;flex-direction:column;align-items:center;gap:10px;text-align:center;">
  <img src="{src}" width="230" height="173" alt="Piggy bank, {coins} of {total} coins">
  <div style="font-size:1.1rem;font-weight:600;max-width:340px;color:{ld('text')};">{status}</div>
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
        # Row 1: logo, five pages, My profile. Row 2: the other pages (About us last) and the theme button, which
        # sits under My profile (the widths of each row add up to the same, so the last column lines up).
        first = st.columns([1.3, 0.95, 1.2, 1.1, 0.95, 1.4, 1.35], vertical_alignment="center")
        with first[0]:
            show_logo("header")  # the logo matching the theme (see show_logo)
        for col, page in zip(first[1:6], pages[:5]):
            nav_button(col, page)
        with first[6]:
            with st.container(key="nav_me"):
                profile_editor()  # My profile: view and edit from any page
        second = st.columns([1.2, 1.45, 1.2, 1.45, 1.3, 0.15, 1.2], vertical_alignment="center")
        for col, page in zip(second[1:5], pages[5:]):
            nav_button(col, page)
        with second[6]:
            with st.container(key="nav_theme"):
                theme_controls()
    st.divider()


# Chat avatars (v1.5): simple, professional icons instead of the default robot / face
AVATARS = {"user": ":material/person:", "assistant": ":material/auto_awesome:"}


def site_script():
    """
    One small script for the whole site, added once per browser tab (st.html with JavaScript):
      1. the floating ↓ button: scrolls to the bottom, hides there, returns when you scroll up; and the floating ↑
         button, which appears in its place when you reach the bottom and scrolls back to the top;
      2. the light/dark theme button: drives Streamlit's own Light/Dark switch in its ⋮ menu;
      3. after any theme switch, clicks a hidden button so Python reruns and charts redraw in the
         new colours (Streamlit only reports the theme to Python on a rerun);
      4. the guided tour: a spotlight on one or more parts of the page with a speech bubble (started from
         Python by tour_trigger()).
    """
    # Note: no "<" directly before a letter or "/" inside the JavaScript below (written as \\x3c instead):
    # Streamlit's HTML sanitiser deletes a whole <script> whose text looks like it contains HTML tags.
    st.html("""
<script>
(function () {
  if (window.__pennywiseSite) return;
  window.__pennywiseSite = true;
  const doc = window.document;
  const app = () => doc.querySelector('.stApp');
  const isDark = () => app() && getComputedStyle(app()).colorScheme === 'dark';
  function scroller() {
    const c = [doc.querySelector('[data-testid="stMain"]'), doc.querySelector('[data-testid="stAppViewContainer"]'),
               doc.scrollingElement];
    return c.find(e => e && e.scrollHeight - e.clientHeight > 5) || doc.scrollingElement;
  }

  // 1. scroll buttons: ↓ goes to the bottom (and hides there); ↑ appears at the bottom and goes back to the top
  const smooth = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';
  function floatingButton(id, label, title, arrow, target) {
    const b = doc.createElement('button');
    b.id = id; b.className = 'hidden'; b.type = 'button';
    b.setAttribute('aria-label', label); b.title = title; b.textContent = arrow;
    b.addEventListener('click', () => { const s = scroller(); s.scrollTo({top: target(s), behavior: smooth()}); });
    doc.body.appendChild(b);
    return b;
  }
  const btn = floatingButton('pennywise-scroll-btn', 'Scroll to the bottom of the page', 'Scroll down', '↓', s => s.scrollHeight);
  const btnTop = floatingButton('pennywise-top-btn', 'Scroll to the top of the page', 'Scroll up', '↑', s => 0);

  // 2 + 3. theme button and redraw after a switch
  let lastScheme = null;
  function themeLabel() {
    const t = doc.getElementById('pennywise-theme-btn');
    if (t) t.textContent = isDark() ? 'Light mode' : 'Dark mode';
  }
  doc.addEventListener('click', (e) => {
    if (!e.target.closest('#pennywise-theme-btn')) return;
    const want = isDark() ? 'light_mode' : 'dark_mode';      // icon names in Streamlit's menu
    const menuBtn = doc.querySelector('[data-testid="stMainMenu"] button');
    if (!menuBtn) return;
    menuBtn.click();
    setTimeout(() => {
      const icon = [...doc.querySelectorAll('span')].find(el => el.textContent.trim() === want);
      if (icon && icon.parentElement) icon.parentElement.click();
      setTimeout(() => doc.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true})), 150);
    }, 200);
  });

  setInterval(() => {
    const s = scroller();
    const left = s.scrollHeight - s.clientHeight - s.scrollTop;   // pixels still below the window
    btn.classList.toggle('hidden', left < 80);                    // ↓ hides when you reach the bottom
    btnTop.classList.toggle('hidden', !(left < 80 && s.scrollTop > 80));   // ↑ shows there, if there is page above to go back to
    themeLabel();
    const scheme = isDark() ? 'dark' : 'light';
    if (lastScheme && scheme !== lastScheme) {
      const sync = doc.querySelector('.st-key-theme_sync button');
      if (sync) sync.click();                                  // rerun so charts use the new palette
    }
    lastScheme = scheme;
  }, 400);

  // 4. guided tour: one dimmed layer with a hole (and a ring) for each highlighted part of the page
  const tour = {steps: [], i: 0, dim: null, rings: [], tip: null};
  function endTour() {
    tour.dim && tour.dim.remove(); tour.rings.forEach(r => r.remove()); tour.tip && tour.tip.remove();
    tour.dim = tour.tip = null; tour.rings = []; doc.removeEventListener('keydown', onKey);
  }
  function onKey(e) { if (e.key === 'Escape') endTour(); }
  function targetsOf(step) {                                   // the elements of this step that are on this page
    return [].concat(step.target || []).map(s => doc.querySelector(s))
             .filter(el => el && el.getBoundingClientRect().width > 0);
  }
  function holePath(h, rad) {                                  // SVG path of a rounded rectangle
    const x2 = h.x + h.w, y2 = h.y + h.h;
    return `M${h.x + rad} ${h.y}H${x2 - rad}Q${x2} ${h.y} ${x2} ${h.y + rad}V${y2 - rad}Q${x2} ${y2} ${x2 - rad} ${y2}` +
           `H${h.x + rad}Q${h.x} ${y2} ${h.x} ${y2 - rad}V${h.y + rad}Q${h.x} ${h.y} ${h.x + rad} ${h.y}Z`;
  }
  function place() {
    const step = tour.steps[tour.i];
    const tip = tour.tip, vw = window.innerWidth, vh = window.innerHeight;
    tip.querySelector('.count').textContent = `Step ${tour.i + 1} of ${tour.steps.length}`;
    tip.querySelector('h4').textContent = step.title;
    tip.querySelector('p').textContent = step.text;
    tip.querySelector('[data-a="back"]').disabled = tour.i === 0;
    const last = tour.i === tour.steps.length - 1;
    tip.querySelector('[data-a="next"]').textContent = last ? (step.finish || 'Finish') : 'Next →';
    const els = targetsOf(step);
    if (els.length === 1) {
      els[0].scrollIntoView({block: 'center', behavior: 'instant'});
    } else if (els.length > 1) {                               // bring all of them into view if they fit
      const rs = els.map(e => e.getBoundingClientRect());
      const top = Math.min(...rs.map(r => r.top)), bottom = Math.max(...rs.map(r => r.bottom));
      const s = scroller();
      s.scrollBy({top: (bottom - top) < vh - 40 ? (top + bottom) / 2 - vh / 2 : top - 80, behavior: 'instant'});
    }
    const pad = 6;
    const holes = els.map(e => { const r = e.getBoundingClientRect();
      return {x: r.left - pad, y: r.top - pad, w: r.width + 2 * pad, h: r.height + 2 * pad}; });
    tour.rings.forEach(r => r.remove()); tour.rings = [];
    holes.forEach(h => {
      const ring = doc.createElement('div'); ring.className = 'pennywise-tour-ring';
      Object.assign(ring.style, {left: h.x + 'px', top: h.y + 'px', width: h.w + 'px', height: h.h + 'px'});
      doc.body.insertBefore(ring, tour.tip); tour.rings.push(ring);
    });
    tour.dim.style.clipPath = holes.length
      ? `path(evenodd, "M0 0H${vw}V${vh}H0Z ${holes.map(h => holePath(h, 14)).join(' ')}")` : 'none';
    const tw = tip.offsetWidth, th = tip.offsetHeight;
    if (holes.length) {                                        // below or above a target, never on top of one
      const cx = h => Math.min(Math.max(10, h.x + h.w / 2 - tw / 2), vw - tw - 10);
      const spots = [];
      holes.forEach(h => { spots.push({top: h.y + h.h + 14, left: cx(h)}); spots.push({top: h.y - th - 14, left: cx(h)}); });
      const fits = c => c.top >= 10 && c.top + th <= vh - 10 &&
        !holes.some(h => c.left < h.x + h.w && c.left + tw > h.x && c.top < h.y + h.h && c.top + th > h.y);
      const pick = spots.find(fits) || spots[0];
      Object.assign(tip.style, {top: Math.max(10, Math.min(pick.top, vh - th - 10)) + 'px', left: pick.left + 'px'});
    } else {                                                   // no target: centre the bubble
      Object.assign(tip.style, {top: (vh / 2 - th / 2) + 'px', left: (vw / 2 - tw / 2) + 'px'});
    }
  }
  function start(steps) {
    endTour();
    tour.steps = steps; tour.i = 0;
    tour.dim = doc.createElement('div'); tour.dim.id = 'pennywise-tour-dim';
    tour.tip = doc.createElement('div'); tour.tip.id = 'pennywise-tour-tip';
    tour.tip.setAttribute('role', 'dialog'); tour.tip.setAttribute('aria-label', 'Guided tour');
    tour.tip.innerHTML = '\\x3cdiv class="count">\\x3c/div>\\x3ch4>\\x3c/h4>\\x3cp>\\x3c/p>\\x3cdiv class="row">' +
      '\\x3cbutton data-a="skip" type="button">Skip tour\\x3c/button>\\x3cspan style="display:flex;gap:8px">' +
      '\\x3cbutton data-a="back" type="button">← Back\\x3c/button>' +
      '\\x3cbutton data-a="next" class="primary" type="button">Next →\\x3c/button>\\x3c/span>\\x3c/div>';
    tour.tip.addEventListener('click', (e) => {
      const a = e.target.closest('button') && e.target.closest('button').dataset.a;
      if (a === 'skip') endTour();
      if (a === 'back' && tour.i > 0) { tour.i--; place(); }
      if (a === 'next') {
        if (tour.i < tour.steps.length - 1) { tour.i++; place(); }
        else {
          const go = tour.steps[tour.i].go && doc.querySelector(tour.steps[tour.i].go);
          endTour(); if (go) go.click();
        }
      }
    });
    doc.body.appendChild(tour.dim); doc.body.appendChild(tour.tip);
    doc.addEventListener('keydown', onKey);
    place();
  }
  window.addEventListener('resize', () => tour.tip && place());
  window.pennywiseTour = {start: start, end: endTour};
})();
</script>
""", unsafe_allow_javascript=True)


def theme_controls():
    """The visible light/dark button (its click is handled by site_script) and the hidden redraw button."""
    st.html('<button id="pennywise-theme-btn" type="button" aria-label="Switch between light and dark mode">'
            'Dark mode</button>')
    st.button("sync theme", key="theme_sync")  # hidden by CSS; clicked by the script after a switch


PROFILE_WIDGET_KEYS = ("p_name", "p_age", "p_gender", "p_occupation", "p_goal", "p_target", "p_year",
                       "p_start", "p_sip", "p_freq", "p_sipamt",
                       "plan_target", "plan_start", "plan_sipamt")


def reset_editor_widgets() -> None:
    """Make the "My profile" pop-up draw brand-new widgets, so it shows the current profile and never an old
    value kept by the browser (call after the profile changes anywhere else: profile cards or target planner).
    The pop-up's widget keys start with editor_prefix(), which changes each time."""
    st.session_state.profile_rev = st.session_state.get("profile_rev", 0) + 1


def editor_prefix() -> str:
    return f"pe{st.session_state.get('profile_rev', 0)}_"


def goal_inputs(prefix: str, saved: dict) -> None:
    """
    The goal questions, the same for the profile card ("p_") and the My profile pop-up (editor_prefix()):
    goal; target value and year only for goals that have a target; then the starting amount, the
    regular plan (SIP) yes/no, and (only for Yes) how often and how much. Not in a form, so the
    questions below the goal change as soon as the goal changes.
    """
    from datetime import date
    from utils.profile_options import (GOALS, SIP_FREQUENCIES, current_goal, goal_has_target, index_of,
                                       sip_settings)
    this_year = date.today().year
    goal = st.selectbox("What are you investing for?", GOALS, index=index_of(GOALS, current_goal(saved)),
                        key=f"{prefix}goal",
                        help="Your reason for investing. It helps the AI make its explanation relevant to you.")
    if goal_has_target(goal):
        c1, c2 = st.columns(2)
        c1.number_input("Target portfolio value (€)", min_value=100, max_value=10_000_000, step=500,
                        value=int(saved.get("target_amount") or 10_000), key=f"{prefix}target",
                        help="The amount you'd like your portfolio to reach. We'll estimate how long it might take.")
        c2.number_input("Target year", min_value=this_year + 1, max_value=this_year + 50,
                        value=int(saved.get("target_year") or this_year + 5), key=f"{prefix}year",
                        help="When you'd like to reach the target. We'll show the chance of getting there by then.")
    else:
        st.caption("This goal has no target amount, so there is no target planner for it. "
                   "Pick House or rent deposit, Further education or Retirement if you want one.")
    plan = sip_settings(saved)
    if "sip" not in saved and "monthly" not in saved:      # a new profile: SIP is Yes unless the person says No
        plan = {"sip": True, "frequency": "Monthly", "amount": 100.0}
    st.number_input("How much could you invest to start? (€)", min_value=0, max_value=10_000_000, step=100,
                    value=int(saved.get("start_amount", 1_000)), key=f"{prefix}start",
                    help="A one-off amount you could put in today. It can be €0.")
    sip = st.radio("Would you like to follow a systematic investment plan (SIP)?", ["Yes", "No"], horizontal=True,
                   index=0 if plan["sip"] else 1, key=f"{prefix}sip",
                   help="A SIP means adding a fixed amount on a regular schedule, whatever the market is doing.")
    if sip == "Yes":
        c3, c4 = st.columns(2)
        c3.radio("How often?", SIP_FREQUENCIES, horizontal=True, index=index_of(SIP_FREQUENCIES, plan["frequency"]),
                 key=f"{prefix}freq")
        c4.number_input("How much each time? (€)", min_value=0, max_value=1_000_000, step=25,
                        value=int(plan["amount"] or 100), key=f"{prefix}sipamt",
                        help="Only include money you won't need for bills.")


def read_goal_inputs(prefix: str):
    """(fields, error) from the goal widgets drawn by goal_inputs; fields is the goal part of a profile."""
    from utils.profile_options import goal_error, goal_fields, goal_has_target
    ss = st.session_state
    goal = ss[f"{prefix}goal"]
    has_target = goal_has_target(goal)
    target = float(ss[f"{prefix}target"]) if has_target else None
    start = float(ss[f"{prefix}start"])
    error = goal_error(goal, start, target)
    sip = ss[f"{prefix}sip"] == "Yes"
    fields = goal_fields(goal, start, sip, ss.get(f"{prefix}freq", "Monthly"), ss.get(f"{prefix}sipamt", 0),
                         target, ss[f"{prefix}year"] if has_target else None)
    return fields, error


def save_profile_changes(changes: dict) -> None:
    """
    Update the profile and make sure nothing shows the old values: widgets that hold a copy of a
    profile value (the profile cards and the target planner) are reset so they read the new value.
    Everything else (sidebar, charts, AI facts, files) reads st.session_state.profile on every run.
    """
    from utils.profile_options import merge_goal
    old = st.session_state.profile or {}
    reset_editor_widgets()
    if "goal" in changes:                      # new goal fields replace the old ones (no stale target or SIP)
        st.session_state.profile = merge_goal(old, changes)
    else:
        st.session_state.profile = {**old, **changes}
    for key in PROFILE_WIDGET_KEYS:
        st.session_state.pop(key, None)


def profile_editor():
    """The "My profile" pop-up in the top bar: view and change the profile from any page (v1.5)."""
    from utils.profile_options import GENDERS, OCCUPATIONS, index_of

    ss = st.session_state
    profile = ss.profile
    label = f":material/person: {profile['name']}" if profile else ":material/person: My profile"
    with st.popover(label, width="stretch"):
        if not profile:
            st.markdown("You haven't built a profile yet.")
            if st.button(":material/savings: Build my profile", key="pe_build", type="primary", width="stretch"):
                st.switch_page("views/profile.py")
            return
        pre = editor_prefix()
        st.markdown("**My profile** · changes apply everywhere straight away")
        name = st.text_input("First name", value=profile.get("name", ""), max_chars=40, key=f"{pre}name")
        c1, c2 = st.columns(2)
        age = c1.number_input("Age", 18, 100, int(profile.get("age", 25)), key=f"{pre}age")
        gender = c2.selectbox("Gender (optional)", GENDERS, index=index_of(GENDERS, profile.get("gender")),
                              key=f"{pre}gender")
        occupation = st.selectbox("Occupation", OCCUPATIONS, index=index_of(OCCUPATIONS, profile.get("occupation")),
                                  key=f"{pre}occupation")
        goal_inputs(pre, profile)
        if st.button("Save changes", type="primary", width="stretch", key=f"{pre}save"):
            fields, error = read_goal_inputs(pre)
            if not name.strip():
                st.error("Please enter a first name.")
            elif error:
                st.error(error)
            else:
                save_profile_changes({"name": name.strip(), "age": int(age), "gender": gender,
                                      "occupation": occupation, **fields})
                st.toast("Profile updated everywhere", icon=":material/check_circle:")
                st.rerun()
        if st.button(":material/edit: Change my questionnaire answers", key="pe_answers", width="stretch"):
            ss.step = 2  # first question card
            st.switch_page("views/profile.py")


def disclaimer():
    st.info(DISCLAIMER, icon=":material/info:")


def sidebar():
    """Profile summary, key status and a button to wipe the session."""
    with st.sidebar:
        show_logo("sidebar")
        st.markdown(f"*{APP_TAGLINE}*")
        profile, result = st.session_state.profile, st.session_state.result
        if profile:
            st.markdown(f"**Hi {profile['name']}**")
            if result:
                lvl = result["level"]
                st.markdown(f"Risk level: **{lvl} of 5 – {RISK_LEVELS[lvl]['name']}**")
            else:
                st.caption("Questionnaire not finished yet.")
        else:
            st.caption("You're exploring as a guest.")

        st.button(":material/explore: Take the tour", width="stretch", on_click=restart_tour,
                  help="A 30-second walk through every part of Pennywise.")
        st.caption(":material/lock: Your details stay in this browser tab only and are deleted when you close it.")
        if st.button("Clear my data", width="stretch"):
            clear_my_data()
            st.rerun()

        st.divider()
        st.caption("Service status")
        st.caption(("✔ Gemini AI key found" if get_gemini_key() else "✖ Gemini AI key missing"))
        st.caption(("✔ Finnhub news key found" if get_finnhub_key() else "✖ Finnhub news key missing"))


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
    return preload.prices()


@st.cache_resource(ttl=6 * 3600, show_spinner="Loading stock data (the first time takes about half a minute)…")
def cached_stock_bundle():
    """Stock scores, picks, prices and SOFR (see utils/stockscore.py). Shared by every visitor; not copied on each run."""
    return preload.stocks()


@st.cache_data(ttl=15 * 60, show_spinner="Fetching the latest market news…")
def cached_news(key: str):
    return preload.news(key)      # shared with the background preload (utils/preload.py)


@st.cache_data(ttl=5 * 60, show_spinner="Fetching today's sector prices…")
def cached_quotes(key: str):
    return preload.quotes(key)
