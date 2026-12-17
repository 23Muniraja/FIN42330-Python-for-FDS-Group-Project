# First Portfolio Guide – Section B (FIN42330)

An educational Streamlit website for beginner investors. Users fill in a short profile and a
10-question risk questionnaire. Python then turns the answers into a risk level and builds an
**example** portfolio (a cash share plus a split across the 11 US stock-market sectors) using
mean-variance optimisation. Google's **Gemini** AI explains the result in plain English, rates
today's **Finnhub** market news by sector, and answers beginner questions.

*Educational tool only. It does not give financial advice.*

## How to run

```bash
pip install -r requirements.txt
streamlit run app.py
```

Then open the address Streamlit prints (usually http://localhost:8501).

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

## Saved data (offline fallback)

Sector price history comes from Yahoo Finance (via `yfinance`), because Finnhub's free plan does
not include historical prices. To save offline backup copies of prices, news and quotes, run:

```bash
python refresh_data.py
```

## Folder structure

```
app.py               page navigation (start here)
views/               one file per page
  home.py            welcome page
  profile.py         profile form + 10-question questionnaire
  portfolio.py       risk level, sector split, past back-test, AI explanation
  sentiment.py       Finnhub news and quotes, AI sentiment by sector
  learn.py           sourced educational topics + Ask AI chat
utils/               logic, kept separate from the pages
  config.py          keys, sectors, risk levels, colours
  questionnaire.py   questions and scoring rules
  portfolio.py       data loading, optimiser, back-test (NumPy/Pandas/SciPy)
  llm.py             Gemini calls and system messages
  news.py            Finnhub requests and Pandas sentiment summary
  education.py       hand-written Learn content with sources
  charts.py          Matplotlib charts
  ui.py              sidebar, session state, cached loaders
refresh_data.py      saves backup data into data/
data/                saved data (created automatically)
```

## Privacy

There is no sign-up. Everything the user enters is kept only in the browser session
(`st.session_state`) and is deleted when the tab is closed. The user's name and gender are never
sent to the AI or used in any calculation.
