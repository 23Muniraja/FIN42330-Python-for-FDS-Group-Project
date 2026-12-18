"""
Stock data layer (v2, milestone 1): prices, the risk-free rate, beta and fundamentals.
Plain Python, no Streamlit. Everything is saved in data/ so the site still works offline.

Sources
    * Monthly prices (single stocks, ^GSPC = S&P 500, the sector ETFs): Yahoo Finance via yfinance, from Jul 2018.
    * Risk-free rate: SOFR from the New York Fed's public API (markets.newyorkfed.org), converted to monthly.
    * P/E, debt-to-equity and return on equity: Yahoo Finance via yfinance. If one is missing it is shown as
      "not available"; a value is never guessed.
    * Beta is computed here from 60 monthly returns against ^GSPC. yfinance's own "beta" field is not used.
    * Finnhub is not used in this module: its free plan is for quotes and news, not for these data (see utils/news.py).
Every download is retried with a growing wait; if it still fails, the saved copy is used and the page is told.
"""

import time
from datetime import date

import numpy as np
import pandas as pd
import requests

from utils.config import (FUNDAMENTALS_CACHE, PRICE_START_DATE, SOFR_CACHE, STOCK_PRICES_CACHE)
from utils.portfolio import DataUnavailable

MARKET_TICKER = "^GSPC"
BETA_MONTHS = 60          # months of returns used for beta
BETA_MIN_MONTHS = 36      # fewer than 3 years of monthly returns and beta is "not available"
NOT_AVAILABLE = "not available"
RETRY_WAITS = (2, 5, 10)  # seconds to wait before retry 1, 2, 3 (so up to 4 tries)
FUNDAMENTALS_MAX_AGE_DAYS = 7
SOFR_URL = "https://markets.newyorkfed.org/api/rates/secured/sofr/search.json"


# ----------------------------------------------------------------------------
# Retries (rate limits and short outages)
# ----------------------------------------------------------------------------
def with_retries(job, waits: tuple = RETRY_WAITS, sleep=time.sleep):
    """Run job(); on any error wait and try again (backoff). Raises the last error if every try fails."""
    for i in range(len(waits) + 1):
        try:
            return job()
        except Exception:
            if i == len(waits):
                raise
            sleep(waits[i])


# ----------------------------------------------------------------------------
# Monthly prices
# ----------------------------------------------------------------------------
def download_stock_prices(tickers: list[str]) -> pd.DataFrame:
    """Month-end adjusted prices from Jul 2018 for the tickers plus ^GSPC. Unfinished current month is dropped."""
    import yfinance as yf

    wanted = list(dict.fromkeys([MARKET_TICKER, *tickers]))
    raw = yf.download(wanted, start=PRICE_START_DATE, interval="1mo", auto_adjust=True, progress=False)
    if raw is None or raw.empty:
        raise DataUnavailable("Yahoo Finance returned no data.")
    prices = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw[["Close"]].rename(columns={"Close": wanted[0]})
    prices = prices.dropna(how="all")
    today = pd.Timestamp.today()
    if prices.index[-1].year == today.year and prices.index[-1].month == today.month:
        prices = prices.iloc[:-1]
    if MARKET_TICKER not in prices.columns or prices[MARKET_TICKER].isna().all():
        raise DataUnavailable("Downloaded price data has no S&P 500 column.")
    return prices


def load_stock_prices(tickers: list[str], cache=None, downloader=download_stock_prices,
                      sleep=time.sleep) -> tuple[pd.DataFrame, str]:
    """
    Live download (with retries) saved into the cache file, which keeps every ticker ever downloaded.
    If the download fails, the saved copy is used. Returns (prices for the tickers plus ^GSPC, source note).
    """
    cache = cache or STOCK_PRICES_CACHE
    wanted = list(dict.fromkeys([MARKET_TICKER, *tickers]))
    saved = pd.read_csv(cache, index_col=0, parse_dates=True) if cache.exists() else pd.DataFrame()
    try:
        fresh = with_retries(lambda: downloader(wanted), sleep=sleep)
        merged = fresh.combine_first(saved) if not saved.empty else fresh
        merged = merged.sort_index()
        merged.to_csv(cache)
        have = [t for t in wanted if t in merged.columns]
        return merged[have], f"Yahoo Finance (downloaded live, up to {fresh.index[-1]:%b %Y})"
    except Exception as err:
        have = [t for t in wanted if t in saved.columns]
        if MARKET_TICKER in have and len(have) > 1:
            return saved[have], (f"saved copy in data/ (up to {saved.index[-1]:%b %Y}); the live download failed")
        raise DataUnavailable("Couldn't download stock prices and there is no saved copy for them.") from err


def stock_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Simple monthly returns, R_t = P_t / P_{t-1} - 1 (gaps are not filled)."""
    return prices.pct_change(fill_method=None)


# ----------------------------------------------------------------------------
# SOFR: the risk-free rate
# ----------------------------------------------------------------------------
def fetch_sofr(start: str = PRICE_START_DATE, end: str | None = None) -> pd.Series:
    """Daily SOFR in percent a year from the NY Fed (one request per year, to keep answers small)."""
    end_date = pd.Timestamp(end or date.today())
    rows = []
    for year in range(pd.Timestamp(start).year, end_date.year + 1):
        a = max(pd.Timestamp(start), pd.Timestamp(year=year, month=1, day=1))
        b = min(end_date, pd.Timestamp(year=year, month=12, day=31))
        answer = requests.get(SOFR_URL, params={"startDate": f"{a:%Y-%m-%d}", "endDate": f"{b:%Y-%m-%d}"}, timeout=20)
        answer.raise_for_status()
        rows += [(r["effectiveDate"], float(r["percentRate"])) for r in answer.json().get("refRates", [])
                 if r.get("type") == "SOFR" and r.get("percentRate") is not None]
    if not rows:
        raise DataUnavailable("The NY Fed returned no SOFR rates.")
    series = pd.Series({pd.Timestamp(d): v for d, v in rows}, name="SOFR").sort_index()
    return series[~series.index.duplicated()]


def load_sofr(cache=None, fetcher=fetch_sofr, sleep=time.sleep) -> tuple[pd.Series, str]:
    """Daily SOFR (percent a year) and a source note. On failure the last saved rates are used and the note says so."""
    cache = cache or SOFR_CACHE
    try:
        series = with_retries(fetcher, sleep=sleep)
        series.to_frame().to_csv(cache)
        return series, f"NY Fed SOFR (downloaded live, latest {series.index[-1]:%d %b %Y}: {series.iloc[-1]:.2f}%)"
    except Exception as err:
        if cache.exists():
            saved = pd.read_csv(cache, index_col=0, parse_dates=True)["SOFR"]
            return saved, (f"saved SOFR in data/ (latest {saved.index[-1]:%d %b %Y}: {saved.iloc[-1]:.2f}%); "
                           "the live download failed")
        raise DataUnavailable("Couldn't get SOFR and there is no saved copy.") from err


def annual_to_monthly(percent_a_year: float) -> float:
    """4.0 (% a year) -> 0.00327 a month: (1 + r)^(1/12) - 1."""
    return (1 + percent_a_year / 100) ** (1 / 12) - 1


def sofr_monthly(daily: pd.Series) -> pd.Series:
    """
    Monthly risk-free return for each calendar month: the month's average daily SOFR, converted to monthly.
    The index is the first day of the month, like the price data, so it lines up with monthly returns.
    """
    by_month = daily.groupby(daily.index.to_period("M")).mean()
    out = by_month.map(annual_to_monthly)
    out.index = out.index.to_timestamp()
    out.name = "rf"
    return out


def mean_rf(return_index: pd.Index, rf_monthly: pd.Series) -> float:
    """The average monthly risk-free return over the months of a return table (for the optimiser)."""
    return float(align_rf(return_index, rf_monthly).mean())


def align_rf(return_index: pd.Index, rf_monthly: pd.Series) -> pd.Series:
    """The risk-free return for each return date; months after the last known SOFR use the last known value."""
    return rf_monthly.reindex(return_index.union(rf_monthly.index)).ffill().reindex(return_index)


# ----------------------------------------------------------------------------
# Beta (computed here, not taken from yfinance)
# ----------------------------------------------------------------------------
def beta(stock: pd.Series, market: pd.Series, months: int = BETA_MONTHS, min_months: int = BETA_MIN_MONTHS):
    """
    Beta = Cov(stock, market) / Var(market) over the last `months` monthly returns that both have.
    Returns None ("not available") if there are fewer than `min_months` months in common.
    """
    both = pd.concat([stock, market], axis=1, join="inner").dropna().tail(months)
    if len(both) < min_months:
        return None
    var = float(np.var(both.iloc[:, 1], ddof=1))
    if var <= 0:
        return None
    return float(np.cov(both.iloc[:, 0], both.iloc[:, 1], ddof=1)[0, 1] / var)


def betas(returns: pd.DataFrame, market_col: str = MARKET_TICKER) -> dict:
    """Beta of every column against the market column (None where there is not enough data)."""
    return {c: beta(returns[c], returns[market_col]) for c in returns.columns if c != market_col}


# ----------------------------------------------------------------------------
# Fundamentals: P/E, debt-to-equity, return on equity
# ----------------------------------------------------------------------------
FUND_COLUMNS = ["pe", "debt_to_equity", "roe"]


def _positive_number(value):
    """A usable positive number, else None (missing, text, NaN, zero or negative: a loss-making firm has no P/E)."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return v if np.isfinite(v) and v > 0 else None


def _number(value):
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return v if np.isfinite(v) else None


def fetch_fundamentals(ticker: str) -> dict:
    """P/E (trailing), debt-to-equity (Yahoo gives it in percent, e.g. 84 = 0.84) and return on equity (a fraction)."""
    import yfinance as yf

    info = with_retries(lambda: yf.Ticker(ticker).info) or {}
    return {"pe": _positive_number(info.get("trailingPE")),
            "debt_to_equity": _number(info.get("debtToEquity")),
            "roe": _number(info.get("returnOnEquity"))}


def load_fundamentals(tickers: list[str], cache=None, fetcher=fetch_fundamentals, today: date | None = None,
                      pause: float = 0.05, sleep=time.sleep, workers: int = 8) -> tuple[pd.DataFrame, str]:
    """
    A table (index = ticker; columns pe, debt_to_equity, roe; NaN = not available). Saved rows younger than a week
    are reused; others are fetched side by side (8 at a time, with a short pause). If a fetch fails, the
    older saved row is kept and the note says so.
    """
    cache = cache or FUNDAMENTALS_CACHE
    today = today or date.today()
    saved = pd.read_csv(cache, index_col=0, parse_dates=["fetched"]) if cache.exists() else pd.DataFrame(
        columns=[*FUND_COLUMNS, "fetched"])
    todo = []
    for t in tickers:
        row = saved.loc[t] if t in saved.index else None
        if row is None or (pd.Timestamp(today) - row["fetched"]).days >= FUNDAMENTALS_MAX_AGE_DAYS:
            todo.append(t)

    def one(t):
        try:
            values = fetcher(t)
            sleep(pause)                      # a short pause per stock keeps within the rate limit
            return t, values, None
        except Exception as err:
            return t, None, err

    failed, fetched_any = [], False
    if todo:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            results = list(pool.map(one, todo))
        for t, values, err in results:         # written one by one here, so the table is only touched by this thread
            if err is not None:
                failed.append(t)
                continue
            saved.loc[t, FUND_COLUMNS] = [values.get(c) if values.get(c) is not None else np.nan for c in FUND_COLUMNS]
            saved.loc[t, "fetched"] = pd.Timestamp(today)
            fetched_any = True
    if fetched_any:
        saved.to_csv(cache)
    have = [t for t in tickers if t in saved.index]
    table = saved.reindex(tickers)[FUND_COLUMNS].astype(float)
    if failed:
        note = (f"Yahoo Finance; {len(failed)} stock(s) could not be refreshed"
                + (" (saved values used)" if any(t in have for t in failed) else " (no saved values)"))
    else:
        note = "Yahoo Finance (saved in data/ for a week)"
    return table, note


def format_metric(value, kind: str = "number") -> str:
    """Text for the screen. A missing value is always "not available", never a guess."""
    if value is None or (isinstance(value, float) and not np.isfinite(value)):
        return NOT_AVAILABLE
    if kind == "pe":
        return f"{value:.1f}"
    if kind == "pct":
        return f"{value:.1%}"
    return f"{value:.2f}"
