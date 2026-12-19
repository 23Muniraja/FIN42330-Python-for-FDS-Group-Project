# Pennywise – Investing and Learning (FIN42330 Section B)

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-%E2%89%A51.68-FF4B4B?logo=streamlit&logoColor=white)
![Gemini](https://img.shields.io/badge/AI-Google_Gemini-8E75B2?logo=googlegemini&logoColor=white)
![Finnhub](https://img.shields.io/badge/News-Finnhub-1DB954)
![pytest](https://img.shields.io/badge/pytest-137_tests-0A9EDC?logo=pytest&logoColor=white)

An educational Streamlit website for beginner investors (students and young professionals). Users answer a 10-question risk questionnaire; Python turns the answers into a risk level and an **example** sector portfolio, and Google's Gemini explains it in plain English. *Educational tool only. It does not give financial advice.*

This is Section B of the group project. Section A (the Jupyter notebook) and the repository-level setup are described in the [root README](../README.md).

---

## 1. Features and project structure

**What the website does**
- **Build my profile:** step-by-step cards (about you, your goal, then 2 to 7 risk questions that change with your answers) with a piggy bank that fills as you answer.
- **Market covered:** the **US stock market** (S&P 500 stocks and 11 US sector ETFs in 9 groups, prices in US dollars). The news feed is global, and Market Sentiment keeps only headlines that matter for US stocks. The UK and other markets are not covered.
- **My portfolio:** risk level and why; **three** example portfolios (risk-level mix, highest Sharpe ratio, highest Treynor ratio; SOFR as the risk-free rate), each a cash share plus 9 sector groups (SciPy optimiser) with the sample stocks of each group (2 per group, 18 in all) ranked by our stock score; change a weight or replace a stock; "Why this mix?" and "Why these stocks?"; company news on demand; comparison with the levels either side; a target planner (bootstrap simulation) for goals with a target; a past back-test with Sharpe and Treynor; JSON/CSV download; a chat about the portfolio.
- **Markets:** top performing stocks by sector (from the 18-stock sample, by score and by return) and the lists of the S&P 500, the S&P SmallCap 600 and the sector indices (Wikipedia, CC BY-SA 4.0; saved in `reference_data/`).
- **Portfolio manager:** load a saved portfolio file (or a demo) and see value now, drift from target weights, and rebalancing examples.
- **Market Sentiment:** today's sector moves (Finnhub quotes), AI-rated headline sentiment by sector, and a 5-day sentiment trend.
- **Learn & Ask AI:** 11 hand-written topics with sources, two infographics, and a beginner Q&A chat.
- **Reviews & updates:** peer reviews saved one file each in `reviews/`, plus the developers' update log.
- **About us:** the creators (with their LinkedIn profiles), what the site is and what each page does.
- Light and dark mode, a guided tour, and a "My profile" editor in the top bar.
- All maths is done in Python; the AI only explains numbers it is given. Name and gender are never sent to the AI.

**Directory tree**

```text
Section_B/
├── app.py                    entry point: page style, top navigation, guided tour
├── views/                    one file per page (only draws the screen)
│   ├── home.py
│   ├── profile.py            profile cards, dynamic risk questions, piggy bank
│   ├── portfolio.py          portfolio, planner, back-test, chat
│   ├── markets.py            Markets: top performing stocks by sector, index lists
│   ├── manager.py            portfolio files, drift, rebalancing
│   ├── sentiment.py          Market Sentiment
│   ├── learn.py              Learn: photo-card topics, examples, quizzes + Ask AI
│   ├── reviews.py            reviews + update log
│   └── about.py              About us: creators, LinkedIn links, features
├── utils/                    all the logic (testable without the website)
│   ├── config.py             settings, API keys, sectors, risk levels, colours, APP_VERSION
│   ├── questionnaire.py      the dynamic questions and scoring
│   ├── stockdata.py          stock prices, SOFR, beta, P/E (with saved copies)
│   ├── universe.py           S&P 500 / S&P 600 lists (Wikipedia, CC BY-SA)
│   ├── stockscore.py         stock score, ranked screen, top picks
│   ├── stockportfolio.py     stock-level portfolios, weight edits, replacing stocks
│   ├── stocknews.py          Finnhub company news, scoring, saved per stock
│   ├── markets.py            top lists and index tables (maths)
│   ├── portfolio.py          prices, returns, optimiser, back-test
│   ├── projection.py         target planner simulation
│   ├── explain.py            rule-based "Why this mix?"
│   ├── manager.py            portfolio files, drift, rebalancing maths
│   ├── llm.py                every Gemini call and system message
│   ├── news.py               Finnhub requests and sentiment summary
│   ├── learn_activities.py   Learn examples and quiz marking (maths)
│   ├── education.py          Learn page text, quizzes and sources
│   ├── charts.py             Altair and Matplotlib charts (light and dark)
│   ├── reviews.py            saving/loading reviews, the update log
│   ├── preload.py            loads data in the background so pages open faster
│   ├── photos.py             shrinks the photos; trims and scales the logo
│   ├── tour.py               guided tour steps
│   ├── ui.py                 CSS, navigation, piggy bank, sidebar, cached loaders
│   └── profile_options.py    choices for the profile fields
├── reference_data/           saved S&P 500 / S&P 600 lists with source, licence and date
├── future_work.md            ideas not built (for example the SPDR holdings option)
├── tests/test_logic.py       137 automated tests
├── assets/                   logo/ (the Pennywise logo, dark and light), logo.svg and logo_dark.svg (older, unused); images/ (Home card photos), images/learn/ (Learn topic photos), images/about/ (creators' photos)
├── data/                     saved copies: prices, news, quotes, sentiment history (CSV), stock prices, SOFR, fundamentals, stock news (v2 files are not committed), legacy reviews.json
├── reviews/                  one JSON file per review (+ README.md)
├── .streamlit/config.toml    light and dark theme
├── refresh_data.py           saves backup data into data/
├── requirements.txt          packages with tested versions
├── sample.env                template for the API keys
├── CHANGELOG.md              every version's changes
├── section-b-decisions.md    design and build log (decisions, AI shortcomings, tests)
├── DESIGN.md                 design rules (colours, type, shapes)
└── UI_CHANGES.md             old and new look, value by value (v1.7)
```

---

## 2. Prerequisites

| Need | Details |
|---|---|
| Python | 3.11 or newer |
| Streamlit | 1.68 or newer (installed by `requirements.txt`; needed for the light/dark theme features) |
| Internet | Yahoo Finance (via `yfinance`) for monthly sector prices, Finnhub for news and quotes, Gemini for AI |
| Gemini API key | Needed for AI features: https://aistudio.google.com/apikey |
| Finnhub API key | Needed for live news and quotes (free plan): https://finnhub.io/register |

Without keys the site still runs: it shows a message, uses a built-in explanation and word-count sentiment, and falls back to the saved files in `data/`.

---

## 3. Installation and setup

Start from a clone of the repository, then work inside `Section_B`.

### macOS (Zsh / Bash)

```bash
git clone https://github.com/23Muniraja/FIN42330-Python-for-FDS-Group-Project.git
cd FIN42330-Python-for-FDS-Group-Project/Section_B
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp sample.env .env
open -e .env
```

Edit the two lines so each has a key after the `=`, save, then run:

```bash
python refresh_data.py
streamlit run app.py
```

The browser opens at http://localhost:8501. Stop the server with `Ctrl + C`.

### Windows (PowerShell)

```powershell
git clone https://github.com/23Muniraja/FIN42330-Python-for-FDS-Group-Project.git
cd FIN42330-Python-for-FDS-Group-Project\Section_B
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item sample.env .env
notepad .env
```

If activation is blocked ("running scripts is disabled"), run this once and activate again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

After saving the keys in Notepad:

```powershell
python refresh_data.py
streamlit run app.py
```

### Windows (Command Prompt)

```cmd
git clone https://github.com/23Muniraja/FIN42330-Python-for-FDS-Group-Project.git
cd FIN42330-Python-for-FDS-Group-Project\Section_B
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
copy sample.env .env
notepad .env
```

After saving the keys:

```cmd
python refresh_data.py
streamlit run app.py
```

> **Every time after that:** open a terminal in `Section_B`, activate the environment (`source .venv/bin/activate`, `.\.venv\Scripts\Activate.ps1`, or `.venv\Scripts\activate.bat`) and run `streamlit run app.py`.
>
> **After updating any files, stop the server (`Ctrl + C`) and start it again.** A server left running can mix old and new code and show errors like `KeyError: 'brand_tint'`.

---

## 4. Configuration and usage

Run from `Section_B/`, in this order:

| Step | Command | What it does |
|---|---|---|
| 1 | `python refresh_data.py` | Saves backup prices, news and quotes into `data/` (needs internet). Without a Finnhub key it saves prices only. |
| 2 | `streamlit run app.py` | Starts the website. |
| 3 | `python -m pytest tests -q` | Runs the automated tests (optional; no API keys needed). |

**Environment variables** (in `.env`, template in `sample.env`; `.env` is git-ignored, never commit real keys):

| Variable | Required | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | For AI features | Portfolio chat, Ask AI, headline sentiment |
| `FINNHUB_API_KEY` | For live news and quotes | Market Sentiment page and `refresh_data.py` |
| `GEMINI_MODEL` | No | Overrides the default model, `gemini-3.5-flash-lite` |

**Other settings**
- `.streamlit/config.toml`: theme colours, font and corner radius for light and dark mode.
- `utils/config.py`: the 11 ETFs and 9 sector groups, the 5 risk levels (risk aversion and cash share), sector weight limits (2% minimum, 25% maximum), chart colours, `APP_VERSION`.

**Sharing reviews through GitHub.** A review left on **Reviews & updates** is saved as its own file in `reviews/`. To share it: `git pull`, then `git add reviews`, `git commit -m "Review from <your name>"`, `git push`. See `reviews/README.md`.

### Verify it worked

| Check | Expected result |
|---|---|
| `python -m pytest tests -q` | `137 passed` |
| `python refresh_data.py` | `Sector prices: <n> months saved (...)` (about 100 months), then news and quotes lines if a Finnhub key is set |
| `streamlit run app.py` | Browser opens the Pennywise home page at http://localhost:8501 |
| Sidebar, "Service status" | `✔ Gemini AI key found` and `✔ Finnhub news key found` |
| Market Sentiment page | "Source: Finnhub, live" and today's sector moves |
| Build my profile → answer all 10 questions → unlock | A portfolio with a risk level, a split chart and a chat box |

The full manual test checklist is in `section-b-decisions.md` (§12).

---

## 5. Troubleshooting

| Problem | Fix |
|---|---|
| `command not found: python` (macOS) | Use `python3` before the environment is active; after `source .venv/bin/activate`, `python` works. |
| `'python' is not recognized` (Windows) | Use `py -m venv .venv`. If the Microsoft Store opens, turn off the "python.exe" app alias in Settings → Apps → Advanced app settings → App execution aliases. |
| PowerShell: "running scripts is disabled" | `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`, then activate again; or use Command Prompt with `.venv\Scripts\activate.bat`. |
| `pip` installs into the wrong Python (for example conda) | Activate `.venv` first and use `python -m pip install ...`. |
| My portfolio or Markets says stock data isn't available | The first visit downloads the prices of the 18 sample stocks (a few seconds); later visits use the saved copies in `data/`. With no internet and no saved copy, run `python refresh_data.py` once while online. The stock lists come from `reference_data/` (saved in the repository). |
| Company news says "no Finnhub key" | Put `FINNHUB_API_KEY` in `.env`. The free plan allows 60 requests a minute, so loading the news of 45 stocks takes about a minute. |
| `streamlit: command not found` | The environment is not active or packages are not installed: activate `.venv` and run `pip install -r requirements.txt`. |
| `"theme.light.base" is not a valid config option`, or a wrong-looking theme | Streamlit is older than 1.68: `pip install -U "streamlit>=1.68,<2"`. |
| `KeyError: 'brand_tint'` or other odd errors after updating files | Stop the server (`Ctrl + C`) and start it again. |
| `.env` is not visible | It is hidden. macOS Finder: `Cmd + Shift + .`. Windows Explorer: View → Show → Hidden items. |
| "Gemini key rejected" or "No Gemini key found" | Check `.env` has a key right after `GEMINI_API_KEY=` (no spaces or quotes), then restart. |
| Yahoo Finance or Finnhub fails | Check your connection. The site uses the saved files in `data/`; run `python refresh_data.py` when online. |
| `Port 8501 is already in use` | Stop the other Streamlit, or run `streamlit run app.py --server.port 8502`. |
| Tests fail on a missing `data/sector_prices_monthly.csv` | Run `python refresh_data.py` first. |

---

## 6. Privacy

There is no sign-up. Everything a user enters stays in the browser session (`st.session_state`) and is deleted when the tab closes. Name and gender are never sent to the AI or used in a calculation. Saved to disk: reviews (only if someone leaves one) and the scores of public news headlines for the sentiment trend (`data/sentiment_history.csv`). Portfolio files are downloaded by the user and never stored.

---

## 7. Contributors and license

**Contributors:** Muniraja Meenatchi Sundaram, David Fernandes, Malavika P Ranjith, Anirudh Seshagiri.

**Contributing:** pull before you push, never commit `.env`, run `python -m pytest tests -q` before pushing code, and follow the steps in §0 of `section-b-decisions.md` (version number, `CHANGELOG.md`, update list, log).

**License:** [MIT](../LICENSE).
