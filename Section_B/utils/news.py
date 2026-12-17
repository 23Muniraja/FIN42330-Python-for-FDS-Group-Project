"""
Market news and prices from Finnhub, plus the sentiment table built with Pandas.

Finnhub's free plan covers market news and current quotes for US stocks/ETFs
(but not historical prices, which come from Yahoo Finance in portfolio.py).
Each successful download is saved in data/ so the page still works offline.
"""

from datetime import datetime, timezone

import pandas as pd
import requests

from utils.config import NEWS_CACHE, QUOTES_CACHE, SECTORS

FINNHUB_URL = "https://finnhub.io/api/v1"
TIMEOUT = 10  # seconds


class NewsUnavailable(Exception):
    """Raised when neither Finnhub nor a saved copy is available."""


def _finnhub_get(endpoint: str, key: str, **params) -> object:
    """One GET request to Finnhub with clear errors for the common problems."""
    response = requests.get(f"{FINNHUB_URL}/{endpoint}", params={**params, "token": key},
                            timeout=TIMEOUT)
    if response.status_code in (401, 403):
        raise NewsUnavailable("Finnhub rejected the API key (check FINNHUB_API_KEY in .env).")
    if response.status_code == 429:
        raise NewsUnavailable("Finnhub's limit of 60 requests a minute was reached; try again shortly.")
    response.raise_for_status()
    return response.json()


# ----------------------------------------------------------------------------
# News
# ----------------------------------------------------------------------------
def fetch_market_news(key: str, limit: int = 40) -> pd.DataFrame:
    """Latest general market news from Finnhub as a DataFrame."""
    items = _finnhub_get("news", key, category="general")
    if not items:
        raise NewsUnavailable("Finnhub returned no news.")
    df = pd.DataFrame(items)[["datetime", "headline", "source", "url"]]
    df["datetime"] = pd.to_datetime(df["datetime"], unit="s", utc=True)
    df = (df.dropna(subset=["headline"])
            .drop_duplicates(subset="headline")
            .sort_values("datetime", ascending=False)
            .head(limit)
            .reset_index(drop=True))
    return df


def load_news(key: str) -> tuple[pd.DataFrame, str]:
    """Live news if possible (and save it), otherwise the saved copy."""
    error = "no FINNHUB_API_KEY in .env"
    if key:
        try:
            df = fetch_market_news(key)
            df.to_csv(NEWS_CACHE, index=False)
            return df, f"Finnhub, live ({datetime.now(timezone.utc):%d %b %Y %H:%M} UTC)"
        except Exception as err:
            error = str(err)
    if NEWS_CACHE.exists():
        df = pd.read_csv(NEWS_CACHE, parse_dates=["datetime"])
        saved = df["datetime"].max()
        return df, f"saved copy from {saved:%d %b %Y} (live news unavailable: {error})"
    raise NewsUnavailable(f"Live news unavailable ({error}) and there is no saved copy yet.")


# ----------------------------------------------------------------------------
# Quotes (today's move for each sector ETF)
# ----------------------------------------------------------------------------
def fetch_quotes(key: str) -> pd.DataFrame:
    """Current price and today's % change for each sector ETF (11 calls, within the free limit)."""
    rows = []
    for ticker, info in SECTORS.items():
        q = _finnhub_get("quote", key, symbol=ticker)
        if not q or not q.get("c"):
            continue
        rows.append({"Ticker": ticker, "Sector": info["sector"], "Style": info["style"],
                     "Price ($)": q["c"], "Change today (%)": q.get("dp") or 0.0,
                     "Time": pd.to_datetime(q.get("t", 0), unit="s", utc=True)})
    if not rows:
        raise NewsUnavailable("Finnhub returned no quotes.")
    return pd.DataFrame(rows)


def load_quotes(key: str) -> tuple[pd.DataFrame, str]:
    error = "no FINNHUB_API_KEY in .env"
    if key:
        try:
            df = fetch_quotes(key)
            df.to_csv(QUOTES_CACHE, index=False)
            return df, "Finnhub, live"
        except Exception as err:
            error = str(err)
    if QUOTES_CACHE.exists():
        df = pd.read_csv(QUOTES_CACHE, parse_dates=["Time"])
        return df, f"saved copy from {df['Time'].max():%d %b %Y} (live quotes unavailable: {error})"
    raise NewsUnavailable(f"Live quotes unavailable ({error}) and there is no saved copy yet.")


# ----------------------------------------------------------------------------
# Back-up sentiment scorer (used only if the AI is unavailable)
# ----------------------------------------------------------------------------
POSITIVE_WORDS = {"gain", "gains", "rise", "rises", "rally", "rallies", "surge", "surges", "jump",
                  "jumps", "beat", "beats", "record", "growth", "strong", "up", "higher", "boost",
                  "upgrade", "profit", "soar", "soars", "rebound", "optimism", "recovery"}
NEGATIVE_WORDS = {"fall", "falls", "drop", "drops", "slump", "plunge", "plunges", "loss", "losses",
                  "miss", "misses", "weak", "down", "lower", "cut", "cuts", "downgrade", "fear",
                  "fears", "recession", "crash", "sell-off", "selloff", "lawsuit", "decline",
                  "declines", "warning", "layoffs", "tariff", "tariffs", "inflation"}


def word_count_sentiment(headline: str) -> float:
    """Very simple score: (positive words - negative words) / words found, between -1 and 1."""
    words = [w.strip(".,:;!?'\"()").lower() for w in str(headline).split()]
    pos = sum(w in POSITIVE_WORDS for w in words)
    neg = sum(w in NEGATIVE_WORDS for w in words)
    return 0.0 if pos + neg == 0 else (pos - neg) / (pos + neg)


def label(score: float) -> str:
    if score > 0.15:
        return "Positive"
    if score < -0.15:
        return "Negative"
    return "Neutral"


# ----------------------------------------------------------------------------
# Pandas aggregation
# ----------------------------------------------------------------------------
def sentiment_by_sector(scored: pd.DataFrame) -> pd.DataFrame:
    """Average sentiment and number of headlines for each sector."""
    table = (scored.groupby("sector")
                   .agg(avg_sentiment=("sentiment", "mean"),
                        headlines=("sentiment", "size"),
                        positive=("label", lambda s: (s == "Positive").sum()),
                        negative=("label", lambda s: (s == "Negative").sum()))
                   .sort_values("avg_sentiment")
                   .reset_index())
    return table
