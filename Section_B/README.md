# DAMM Hub – Investing and Learning (FIN42330 Section B)

An educational Streamlit website for beginner investors. Users build a profile on step-by-step
cards and answer a 10-question risk questionnaire (a piggy bank fills as they go). Python then turns the answers into a risk level and builds an
**example** portfolio (a cash share plus a split across 9 stock-market sector groups, built from the 11 US sector ETFs) using
mean-variance optimisation, plus a target planner that simulates how long a savings target might
take. Google's **Gemini** AI explains the result in a chat, rates today's **Finnhub** market news by
sector, and answers beginner questions. Peers can leave reviews and see developer updates.

*Educational tool only. It does not give financial advice.*

## How to run (step by step, Mac)

**First time**

1. Open **Terminal** (press Cmd + Space, type `Terminal`, press Enter).
2. Go to this folder. Type `cd ` (with a space), drag the `Section_B` folder from Finder into the
   Terminal window, then press Enter.
3. Check Python is installed: `python3 --version` (3.10 or newer).
4. Create a private environment for the packages, so they don't clash with others:
   `python3 -m venv .venv`
5. Switch it on: `source .venv/bin/activate` (the prompt now starts with `(.venv)`).
6. Install the packages: `pip install -r requirements.txt` (takes a minute or two).
7. Check your keys: open `.env` in TextEdit and make sure both lines have a key after the `=`.
   (`.env` is hidden in Finder: press Cmd + Shift + . to show hidden files.)
8. Save backup data (needs internet): `python refresh_data.py`
9. Start the website: `streamlit run app.py`. Your browser opens at http://localhost:8501.
10. To stop it, click the Terminal window and press Ctrl + C.

> **After updating any files, always stop the server (Ctrl + C) and start it again.** A server left
> running can mix old and new code and show errors like `KeyError: 'brand_tint'`.

**Every time after that**

```bash
cd <drag the Section_B folder here>
source .venv/bin/activate
streamlit run app.py
```

On Windows, use `py -m venv .venv` and `.venv\Scripts\activate` instead of steps 4–5.

## API keys

Put your keys in the `.env` file next to `app.py`:

```
GEMINI_API_KEY=your-gemini-key
FINNHUB_API_KEY=your-finnhub-key
```

- **Gemini** (required for the AI features): https://aistudio.google.com/apikey
  The default model is `gemini-3.5-flash-lite` (low cost). To use another model, add
  `GEMINI_MODEL=model-name` to `.env`.
- **Finnhub** (for live news and prices): free key at https://finnhub.io/register

The site still runs if a key is missing or an API call fails: it shows a message, uses a simple
built-in explanation or word-count sentiment instead, and falls back to saved data in `data/`.

## Sharing reviews through GitHub

Reviews from the **Reviews & updates** page are saved one file each in `reviews/` (no merge conflicts).
After leaving a review: `git pull`, then `git add reviews && git commit -m "Review from <name>" && git push`.
Anyone who runs `git pull` then sees every tester's review on the page. See `reviews/README.md`.

## Light and dark mode

Use **Dark mode / Light mode** in the top bar (or Streamlit's ⋮ menu → System / Light / Dark).
Both colour sets are in `.streamlit/config.toml`; custom parts use CSS `light-dark()` and charts redraw
in the matching palette, so nothing clashes after a switch.

## Automated tests (optional)

```bash
pip install pytest
python -m pytest tests -q
```

32 checks of the data, scoring, portfolio maths, portfolio files, privacy of AI calls, news storage and the colour contrast of the palette.
No API keys needed.

## Saved data (offline fallback)

Sector price history comes from Yahoo Finance (via `yfinance`), because Finnhub's free plan does
not include historical prices. To save offline backup copies of prices, news and quotes, run:

```bash
python refresh_data.py
```

## Design & build log

`section-b-decisions.md` records every decision, change and removal (with reasons), where AI fell
short, test results and the manual test checklist. §0 explains how to update it with each version.

## Folder structure

```
app.py               page style + navigation bar along the top (start here)
DESIGN.md            the design rules: colours, type, shapes, do's and don'ts
UI_CHANGES.md        old and new look, value by value (v1.7)
.streamlit/          theme colours
assets/logo.svg      DAMM Hub logo
views/               one file per page
  home.py            home page: feature cards + two big start buttons
  profile.py         step-by-step profile cards, 10 questions, piggy-bank progress
  portfolio.py       risk level, split, why this mix, level comparison, target planner,
                     back-test, file export, portfolio chat
  manager.py         load a saved portfolio file: drift and rebalancing
  sentiment.py       Finnhub news and quotes, AI sentiment by sector
  learn.py           sourced educational topics + Ask AI chat
  reviews.py         peer reviews + developer updates
utils/               logic, kept separate from the pages
  config.py          keys, sectors, risk levels, colours
  questionnaire.py   questions and scoring rules
  portfolio.py       data loading, optimiser, back-test (NumPy/Pandas/SciPy)
  projection.py      target planner simulation (bootstrap of past monthly returns)
  explain.py         rule-based "Why this mix?" reasons
  manager.py         portfolio files (JSON/CSV), drift and rebalancing maths
  reviews.py         saving/loading reviews + the developer update log
  tour.py            guided tour: spotlight on each part of the page (first visit, or "Take the tour")
assets/logo.svg, logo_dark.svg   the logo in light and dark colours
  profile_options.py choices for the profile fields (shared by the cards and the My profile editor)
reviews/             one JSON file per review (tracked by git, so testers can share them)
  llm.py             Gemini calls and system messages
  news.py            Finnhub requests and Pandas sentiment summary
  education.py       hand-written Learn content with sources
  charts.py          interactive Altair charts + Matplotlib infographics
  ui.py              CSS, piggy bank, sidebar, session state, cached loaders
refresh_data.py      saves backup data into data/
data/                saved data (created automatically)
```

## Privacy

There is no sign-up. Everything the user enters is kept only in the browser session
(`st.session_state`) and is deleted when the tab is closed. The user's name and gender are never
sent to the AI or used in any calculation. The only thing saved to disk is a review, if someone
chooses to leave one (one file each in `reviews/`, shared through GitHub), and the scores of public news headlines for the 5-day
mood trend (`data/sentiment_history.csv`). Portfolio files are downloaded by the user and never stored.
