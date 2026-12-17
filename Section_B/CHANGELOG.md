# DAMM Hub – changelog

## v1.6 – 17 Dec 2026
**Look and feel**
- 🌙 **Dark mode / ☀️ Light mode** button in the top bar (it drives Streamlit's own theme switch, so
  the ⋮ menu works too). Both colour sets are in `.streamlit/config.toml`. Custom parts (cards, home
  page, buttons, piggy text, tour bubble) use CSS `light-dark()`, and charts redraw in a dark palette
  (`DARK_COLOURS`, `SURFACE` in `utils/config.py`). The logo has a dark version (`assets/logo_dark.svg`).
  After a switch, a hidden button makes Python rerun so the charts change at once.
- Guided tour is now a **spotlight**: it dims the page, rings each part of the top bar in turn and
  explains it in a speech bubble (Skip, Back, Next, Esc). The last step opens Build my profile.
- Piggy bank appears only from the **first risk question** (not on the profile-setup cards), centred
  in the right half; the progress bar counts questions.

**Content**
- "Why this mix?" is shorter: two summary lines and a five-column table with a short reason per group
  (full reasons in "Detailed reasons").
- The "Keep this portfolio" and Portfolio manager texts say the file is a list of **sample ETFs**
  standing in for each sector group: examples, not recommendations.

**Reviews**
- Each review is saved as its own file in `reviews/` (tracked by git), so testers share reviews by
  committing and pushing; nobody edits the same file, so there are no merge conflicts.
  `data/reviews.json` from earlier versions is still read. See `reviews/README.md`.

**Fixes found while testing**
- Streamlit's HTML sanitiser silently deleted the whole site script because a JavaScript string
  contained HTML tags; those `<` are now written as `\x3c`.
- Bar-segment gaps were white lines in dark mode; they now use the card colour.

**Tests**: 28 automated tests (2 new: review files, short reasons), all 7 pages load without errors,
14 browser checks (tour spotlight on the right element, Back/Skip, theme switch both ways, piggy
timing and position, review saved as a file, no JavaScript errors), and light/dark screenshots.

## v1.5 – 17 Dec 2026
**Portfolio model**
- 11 sector ETFs combined into **9 sector groups** (`GROUPS` in `utils/config.py`): Technology &
  Communication (XLK+XLC), Industrials & Materials (XLI+XLB), Consumer Discretionary, Financials,
  Energy, Real Estate (cyclical); Health Care, Consumer Staples, Utilities (defensive). Staples and
  Discretionary stay separate to keep the defensive/cyclical split. Each group's return is the
  equal-weighted average of its ETFs; the optimiser, "Why this mix?", comparison, back-test, target
  planner and Learn charts all use the groups. Portfolio files still list the 11 real ETFs (a group's
  share split equally) and the Portfolio manager shows drift per group. News is mapped to the groups.

**Pages**
- Build my profile: question cards on the left half, piggy bank and progress on the right half,
  staying in view while you scroll. "Target amount" renamed "Target portfolio value".
- Floating ↓ button (every page): scrolls to the bottom, hides there, comes back when you scroll up.
- 👤 My profile pop-up in the top bar: view and change name, age, gender, occupation, goal, target
  value, target year, starting and monthly amounts from any page; a link to change questionnaire
  answers. Saving resets every widget holding an old copy, so no stale values show anywhere. The
  target planner's three inputs now also update the profile.
- Comparison chart: fixed overlapping labels. Streamlit's own chart theme squashed the rows into one;
  all charts now use DAMM Hub's styling only (`theme=None`).
- Past back-test chart: the final value is written at the end of the line.
- "Why this mix?": ⓘ help on the reasons column (double-click a cell to read it) and a
  "Read every reason in full" section.
- Portfolio chat: the question box sits under the conversation instead of being pinned to the window,
  so the page no longer jumps to the bottom on its own; the disclaimer is now the last thing on the page.
- Chat icons: person icon for you, a sparkle icon for the AI (both chats).
- Fixed: rebalancing amounts could be off by fractions of a cent after a file was saved and reloaded
  (target weights are now rescaled to exactly 100%).

## v1.4 – 17 Dec 2026
- Guided tour (`utils/tour.py`): 8 pop-up cards shown the first time someone opens Home, each with
  Skip tour, Back and Next and a progress bar. The last card offers "Build my profile" or "Explore on
  my own". Shown once per browser session (closing it with ✕ or Esc also counts as done);
  "🧭 Take the tour" in the sidebar restarts it from any page.

## v1.3 – 17 Dec 2026
- Level 5 (Adventurous): risk aversion λ lowered from 2 to 1 (`RISK_LEVELS` in `utils/config.py`).
  With real data its whole portfolio is now about 73% cyclical (was 53%), with shares-part volatility
  about 16% (was 14.5%), so it differs clearly from level 4.
- Logo: fixed spacing so "DAMM Hub" no longer touches the BETA badge.
- Navigation: a custom two-row bar (`top_nav` in `utils/ui.py`) so every section is always visible;
  Streamlit's own top bar hid three tabs behind "3 more". The current page is highlighted.
- Home: less empty space above the "Investing and Learning" heading; Streamlit's header is now see-through.
- Fixed: `st.html` strips inline SVG pictures, so the piggy bank and the green ticks on the home page
  were invisible. The piggy bank is now an image (its fill animation still plays); the ticks are plain HTML.
- Testing round (17 Dec): new `tests/test_logic.py` (25 automated checks) plus a scripted click-through in
  Chrome on real data. Fixes from it:
  - Portfolio manager: after uploading a file, creating a demo was undone by the next click (the upload
    was re-read on every refresh). A file is now read only when a new one is uploaded.
  - Top-up plan: amounts under €1 were dropped without sharing their money out again (e.g. €149.19 of
    €150 allocated). Now always adds up to the full amount.
  - Saving reviews and mood history no longer crashes a page if the data folder can't be written.
- Note: after updating files, stop the server (Ctrl + C) and start it again. A server left running
  can keep old settings in memory and show errors such as `KeyError: 'brand_tint'`.

## v1.2 – 17 Dec 2026
**Design**
- New look, design option C ("Calm Clarity"): light background, deep-teal text, teal buttons,
  Plus Jakarta Sans font (`.streamlit/config.toml`), DAMM Hub logo in the top bar (`assets/logo.svg`).
- Home page: centred headline, white checklist card with the three steps, two equal teal buttons.

**Portfolio maths**
- Every sector now keeps at least 2% of the shares part (`MIN_SECTOR_WEIGHT` in `utils/config.py`),
  so all 11 sectors are always held. With real data the cyclical share now rises steadily with the
  risk level (about 21% at level 1 to 53% at level 5 of the whole portfolio).

**New features**
- *Why this mix?* (`utils/explain.py`): a rule-based reason for every sector's share, worked out from
  the optimiser's own numbers (risk and expected-return ranks; at the 25% maximum, the 2% minimum or
  in between). The AI gets these reasons as facts and may not contradict them.
- *Compare with the levels either side*: the user's portfolio next to one level more cautious and one
  more adventurous, with past statistics.
- *Portfolio manager* (`views/manager.py`, `utils/manager.py`): download the portfolio as JSON or CSV
  (amount, weights, prices, units), upload it later, see drift (target vs current weights at today's
  prices) and two rebalancing examples (sell/buy back to target, or top up with new money only).
  A demo creates a portfolio "invested" 3–36 months ago using real past prices. Nothing is stored.
- *5-day mood trend* (Market mood page): scored headlines saved in `data/sentiment_history.csv`,
  averaged per day with a 3-day rolling average and an improving / steady / worsening label.

**Other**
- README: step-by-step instructions for running on a Mac.
- Friendlier messages for unreadable portfolio files.

## v1.1 – 17 Dec 2026
- Name: DAMM Hub – Investing and Learning; navigation tabs along the top.
- Profile as step-by-step animated cards with a piggy bank that fills as questions are answered;
  ℹ️ explanations for every option; exact € amounts plus target amount and year.
- Interactive Altair charts (hover for values); target planner (bootstrap simulation).
- Portfolio chat and Ask AI chat with a fixed question box and scrolling conversation.
- Reviews & updates page.

## v1.0 – 16 Dec 2026
- First version: profile, 10-question risk questionnaire, sector mean-variance portfolio with a cash
  share, back-test, Gemini explanation, Finnhub news sentiment, sourced Learn page, fallbacks when a
  key or data is missing.
