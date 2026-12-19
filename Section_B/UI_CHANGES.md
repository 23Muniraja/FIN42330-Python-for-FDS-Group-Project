# Pennywise: UI guide and change record

**Part A** is a guide for changing the whole look later: what the current design is, where each piece lives, what to keep in mind, the options, and how to ask Claude to do it. **Part B** is the record of the v1.7 change (old value against new value).

Design rules in words: `DESIGN.md` ("The Patient Tutor"). Guide added 2026-12-18; Part B written 2026-12-17 (previous version v1.6, "Calm Clarity" option C).

---

# Part A: Redesign guide

## A1. The UI in six layers (change the lowest layer that does the job)

| # | Layer | Where | What it controls |
|---|---|---|---|
| 1 | Streamlit theme | `.streamlit/config.toml` | Font, corner radius, page / card / text / link / border / primary colours, for light and dark. Also colours Streamlit's own widgets and message boxes. |
| 2 | Colour tokens | `utils/config.py`: `COLOURS`, `DARK_COLOURS`, `SURFACE` | Every custom colour (brand, text, borders, chart roles, gain / loss, warning). One name per role. |
| 3 | Site CSS | `utils/ui.py`, `inject_css()` (about lines 50-142) | Nav pills, soft cards, big buttons, answer options, wizard slide animation, focus outline, scroll button, tour bubble, theme button. |
| 4 | Page HTML | `views/home.py` (inline HTML and CSS), other `views/*.py` (Streamlit widgets only) | Home hero, checklist card, diagonal panel, tick circles. All other pages use plain Streamlit widgets, so layers 1-3 style them. |
| 5 | Charts | `utils/charts.py`: `C()`, `_alt_style()`, `style_scale()`, `label_colour()` | Altair and Matplotlib colours, label colours, font sizes. Reads layer 2. |
| 6 | Hand-made pieces | `assets/logo.svg`, `assets/logo_dark.svg`; piggy bank SVG in `ui.py` `piggy_bank()` (about lines 145-195); tour, scroll button and theme switch JavaScript in `ui.py` `site_script()` (about lines 233-360); tour text in `utils/tour.py` | Logo, piggy bank, guided tour, floating button. Colours here are partly typed in, not read from layer 2. |

Icons are a separate small layer: `st.Page(icon=":material/...:")` in `app.py`, and `:material/name:` in button, title and heading text across `views/` and `utils/ui.py`.

## A2. The current design in one table

| Topic | Current value |
|---|---|
| Character | Calm, plain-English tutor; data pages let charts lead; one primary action per screen |
| Font | Plus Jakarta Sans 400-800 (loaded from Google Fonts in `config.toml`; needs internet) |
| Brand | Harbour Teal `#245b70` (dark: Lit Harbour `#5fb3c9`); the only brand colour |
| Page / card | Mist `#f4f7f7` / Foam `#ffffff` (dark: Night Harbour `#0f1a1d` / Deep Channel `#18272b`) |
| Text | Deep Fjord `#12313a`; muted Driftwood `#4f6b74` (dark: `#e6f0f2`, `#9fb6bc`) |
| Chart roles | Defensive `#0072B2`, Cyclical `#D55E00`, Cash `#009E73` (dark: `#56B4E9`, `#E69F00`, `#009E73`) |
| Gain / loss | Blue vs vermilion with ▲ / ▼; never red vs green |
| Corners | Streamlit "medium"; nav pills 999px; cards 18px (Home card 22px); big buttons 14px; answer options 12px |
| Shadows | Soft, only on things that float (cards being answered, primary button); tour bubble and scroll button are heavier |
| Motion | Wizard cards slide in (.45s), tour spotlight moves (.3s), piggy bank fills (.9s); all off under reduced motion |
| Navigation | Logo plus two rows of pill buttons above a divider; profile pop-up and theme button in the same grid; sidebar for profile summary |
| Icons | Streamlit Material icons; no emoji (a test enforces this) |
| Accessibility targets | Text 4.5:1, chart marks / borders / focus 3:1, keyboard focus outline, reduced motion |

## A3. "I want to change X": where to do it

| Change | Edit | Also check |
|---|---|---|
| Brand colour or whole palette | `utils/config.py` (both dicts), `.streamlit/config.toml` (both modes) | Logo SVGs (`#245b70` typed in), piggy bank SVG colours, `views/home.py` (the `rgba` shadow), tests in `tests/test_logic.py` (contrast) |
| Chart colours only | `COLOURS` / `DARK_COLOURS`: `Defensive`, `Cyclical`, `Cash`, `positive`, `negative`, `neutral`, `band`, `grid`, `axis` | `label_colour()` in `charts.py` (text colour on each bar segment) |
| Font | `font =` line in `.streamlit/config.toml`; `font-family` in both logo SVGs; `textLength` in `logo.svg` (keeps "Pennywise" clear of the BETA badge) | Heading sizes in `home.py` (54px, 20px, 18px, 15px, 13px) |
| Corner radius | `baseRadius` in `config.toml`; px values in `inject_css()` (999px, 18px, 14px, 12px) and `home.py` (22px) | Tour spotlight (14px) and bubble (16px) |
| Spacing and page width | `inject_css()` (top padding 4.4rem, nav gap .4rem); `home.py` max widths (900px, 640px, 720px); `st.columns` ratios in `views/` | Narrow-window check |
| Navigation layout | `top_nav()` in `ui.py` and the `pages` list in `app.py` (could become Streamlit's sidebar nav or its top nav) | Tour targets `.st-key-nav_*` and `.st-key-topnav`; nav CSS keys `topnav`, `nav_me`, `nav_theme` |
| Buttons | `.st-key-cta_*` and `.st-key-topnav button` rules in `inject_css()`; `type="primary"` / `"secondary"` / `"tertiary"` in `views/` | Dark-mode text colour (`on_brand`) |
| Cards | `[data-testid="stVerticalBlockBorderWrapper"]` and `[class*="st-key-card_"]` rules in `inject_css()` | Home card in `home.py` |
| Home page look | `views/home.py` only (hero text, checklist card, diagonal panel, two buttons) | Copy lives here too |
| Logo | `assets/logo.svg` and `assets/logo_dark.svg` (picked in `top_nav()`) | Keep a light and a dark version |
| Piggy bank | `piggy_bank()` in `ui.py` (SVG as a data URI; pink and gold are typed in) | Keep it optional and calm (see `DESIGN.md`); animation off under reduced motion |
| Icons | `app.py` for page icons; search `:material/` for the rest | Names must be valid Material Symbols; a wrong name shows as text |
| Guided tour look | `#pennywise-tour-*` CSS in `inject_css()`; behaviour in `site_script()`; wording in `utils/tour.py` | See the JavaScript rules in A4 |
| Dark mode behaviour | Colours in `DARK_COLOURS`; `[theme.dark]` in `config.toml` | Theme button logic in `site_script()` and the hidden `theme_sync` button |
| Message boxes (`st.error`, `st.warning`, `st.success`) | Only through the Streamlit theme (`config.toml`); no custom CSS today | Look at them in both modes |
| Page order, names, new page | `pages` list in `app.py`, new file in `views/`, `top_nav()` row split, `tour.py` steps | Navigation widths list in `top_nav()` |

## A4. What to keep in mind (rules that break things if ignored)

1. **Both modes, always.** Custom CSS colours go through `ld('name')`, which writes `light-dark(light, dark)`. A colour added to `COLOURS` needs a matching entry in `DARK_COLOURS` (or it inherits the light one by accident).
2. **JavaScript in `st.html`.** Never write `<` followed by a letter or `/` inside a JavaScript string (use `\x3c`). Streamlit's cleaner deletes the whole script otherwise, with no error (this happened in v1.6).
3. **Inline SVG is removed by `st.html`.** Pictures must be `<img>` with an SVG data URI (as the piggy bank does) or plain HTML shapes (as the Home ticks do).
4. **Charts need `theme=None`** (our own styling only), and are redrawn after a theme switch through the hidden `theme_sync` button. Do not remove that button or its CSS.
5. **Widget keys are used as selectors.** CSS and the tour find elements by `.st-key-...`: `topnav`, `nav_<page>`, `nav_me`, `nav_theme`, `theme_sync`, `piggy_side`, `home_card_*` (Home cards; the tour's last step uses `home_card_profile`), `card_0_*` / `card_1_*`, `opt_*`. Renaming a key means updating the CSS, `site_script()` and `utils/tour.py` together.
6. **Streamlit version.** The theme needs Streamlit 1.68 or newer (`requirements.txt`). A redesign that uses newer theme options must raise that number.
7. **Contrast tests.** `tests/test_logic.py` measures text (4.5:1), chart marks and borders (3:1) and bar labels (4.5:1) in both modes. A new palette must pass them, or the tests need a reasoned change.
8. **No emoji test.** The test `test_no_emoji_left_in_the_app_code` fails if an emoji is added. Use Material icons or plain text marks.
9. **Typed-in colours** exist outside the tokens: logo SVGs, piggy bank SVG, `rgba(...)` shadows in `ui.py` and `home.py`, and `#0f1a1d` / `#ffffff` in `label_colour()`. Search for `#` and `rgba` after any palette change.
10. **Do not change meaning with colour alone.** Keep labels, ▲ / ▼ and ★ so the site stays readable for colour-blind users.
11. **Tone.** Keep the educational framing and the disclaimer visible. `DESIGN.md` lists what the site must not look like (trading terminal, hype site, childish game, bank brochure).
12. **Restart the server** after every UI update, and look at every changed page in light and dark mode. The automated tests do not show how a page looks.
13. **Keep records** (see `section-b-decisions.md` §0): `APP_VERSION`, `CHANGELOG.md`, `UPDATES`, decision rows, this file, and `DESIGN.md`.

## A5. Options for a redesign

| Option | What changes | Files | Effort | Risk | Good when |
|---|---|---|---|---|---|
| 1. New colours only | Palette and chart hues; layout and shapes stay | `utils/config.py`, `.streamlit/config.toml`, both logos, piggy bank colours | Small | Low: tests measure contrast | You want a different mood quickly |
| 2. New type and shape | Font, radius, sizes, spacing, shadows | `config.toml`, `inject_css()`, `home.py`, logos | Small to medium | Low to medium: logo spacing, line lengths | The site feels too soft or too plain |
| 3. New layout | Navigation (for example Streamlit's own nav or a sidebar), Home structure, page widths | `app.py`, `top_nav()`, `home.py`, `tour.py` | Medium | Medium: tour targets and nav CSS keys | The two-row bar feels heavy, or more pages are added |
| 4. New design world | Options 1 to 3 together plus a new written direction | All of layers 1-6, then `DESIGN.md` | Large | Higher: needs a full light / dark click-through | A different audience or brand is chosen |
| 5. Streamlit-only (least custom CSS) | Remove most of `inject_css()` and rely on the Streamlit theme | `ui.py`, `config.toml` | Medium | Medium: loses pill nav, card look, animations | You want the least code to maintain |

Earlier directions (from the v1.2 round, `section-b-decisions.md` D26): A dark professional, B warm editorial, C calm and light (current). The mockup pictures are not stored in the repository, so a new direction needs new mockups.

**Recommendation:** pick Option 1 or 2 for a quick refresh; for anything bigger, first write the new direction in `DESIGN.md` (colours, type, shapes, anti-references), then build.

## A6. How to ask Claude to change the UI

Give Claude: the option (A5), the new direction in a few lines (mood, 3 to 5 colours or "suggest some", font if any, anything it must not look like), and "update the records and don't commit". Example:

```text
Redesign the Pennywise UI using Option 1 (new colours only). Mood: warm and confident, not playful.
Primary colour: deep green. Keep the chart colours colour-blind safe and keep light and dark mode.
Read UI_CHANGES.md Part A and DESIGN.md first. Update the records and list the files you changed.
Do not commit.
```

What Claude should do each time (the same steps as the log):
1. Read `section-b-decisions.md` (§0), `DESIGN.md`, this guide, and the code it will change.
2. Offer 2 to 3 options with a recommendation if anything is unclear, then wait.
3. Change the lowest layer that does the job (A1), including typed-in colours (A4, rule 9).
4. Run `python -m pytest tests -q`; fix or justify any contrast-test change.
5. Say which pages to click through in light and dark mode, and remind you to restart the server.
6. Update the records: `APP_VERSION`, `CHANGELOG.md`, `UPDATES` in `utils/reviews.py`, `section-b-decisions.md` (decision rows, "Where AI fell short", version history, tests, manual checks), `DESIGN.md`, and a new Part B in this file.
7. List the files updated and leave them uncommitted.

**Checks for you after any redesign**
- [ ] Every page in light and dark mode: nothing dark-on-dark or white-on-white.
- [ ] Charts: roles are clear without colour (labels, ▲ / ▼), and bar labels are readable.
- [ ] Nav, Tab-key focus outline, Home buttons, answer options, piggy bank, guided tour.
- [ ] An error box and a warning box (Streamlit's own colours).
- [ ] A narrow window (about phone width).
- [ ] `python -m pytest tests -q` passes.

---

# Part B: Change record (v1.7)

This round updated the colour palette, the icons and a few accessibility details. Layout, fonts, page structure and behaviour are unchanged.

## B1. Colour palette (`utils/config.py`)

### Chart roles and gain / loss

| Role | Previous (light / dark) | Current (light / dark) |
|---|---|---|
| Defensive | `#257de0` / `#4d96ec` | Deep Water Blue `#0072B2` / Sky Water `#56B4E9` |
| Cyclical | `#f47230` / `#f58a4e` | Buoy Vermilion `#D55E00` / Lantern Orange `#E69F00` |
| Cash | `#00b894` / `#1fc9a5` | Tide Pool `#009E73` / Tide Pool `#009E73` |
| Positive (sentiment, gains) | `#257de0` / `#4d96ec` (blue) | `#0072B2` / `#56B4E9` (blue, with ▲) |
| Negative (sentiment, losses) | `#ec4647` / `#f06566` (red) | `#D55E00` / `#E69F00` (vermilion / orange, with ▼) |
| Neutral | `#c2c2c2` / `#7d8b90` | Reef Line `#6f8a92` / Night Reef `#5f7f88` |
| Range band | `#9cc5f2` / `#2f5578` | `#b3d4e8` / `#1f4a66` |

### Text, borders and surfaces

| Role | Previous (light / dark) | Current (light / dark) |
|---|---|---|
| Body text | `#191919` / `#e6f0f2` | Deep Fjord `#12313a` / Moonlit Foam `#e6f0f2` |
| Muted text | `#666666` / `#a9c0c6` | Driftwood `#4f6b74` / Pale Driftwood `#9fb6bc` |
| Axis and borders | `#c2c2c2` / `#4a5d63` | Reef Line `#6f8a92` / Night Reef `#5f7f88` |
| Grid lines | `#e7e7e7` / `#26363b` | `#dbe6e8` / `#26363b` |
| Brand tint (selected, panels) | `#d5e9ec` / `#14262b` | Sea-Glass Tint `#d5e9ec` / Deep Sea-Glass `#1f3d45` |
| Tick circles on Home | green `#3f9a6e` / `#3fb07c` | Harbour Teal `#245b70` / Lit Harbour `#5fb3c9` |
| Text on teal buttons | card surface colour (white / `#18272b`) | `on_brand`: `#ffffff` / `#0f1a1d` |
| Warning / error text (new) | not defined | Rust Buoy `#9c3d1a` / Sunset Buoy `#f0a37a` |

Unchanged: Harbour Teal `#245b70` / Lit Harbour `#5fb3c9` (brand), Deep Fjord `#12313a` (headings), card surfaces `#ffffff` / `#18272b`.

## B2. Streamlit theme (`.streamlit/config.toml`)

- Added `linkColor` (light `#245b70`, dark `#5fb3c9`).
- Added `borderColor` (light `#6f8a92`, dark `#5f7f88`) so control borders meet 3:1.
- Font, radius, primary, background, secondary background and text colours are unchanged.

## B3. Charts (`utils/charts.py`)

| Item | Previous | Current |
|---|---|---|
| Bar labels (style split, risk-level comparison) | white in light mode, `#0f1a1d` in dark mode, for every segment | Per segment so each label keeps 4.5:1: white on Defensive, near-black on Cyclical and Cash; near-black on all dark-mode segments |
| Sentiment chart row labels | sector name only | ▲ / ▼ / – before the sector name, so mood does not rely on colour alone |
| Sentiment chart colours | blue / grey / red | blue / grey / vermilion (dark: blue / grey / orange) |
| Palette and axes | read from the old palette | read from the new palette through `C()`; no other chart code changed |

## B4. Interface (`utils/ui.py`, `views/home.py`, `views/portfolio.py`)

| Item | Previous | Current |
|---|---|---|
| Keyboard focus | browser default | 3px Harbour Teal ring, 2px offset, on buttons, role=button and links |
| Primary CTA, scroll button, tour "Next" text | `{surface}` colour | `on_brand` colour (`#0f1a1d` on Lit Harbour in dark mode) |
| Sidebar key status | 🟢 / 🔴 / 🟠 dots | "✔ Gemini AI key found" / "✖ Gemini AI key missing" (same for Finnhub) |
| Missing-key note on My portfolio | "🔴 No Gemini key found…" | "✖ No Gemini key found…" |
| Home tick circles | green fill, white ✓ | teal fill, `on_brand` ✓ |

## B5. Icons (emoji replaced by Material icons)

Emoji are replaced by Streamlit's built-in Material icons (`:material/name:`), which follow the text colour in light and dark mode and keep the calm, non-playful tone in `DESIGN.md`. Confetti-style emoji (🎉, 🙌, 👋, 👇) are removed rather than replaced.

| Where | Previous | Current |
|---|---|---|
| Browser tab | 🧭 | `explore` |
| Nav and page titles | 🏠 Home, 🐷 Build my profile, 📊 My portfolio, 🧰 Portfolio manager, 📰 Market Sentiment, 📚 Learn & Ask AI, ⭐ Reviews & updates | `home`, `savings`, `bar_chart`, `tune`, `newspaper`, `menu_book`, `star` |
| My portfolio headings | 🧩 Why this mix, ⚖️ Compare, 🎯 Target, 💾 Keep, 🤖 Explain, 📖 Detailed reasons | `lightbulb`, `balance`, `flag`, `save`, `auto_awesome`, `menu_book` |
| Other headings and expanders | 🔁 Keeping it on track, 📈 5-day trend, 🎯 Your goal, 🔒 / 🤔 Home expanders | `autorenew`, `trending_up`, `flag`, `lock`, `help` |
| Buttons | 🔄 Refresh, ⬇️ downloads, 🔓 Unlock, ✏️ Change answers, 🧭 Take the tour | `refresh`, `download`, `lock_open`, `edit`, `explore` |
| Profile menu, sidebar | 👤 My profile, 🧭 title, 🔒 privacy note, 👋 greeting | `person`, `explore`, `lock`, greeting without emoji |
| Messages | ℹ️ disclaimer, ✅ toast and selected answer, ⚖️ advice note, 🛡️ warning | `info`, `check_circle`, `balance`, `shield` |
| Reviews | 👍 liked, 🔧 improve | `thumb_up`, `build` |
| Learn tabs | 📖 Investing basics, 💬 Ask AI | `menu_book`, `chat` |
| Market Sentiment trend | 📈 / 📉 / ➖ / 🕒 | ▲ / ▼ / – / · (matches the gain / loss glyphs) |
| Guided tour titles and button | emoji in every title and in "🐷 Build my profile" | plain text (the tour is drawn by JavaScript, which cannot show Material icons) |
| Theme button | 🌙 Dark mode / ☀️ Light mode | "Dark mode" / "Light mode" (text only) |
| Piggy-bank status line | 🎉 / 🪙 | plain text |

Kept as text marks: ✓ (tick circles), ✔ / ✖ (key status), ★ / ☆ (ratings). The piggy-bank illustration is unchanged.

## B6. Not changed

- Layout, navigation, page content and the piggy bank (pink and gold are illustration colours). Copy changed only where an emoji was removed.
- Guided-tour bubble shadow (`0 12px 40px`, 35% black) and the scroll-button shadow are still heavier than the "soft, only when floating" rule in `DESIGN.md`.
- Streamlit's own `st.error`, `st.warning` and `st.success` boxes keep Streamlit's built-in colours.
- Contrast is now measured by tests (text at least 4.5:1, chart marks and borders at least 3:1, bar labels at least 4.58:1). The changes have not yet been viewed in a browser.

## B7. Verification

- `python -m py_compile` on `app.py`, `utils/` and `views/`: passes.
- `pytest tests`: 32 passed (4 new look-and-feel tests).
- Sentiment chart builds in light and dark mode.
- All seven pages render headlessly with Streamlit `AppTest` and raise no exceptions (not viewed in a browser).

---

# Part C: Redesign plan, option 2 (photo-led cards, 18 Dec 2026)

Status: **Home built in v1.8; the palette applied to the whole site in v1.10 (18 Dec 2026): layers 1, 2, 3 and 6 (logos). Layer 4 (page HTML) is only `home.py`; the other pages use plain Streamlit widgets so they follow the theme.** The "Not built" list below is out of date: only the nav pill shape and a full browser look at every page remain. Built: hero and three photo cards: profile, Market Sentiment, Ask AI (`views/home.py`; no separate Start button; `cta_start` and `cta_browse` no longer exist on Home, though `ui.py` still has their old CSS), tokens `ink`, `action`, `on_action`, `muted`, `eyebrow`, `card_border` in `utils/config.py`, `utils/photos.py`, `HOME_CARDS` in `utils/education.py`. Not built: global theme in `config.toml`, nav pills, logos, other pages (so Home uses the new blue and the nav still uses teal). Checked in a browser in light and dark mode. Design rules and tokens are in `DESIGN.md` ("Direction under consideration"). Sample: `design_samples/option2_photo_cards.html`, with photos in `assets/images/`.

## C1. Which layers change (A1 order, lowest first)

| Layer | Change |
|---|---|
| 1. Streamlit theme (`.streamlit/config.toml`) | New primary colour (`#2f6db5` light), new text colour (ink `#14213d`), card background white, link colour matching the primary, border colour `#d6dde0`. Keep the medium radius. Both modes. |
| 2. Colour tokens (`utils/config.py`) | Add ink, action blue, muted text and eyebrow colours to `COLOURS` and `DARK_COLOURS`. Chart colours stay on the Okabe-Ito roles unless the group asks otherwise. |
| 3. Site CSS (`inject_css()` in `utils/ui.py`) | Card rules (12px radius, 0.5px border, no shadow, photo area 190px), primary button rules (10px radius), nav pill colours to the new tokens, focus ring colour. Remove the old `.st-key-cta_*` teal values. |
| 4. Page HTML (`views/home.py`) | Replace the checklist card with the hero (40px headline, 18px lede) and three photo cards: `card_profile.png`, `card_marketsentiment.png`, `card_ask.png`, each with a title, one line and a "Get started" link. Update alt text. |
| 5. Charts (`utils/charts.py`) | No change planned. Check that the chart palette still reads on white and on the new dark background. |
| 6. Hand-made pieces | Logo SVGs (`assets/logo.svg`, `assets/logo_dark.svg`): recolour the wordmark to the new ink and blue. Piggy bank: keep the pink and gold (illustration colours) unless the group asks otherwise. |

## C2. Files to change when building

- `utils/config.py`: new tokens (both dicts).
- `.streamlit/config.toml`: both modes.
- `utils/ui.py`: `inject_css()`, `top_nav()` colours, logo choice.
- `views/home.py`: hero and cards.
- `assets/logo.svg`, `assets/logo_dark.svg`: recolour.
- `assets/images/`: the three photos (already there).
- `tests/test_logic.py`: contrast tests must cover the new ink, blue, muted and border colours in both modes. Add a test that each home-page image file exists and has alt text.
- Records: `APP_VERSION`, `CHANGELOG.md`, `UPDATES` in `utils/reviews.py`, decision log (new D-row for the chosen direction, reason: the group-facing review and the photo rules), `DESIGN.md`, Part B of this file.

## C3. Checks before it counts as done

- [ ] Every page in light and dark mode. The Home page is the main change; check the other six for the new blue and ink.
- [ ] Contrast tests pass for text (4.5:1) and borders and focus (3:1) in both modes.
- [ ] The three photos load, sit at the right size on desktop, and collapse to one column on a phone.
- [ ] Navigation, focus ring, primary button and tour still point at the right elements (the tour uses the `.st-key-*` keys, so check them after renaming).
- [ ] No emoji, no shadows on inline elements, disclaimer last.
- [ ] `python -m pytest tests -q` passes.

---

# Part D: v1.13 Learn page (photo cards, examples, quiz)

- Learn Basics view = banner photo, advice note, progress line, grid of 11 photo cards (keys `learn_card_<slug>`, `learn_go_<slug>`).
- Detail view = back button, topic photo, text, "Try it" example (topics 4, 5, 7, 8, 11), sources, `st.form` quiz, previous and next.
- Progress words, not colour alone: "✓ Read", "✓ Quiz 2/3". Session state keys: `learn_topic`, `learn_read`, `learn_scores`.
- Files: `views/learn.py`, `utils/learn_activities.py`, `utils/education.py`, `utils/ui.py` (shared card helpers), `views/home.py` (uses them).
- Checked in dark mode only so far; light mode and phone width remain to be checked.

# Part E: v1.14 goal card

- Goal card: five goals; target value and year shown only for House or rent deposit, Further education and Retirement; start amount; SIP Yes/No (radio), and for Yes a Monthly/Annual radio and an amount.
- The same widgets (`goal_inputs` in `utils/ui.py`) are used by the profile card (keys `p_*`) and the My profile pop-up (keys start with `editor_prefix()`, which changes when the profile changes). The pop-up is not a form.
- The planner section on My portfolio shows an info note instead of the planner when the goal has no target.

# Part F: v2.0 stock pages

- New top-bar button "Markets" (row 1, after My portfolio). Row 2 now holds four buttons.
- My portfolio: tabs for the three portfolios; inside each: charts, sector table, stock table (score, news, weight), warning box, news expander, "Change a weight" box, ranked-screen expander, "Why this mix?" and "Why these stocks?".
- Markets: top 10 (by score / by return), then three list tabs, then the source line with the licence link.


---

# Part B2: Change record (v2.1, 18 Dec 2026)

| Part of the UI | Before (v2.0) | After (v2.1) | Where |
|---|---|---|---|
| Top bar | 8 pages: 4 in row 1, 4 in row 2 | 9 pages: 5 in row 1 (logo, Home, Build my profile, My portfolio, Markets, Portfolio manager, My profile) and 4 in row 2 (Market Sentiment, Learn & Ask AI, Reviews & updates, About us, theme button); each row has its own column widths so labels do not wrap | `top_nav` in `utils/ui.py`, `pages` in `app.py` |
| Sidebar | Open on wide screens | Closed (`initial_sidebar_state="collapsed"`); the arrow at the top left opens it | `app.py` |
| Market mood page | Title "Market mood", intro text and a note, then the table | Title "What's the sentiment in the market today?", then "Today's move by sector" (ETF ticker column); the page, nav button, Home card and tour step are called Market Sentiment | `views/sentiment.py`, `app.py`, `utils/education.py`, `utils/tour.py` |
| Past behaviour | One chart of the whole back-test and plain `st.metric` tiles | Look-back buttons (1, 3, 5, 10 years); chart and numbers follow them; eight tiles in a highlighted box; total return tile with ▲ / ▼ | `views/portfolio.py`, `metric_box_css` in `utils/ui.py`, `alt_backtest` in `utils/charts.py` |
| Markets | "Top 10 in each sector group", "Sector group" dropdown, "Return, 1 year" column, "Not available" column | "Top performing stocks by sector", "Sector", "Return", no "Not available" column | `views/markets.py`, `utils/markets.py` |
| About us | none | creator cards (round photo, name, "MSc. Financial Data Science, UCD" under it, LinkedIn link; initials block if a photo is missing, from v2.1.1) in a 2 by 2 grid, intro, eight feature cards in a 2-column grid, "Take the tour", four principles, disclaimer | `views/about.py`, `utils/education.py` |
| Logo | Old SVG logo in the top bar (210 px wide), text heading "Pennywise" in the sidebar, generic Material icon in the browser tab | The Pennywise logo for the current theme: 48 px tall in the top bar, 36 px in the sidebar, the emblem in the tab, cropped tight and made at 128 px (v2.1.3, tightened in v2.1.5) | `show_logo`, `page_icon`, `top_nav`, `sidebar` in `utils/ui.py`; `logo_data_uri`, `logo_icon` in `utils/photos.py`; `app.py` |
| Portfolio manager | No way to clear a loaded file or demo except uploading another | A "Reset" button between the load controls and the results (only when something is loaded or an upload failed) that clears the file, the demo and the output, and puts the sliders back (v2.1.4) | `views/manager.py`, `reset_portfolio_manager` in `utils/ui.py` |
| Scroll buttons | ↓ only; it hides at the bottom | ↓ plus a ↑ button of the same size and colour that appears in its place at the bottom of any page and scrolls to the top (v2.1.2) | `site_script()`, `inject_css()` in `utils/ui.py` |
| Chart axes | Dates like "Nov 30"; money axis from €0 | Dates "Dec 2025"; the back-test money axis starts near the data | `_hover_line`, `alt_backtest` in `utils/charts.py` |

Records: `APP_VERSION` 2.1, `CHANGELOG.md`, `UPDATES` in `utils/reviews.py`, decision log (D88 to D93, version history, tests, AI shortfalls), `DESIGN.md`, this Part B2, `README.md` (both).
