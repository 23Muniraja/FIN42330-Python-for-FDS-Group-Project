"""
Market news and prices from Finnhub, plus the sentiment table built with Pandas.

Finnhub's free plan covers market news and current quotes for US stocks/ETFs
(but not historical prices, which come from Yahoo Finance in portfolio.py).
Each successful download is saved in data/ so the page still works offline.
"""

from datetime import datetime, timezone

import pandas as pd
import requests

from utils.config import (HEADLINES_SHOWN, MAJOR_SOURCES, NEWS_CACHE, QUOTES_CACHE, SECTORS,
                          SENTIMENT_HISTORY)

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
def keep_us_relevant(scored: pd.DataFrame, minimum: int = 5) -> tuple[pd.DataFrame, int]:
    """
    Keep only headlines the AI marked as mattering for US stocks (column "us").
    If fewer than `minimum` would be left, keep everything so the page is never empty.
    Returns (table, number of headlines dropped).
    """
    if "us" not in scored.columns:
        return scored, 0
    kept = scored[scored["us"].astype(bool)]
    if len(kept) < minimum:
        return scored, 0
    return kept.reset_index(drop=True), len(scored) - len(kept)


def select_display_headlines(scored: pd.DataFrame, n: int = HEADLINES_SHOWN,
                             major_sources: list[str] = MAJOR_SOURCES) -> pd.DataFrame:
    """
    The headlines to LIST on the page (the sentiment and the trend still use all of them):
    headlines from major sources first (newest first), then the most recent others, no duplicates, at most n.
    A source counts as major if its name contains one of `major_sources` (ignoring capitals), so
    "Bloomberg News" matches "Bloomberg". If fewer than n headlines exist, all are returned.
    """
    if scored.empty:
        return scored.copy()
    table = scored.copy()
    table["_when"] = pd.to_datetime(table["datetime"], utc=True)
    names = [m.lower() for m in major_sources]
    major = table["source"].astype(str).str.lower().map(lambda s: any(m in s for m in names))
    ordered = pd.concat([table[major].sort_values("_when", ascending=False),
                         table[~major].sort_values("_when", ascending=False)])
    ordered = ordered.drop_duplicates(subset="headline").head(n)
    return ordered.drop(columns="_when").reset_index(drop=True)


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


# ----------------------------------------------------------------------------
# 5-day sentiment trend (v1.2)
# Every scored headline is kept in data/sentiment_history.csv (headline text and score only,
# nothing about users). Daily averages are built from it with Pandas. The trend only grows as
# the site is used on different days: it describes recent sentiment, it does not forecast it.
# ----------------------------------------------------------------------------
HISTORY_COLUMNS = ["datetime", "headline", "sector", "sentiment", "method"]


def load_history() -> pd.DataFrame:
    if not SENTIMENT_HISTORY.exists():
        return pd.DataFrame(columns=HISTORY_COLUMNS)
    try:
        df = pd.read_csv(SENTIMENT_HISTORY)
        df["datetime"] = pd.to_datetime(df["datetime"], utc=True, format="mixed")
        return df
    except Exception:
        return pd.DataFrame(columns=HISTORY_COLUMNS)  # a damaged file shouldn't break the page


def save_to_history(scored: pd.DataFrame, method: str) -> int:
    """Add newly scored headlines to the history (skipping ones already saved). Returns how many were added."""
    new = scored[["datetime", "headline", "sector", "sentiment"]].copy()
    new["datetime"] = pd.to_datetime(new["datetime"], utc=True)
    new["method"] = method
    old = load_history()
    if not old.empty:
        new = new[~new["headline"].isin(set(old["headline"]))]
    if new.empty:
        return 0
    combined = pd.concat([old, new], ignore_index=True) if not old.empty else new
    try:
        tmp = SENTIMENT_HISTORY.with_suffix(".tmp")
        combined.to_csv(tmp, index=False)
        tmp.replace(SENTIMENT_HISTORY)
    except OSError:
        return 0  # e.g. a read-only folder: the page still works, the trend just doesn't grow
    return len(new)


def daily_sentiment(history: pd.DataFrame, days: int = 5, sectors: set[str] | None = None) -> pd.DataFrame:
    """Average sentiment per day (by headline publish date, UTC) for the last `days` days that have news."""
    if history.empty:
        return pd.DataFrame(columns=["date", "sentiment", "headlines", "rolling"])
    df = history if not sectors else history[history["sector"].isin(sectors)]
    daily = (df.assign(date=df["datetime"].dt.tz_convert("UTC").dt.date)
               .groupby("date").agg(sentiment=("sentiment", "mean"), headlines=("sentiment", "size"))
               .reset_index().sort_values("date").tail(days))
    daily["rolling"] = daily["sentiment"].rolling(3, min_periods=1).mean()  # 3-day rolling average
    daily["date"] = pd.to_datetime(daily["date"])
    return daily.reset_index(drop=True)


def trend_message(daily: pd.DataFrame, threshold: float = 0.1) -> tuple[str, str]:
    """Compare the latest day with the average of the earlier days in the window."""
    if len(daily) < 2:
        return ("Not enough days yet",
                "Only one day of headlines saved so far. Come back tomorrow and refresh to start the trend.")
    latest, earlier = daily["sentiment"].iloc[-1], daily["sentiment"].iloc[:-1].mean()
    change = latest - earlier
    n = len(daily) - 1
    if change > threshold:
        label = "Sentiment is improving"
    elif change < -threshold:
        label = "Sentiment is worsening"
    else:
        label = "Sentiment is steady"
    detail = (f"Latest day {latest:+.2f} vs {earlier:+.2f} on average over the previous {n} day"
              f"{'s' if n != 1 else ''} (change {change:+.2f}). This describes recent news, it is not a forecast.")
    return label, detail
