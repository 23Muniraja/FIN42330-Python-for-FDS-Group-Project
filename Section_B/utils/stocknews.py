"""
News sentiment for single stocks (v2 M6). Plain Python, no Streamlit.

Finnhub's free plan includes company news (checked on 18 Dec 2026: about 250 articles a week for a large stock,
60 requests a minute), so the headlines come from there. They are scored like the sector headlines: the AI scores
them in batches of 40 (utils/llm.score_headlines); if the AI is unavailable a simple word count is used and the
method is saved with the score. Scores are saved per stock in data/stock_sentiment.csv, a different file from the
sector history (utils/news.SENTIMENT_HISTORY), so the sector 5-day trend never changes because of stock news.

Cost control: news is fetched only for the stocks the user holds (not for all 500), a few headlines each, and only
when the user asks. It is shown next to the stock score; it is not part of the score.
"""

import time
from datetime import date, datetime, timedelta, timezone

import pandas as pd

from utils import news as sector_news
from utils.config import STOCK_SENTIMENT_FILE
from utils.stockdata import NOT_AVAILABLE, with_retries

HEADLINES_PER_STOCK = 5     # the newest few headlines of each stock
NEWS_DAYS = 7               # how far back to look when fetching
TREND_DAYS = 5              # the summary covers the last 5 days, like the sector trend
BATCH = 40                  # headlines per AI request (the same pattern as the sector headlines)
COLUMNS = ["ticker", "datetime", "headline", "source", "sentiment", "method"]


def fetch_company_news(symbol: str, key: str, today: date | None = None, get=sector_news._finnhub_get) -> pd.DataFrame:
    """The newest headlines about one stock from Finnhub (empty table if there are none)."""
    end = today or date.today()
    items = get("company-news", key, symbol=symbol, **{"from": (end - timedelta(days=NEWS_DAYS)).isoformat(),
                                                       "to": end.isoformat()})
    if not items:
        return pd.DataFrame(columns=["ticker", "datetime", "headline", "source"])
    df = pd.DataFrame(items)
    df = df.assign(ticker=symbol, datetime=pd.to_datetime(df["datetime"], unit="s", utc=True))
    df = (df.dropna(subset=["headline"]).drop_duplicates(subset="headline")
            .sort_values("datetime", ascending=False).head(HEADLINES_PER_STOCK))
    return df[["ticker", "datetime", "headline", "source"]].reset_index(drop=True)


def collect_news(tickers: list[str], key: str, fetch=fetch_company_news, pause: float = 1.1,
                 sleep=time.sleep) -> tuple[pd.DataFrame, list[str]]:
    """
    Headlines for several stocks, one request each, no faster than Finnhub's 60 a minute (a pause between requests).
    A stock whose request fails is skipped and listed. Returns (headlines, tickers that failed).
    """
    frames, failed = [], []
    for i, t in enumerate(tickers):
        try:
            frames.append(with_retries(lambda t=t: fetch(t, key), waits=(2, 5), sleep=sleep))
        except Exception:
            failed.append(t)
        if i < len(tickers) - 1:
            sleep(pause)
    frames = [f for f in frames if not f.empty]
    return (pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["ticker", "datetime", "headline", "source"]),
            failed)


def score_headlines_in_batches(headlines: list[str], scorer, batch: int = BATCH) -> tuple[list[float], str]:
    """
    A score from -1 to 1 for every headline, 40 at a time. If the AI cannot answer for a batch, a simple word count
    is used for that batch. Returns (scores, method) where method is "Gemini", "word count" or "mixed".
    """
    scores, used = [], set()
    for i in range(0, len(headlines), batch):
        chunk = headlines[i:i + batch]
        answer, error = scorer(chunk)
        by_id = {a["id"]: a["sentiment"] for a in answer} if answer and not error else {}
        if len(by_id) == len(chunk):
            scores += [by_id[j] for j in range(len(chunk))]
            used.add("Gemini")
        else:
            scores += [sector_news.word_count_sentiment(h) for h in chunk]
            used.add("word count")
    return scores, ("mixed" if len(used) > 1 else (used.pop() if used else "Gemini"))


def score_stock_news(headlines: pd.DataFrame, scorer) -> pd.DataFrame:
    """Add a sentiment and the method to every headline."""
    if headlines.empty:
        return pd.DataFrame(columns=COLUMNS)
    scores, method = score_headlines_in_batches(list(headlines["headline"]), scorer)
    return headlines.assign(sentiment=scores, method=method)[COLUMNS]


def load_stock_scores(path=None) -> pd.DataFrame:
    path = path or STOCK_SENTIMENT_FILE
    if not path.exists():
        return pd.DataFrame(columns=COLUMNS)
    try:
        df = pd.read_csv(path)
        df["datetime"] = pd.to_datetime(df["datetime"], utc=True, format="mixed")
        return df
    except Exception:
        return pd.DataFrame(columns=COLUMNS)           # a damaged file never breaks the page


def save_stock_scores(scored: pd.DataFrame, path=None) -> int:
    """Add newly scored headlines (skipping ones already saved for that stock). Returns how many were added."""
    path = path or STOCK_SENTIMENT_FILE
    if scored.empty:
        return 0
    old = load_stock_scores(path)
    new = scored.copy()
    if not old.empty:
        seen = set(zip(old["ticker"], old["headline"]))
        new = new[[(t, h) not in seen for t, h in zip(new["ticker"], new["headline"])]]
    if new.empty:
        return 0
    combined = pd.concat([old, new], ignore_index=True) if not old.empty else new
    try:
        tmp = path.with_suffix(".tmp")
        combined.to_csv(tmp, index=False)
        tmp.replace(path)
    except OSError:
        return 0
    return len(new)


def summarise(history: pd.DataFrame, tickers: list[str] | None = None, days: int = TREND_DAYS,
              now: datetime | None = None) -> pd.DataFrame:
    """
    Per stock: the average sentiment of its headlines from the last `days` days and how many there were.
    Stocks with no headline in that time are left out (the page then says "not available").
    """
    if history.empty:
        return pd.DataFrame(columns=["sentiment", "headlines", "latest"])
    now = now or datetime.now(timezone.utc)
    recent = history[history["datetime"] >= pd.Timestamp(now) - pd.Timedelta(days=days)]
    if tickers is not None:
        recent = recent[recent["ticker"].isin(tickers)]
    if recent.empty:
        return pd.DataFrame(columns=["sentiment", "headlines", "latest"])
    grouped = recent.sort_values("datetime", ascending=False).groupby("ticker")
    return pd.DataFrame({"sentiment": grouped["sentiment"].mean(), "headlines": grouped.size(),
                         "latest": grouped["headline"].first()})


def sentiment_text(value) -> str:
    """'▲ +0.35 positive', '▼ -0.40 negative', '■ 0.00 neutral' or 'not available' (a glyph as well as a word)."""
    if value is None or value != value:
        return NOT_AVAILABLE
    word = sector_news.label(value).lower()
    glyph = {"positive": "▲", "negative": "▼"}.get(word, "■")
    return f"{glyph} {value:+.2f} {word}"


def refresh(tickers: list[str], key: str, scorer, path=None, fetch=fetch_company_news, pause: float = 1.1,
            sleep=time.sleep) -> dict:
    """Fetch, score and save the news of these stocks. Returns {"added": n, "failed": [...], "method": text}."""
    headlines, failed = collect_news(tickers, key, fetch, pause, sleep)
    scored = score_stock_news(headlines, scorer)
    added = save_stock_scores(scored, path)
    return {"added": added, "failed": failed, "method": scored["method"].iloc[0] if not scored.empty else "none",
            "headlines": len(scored)}
