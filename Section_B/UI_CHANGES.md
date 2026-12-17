# DAMM Hub: UI changes (previous vs current)

Date: 2026-12-17. Design reference: `DESIGN.md` ("The Patient Tutor"). The previous version is v1.6 ("Calm Clarity" option C).

This round updates the colour palette and a few accessibility details. Layout, fonts, page structure and behaviour are unchanged.

## 1. Colour palette (`utils/config.py`)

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

## 2. Streamlit theme (`.streamlit/config.toml`)

- Added `linkColor` (light `#245b70`, dark `#5fb3c9`).
- Added `borderColor` (light `#6f8a92`, dark `#5f7f88`) so control borders meet 3:1.
- Font, radius, primary, background, secondary background and text colours are unchanged.

## 3. Charts (`utils/charts.py`)

| Item | Previous | Current |
|---|---|---|
| Bar labels (style split, risk-level comparison) | white in light mode, `#0f1a1d` in dark mode, for every segment | Per segment so each label keeps 4.5:1: white on Defensive, near-black on Cyclical and Cash; near-black on all dark-mode segments |
| Sentiment chart row labels | sector name only | ▲ / ▼ / – before the sector name, so mood does not rely on colour alone |
| Sentiment chart colours | blue / grey / red | blue / grey / vermilion (dark: blue / grey / orange) |
| Palette and axes | read from the old palette | read from the new palette through `C()`; no other chart code changed |

## 4. Interface (`utils/ui.py`, `views/home.py`, `views/portfolio.py`)

| Item | Previous | Current |
|---|---|---|
| Keyboard focus | browser default | 3px Harbour Teal ring, 2px offset, on buttons, role=button and links |
| Primary CTA, scroll button, tour "Next" text | `{surface}` colour | `on_brand` colour (`#0f1a1d` on Lit Harbour in dark mode) |
| Sidebar key status | 🟢 / 🔴 / 🟠 dots | "✔ Gemini AI key found" / "✖ Gemini AI key missing" (same for Finnhub) |
| Missing-key note on My portfolio | "🔴 No Gemini key found…" | "✖ No Gemini key found…" |
| Home tick circles | green fill, white ✓ | teal fill, `on_brand` ✓ |

## 5. Icons (emoji replaced by Material icons)

Emoji are replaced by Streamlit's built-in Material icons (`:material/name:`), which follow the text colour in light and dark mode and keep the calm, non-playful tone in `DESIGN.md`. Confetti-style emoji (🎉, 🙌, 👋, 👇) are removed rather than replaced.

| Where | Previous | Current |
|---|---|---|
| Browser tab | 🧭 | `explore` |
| Nav and page titles | 🏠 Home, 🐷 Build my profile, 📊 My portfolio, 🧰 Portfolio manager, 📰 Market mood, 📚 Learn & Ask AI, ⭐ Reviews & updates | `home`, `savings`, `bar_chart`, `tune`, `newspaper`, `menu_book`, `star` |
| My portfolio headings | 🧩 Why this mix, ⚖️ Compare, 🎯 Target, 💾 Keep, 🤖 Explain, 📖 Detailed reasons | `lightbulb`, `balance`, `flag`, `save`, `auto_awesome`, `menu_book` |
| Other headings and expanders | 🔁 Keeping it on track, 📈 5-day trend, 🎯 Your goal, 🔒 / 🤔 Home expanders | `autorenew`, `trending_up`, `flag`, `lock`, `help` |
| Buttons | 🔄 Refresh, ⬇️ downloads, 🔓 Unlock, ✏️ Change answers, 🧭 Take the tour | `refresh`, `download`, `lock_open`, `edit`, `explore` |
| Profile menu, sidebar | 👤 My profile, 🧭 title, 🔒 privacy note, 👋 greeting | `person`, `explore`, `lock`, greeting without emoji |
| Messages | ℹ️ disclaimer, ✅ toast and selected answer, ⚖️ advice note, 🛡️ warning | `info`, `check_circle`, `balance`, `shield` |
| Reviews | 👍 liked, 🔧 improve | `thumb_up`, `build` |
| Learn tabs | 📖 Investing basics, 💬 Ask AI | `menu_book`, `chat` |
| Market mood trend | 📈 / 📉 / ➖ / 🕒 | ▲ / ▼ / – / · (matches the gain / loss glyphs) |
| Guided tour titles and button | emoji in every title and in "🐷 Build my profile" | plain text (the tour is drawn by JavaScript, which cannot show Material icons) |
| Theme button | 🌙 Dark mode / ☀️ Light mode | "Dark mode" / "Light mode" (text only) |
| Piggy-bank status line | 🎉 / 🪙 | plain text |

Kept as text marks: ✓ (tick circles), ✔ / ✖ (key status), ★ / ☆ (ratings). The piggy-bank illustration is unchanged.

## 6. Not changed

- Layout, navigation, page content and the piggy bank (pink and gold are illustration colours). Copy changed only where an emoji was removed.
- Guided-tour bubble shadow (`0 12px 40px`, 35% black) and the scroll-button shadow are still heavier than the "soft, only when floating" rule in `DESIGN.md`.
- Streamlit's own `st.error`, `st.warning` and `st.success` boxes keep Streamlit's built-in colours.
- Contrast is now measured by tests (text at least 4.5:1, chart marks and borders at least 3:1, bar labels at least 4.58:1). The changes have not yet been viewed in a browser.

## 7. Verification

- `python -m py_compile` on `app.py`, `utils/` and `views/`: passes.
- `pytest tests`: 32 passed (4 new look-and-feel tests).
- Sentiment chart builds in light and dark mode.
- All seven pages render headlessly with Streamlit `AppTest` and raise no exceptions (not viewed in a browser).
