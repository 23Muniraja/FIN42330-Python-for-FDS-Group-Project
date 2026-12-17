# DAMM Hub – changelog

## v1.3 – 17 Dec 2026
- Level 5 (Adventurous): risk aversion λ lowered from 2 to 1 (`RISK_LEVELS` in `utils/config.py`).
  With real data its whole portfolio is now about 73% cyclical (was 53%), with shares-part volatility
  about 16% (was 14.5%), so it differs clearly from level 4.
- Logo: fixed spacing so "DAMM Hub" no longer touches the BETA badge.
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
