---
name: pennywise-streamlit-learning
description: Build or change Pennywise, the FIN42330 Section B Streamlit investing-education site with Gemini and Finnhub. Use for its pages, the photo-card home and Learn layout, portfolio maths, AI chat, reviews, design and logs.
---

# Pennywise (Section B) working skill

Pennywise is an educational website for beginner investors. It is NOT financial advice (MiFID II). Every page carries the disclaimer.

## Source files (read before any change)
In `Section_B/`: `DESIGN.md` (design rules and tokens, including the photo-led card direction), `UI_CHANGES.md` (Part A: redesign guide; Part B: v1.7 change record; Part C: photo-led card plan), `CHANGELOG.md`, `README.md`. The decision log is `claude/section-b-decisions.md` in the Claude project. Never read, print or edit `.env`.

## Stack and constraints
- Streamlit (>= 1.68) with Python: pandas, numpy, scipy, yfinance, Altair, Matplotlib, google-genai, pytest.
- External services: Gemini (LLM, `GEMINI_MODEL` in `.env`) and Finnhub (news and quotes). Keys come from `.env`. The submitted `.env` has EMPTY values.
- Must run with `streamlit run app.py` and handle a missing key, a rejected key, a usage limit or a network failure without crashing.
- No accounts. The profile lives in `st.session_state` only. Saved to disk: reviews (`reviews/`) and headline scores for the 5-day trend.

## Structure (keep it)
- `app.py`: page style, top navigation, site script, tour.
- `views/`: draws the screen only. No maths, no API calls.
- `utils/`: all logic. `config.py` (ETFs, GROUPS, RISK_LEVELS, COLOURS, DARK_COLOURS, SURFACE, APP_VERSION), `questionnaire.py`, `portfolio.py`, `projection.py`, `explain.py`, `manager.py`, `llm.py` (all Gemini calls; never raises), `news.py`, `education.py` (hand-written, sourced), `charts.py`, `ui.py` (CSS, top nav, piggy bank, site script), `reviews.py`, `tour.py`.
- `assets/images/`: photos for the photo-led cards (see Photo cards below).
- `tests/test_logic.py`: run `python -m pytest tests -q` (includes contrast and no-emoji tests).

## Rules for the maths and AI
- Python does every calculation. The AI only explains numbers it is given and never invents figures or forecasts.
- The AI never chooses weights and never says buy or sell.
- Name and gender are never sent to the AI.
- Sentiment: one batched Gemini call; Python clips scores to -1..1 and maps unknown sectors to General.

## Design direction (current choice: photo-led cards, option 2)
- The group has chosen the photo-led card direction for the next build (recorded in `DESIGN.md` and `UI_CHANGES.md` Part C). The live site is still v1.7 Calm Clarity until this is built and checked. Do not remove v1.7 until the new look passes the checks.
- Colours (proposed, add to `utils/config.py` in both modes): ink `#14213d` (headings), action blue `#2f6db5` (primary button, links), muted `#4a5560` (body), eyebrow `#5b6772`, card border `#d6dde0`, page and card surface `#ffffff`. Dark mode values are to be chosen so every pair passes 4.5:1 (text) and 3:1 (borders, focus).
- Type: Plus Jakarta Sans. Headline 40px, weight 500 (30px on phones). Lede 18px. Card title 19px, weight 500. Body 15px.
- Shapes: cards 12px radius, 0.5px border, no shadow. Primary button 10px radius. Photo area 190px tall, `object-fit: cover`.
- One primary action per screen. Disclaimer last on every page. Plain English, with an info control beside jargon.
- Gains and losses: blue and vermilion with a glyph, never red and green. Colour never carries meaning alone.
- Charts: Altair with tooltips and `theme=None`, our own palette. Matplotlib only for infographics.
- Icons: Streamlit Material icons (`:material/name:`). No emoji (a test fails if one is added).
- Motion subtle and off under `prefers-reduced-motion`. No confetti or streaks.
- Streamlit traps: `st.html` removes inline SVG (use `<img>` with an SVG data URI, or `st.image`). A `<script>` with `<` in a JS string is deleted silently (write `\x3c`). Widget keys are CSS and tour selectors (`.st-key-*`): rename them together with `site_script()` and `utils/tour.py`.
- Words: say "example portfolio". Avoid "buy", "sell", "guaranteed", "you should".

## Photo cards (home page and Learn page)
This is the standard card for any list of topics or features.
- Layout: a grid of cards, three per row on desktop, one per row on phones. Each card: photo (190px tall), title (19px), one line of plain English (max 2 lines), and a text link ("Get started" on Home, "Read" on Learn).
- Photos: scenes only. No faces, no posed people, no stock-photo couples. Calm, daylight, muted teal and cream tones. No text inside the image.
- Files: `assets/images/`. Home: `card_profile.png` (Build my profile), `card_portfolio.png` (My example portfolio), `card_ask.png` (Ask AI). Learn: `assets/images/learn/<topic-slug>.png`, one image per topic, named after the topic in `utils/education.py` (for example `learn/what-is-an-etf.png`).
- Every photo has meaningful alt text, written in `utils/education.py` or `utils/tour.py` next to the topic, not inline in `views/`.
- Keep each image under about 2 MB (compress before committing). Commit images with the rest of the assets, never into `data/`.
- Fallback: if an image file is missing, show a flat block in the card's border colour with the title. Never crash.

## Learn page (update with the photo cards)
- Replace the list of the 11 investing-basics topics with a photo-card grid. Each card: the topic photo, the topic title, the plain-English hook, the source line, and a "Read" link that opens the topic below.
- Topic text stays hand-written with sources in `utils/education.py`. AI text is never used as sourced content.
- Keep the Ask AI chat as a separate tab on the Learn page, using the same colours and type.
- Two Matplotlib infographics from real data stay, placed below the cards.
- Quizzes, XP, badges and progress tracking are NOT built yet. Propose them to the group first.

## Every change follows the log (decision log, section 0)
1. Read the log, README, CHANGELOG and the code you will change.
2. Clarify expensive or ambiguous items. Discuss-first items are not built until the group decides.
3. Build in small steps: logic in `utils/`, screens in `views/`.
4. Test with pytest, then restart the server and click through every changed page in light and dark mode on the real runtime. Look at the rendered page, not only the code.
5. Record: bump `APP_VERSION`; add to `CHANGELOG.md`; add to `UPDATES` in `utils/reviews.py`; update README if files changed; update the decision log (new D-rows, struck-through removals with reasons, AI shortcomings, test results, manual checks); update `DESIGN.md` and `UI_CHANGES.md` (Part B for the change record) when the look changes.

## Submission checklist
- `streamlit run app.py` works from the README.
- `requirements.txt` present with tested versions.
- `.env` present with empty values.
- Images present in `assets/images/` with alt text; no image is needed for the app to run.
- Errors handled without crashing.
