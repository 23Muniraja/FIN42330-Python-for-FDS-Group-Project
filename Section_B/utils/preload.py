"""
Background preloading of the slow, profile-independent data (v1.9).

Some pages need slow data that does not depend on the visitor's answers: today's sector prices, the latest
news and its AI scores (Market Sentiment), and the sector price history (My portfolio, Portfolio manager, Learn).
`warm(key)` starts all of them in a background thread as soon as someone opens the site, so the data is
usually ready by the time they click those pages, while they are still answering their profile questions.

How it works: each slow job has a small shared cache (a "slot") that remembers the running or finished job
for a while (its time-to-live). Asking for the same thing twice never starts a second job; the second
caller just waits for the first one. A failed job is forgotten, so the next ask tries again. This file has
no Streamlit code in it, so it is safe to use from a background thread (and easy to test).
"""

import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor

from utils.llm import gemini_available, score_headlines
from utils.news import load_news, load_quotes
from utils.portfolio import group_returns, load_prices, monthly_returns

_POOL = ThreadPoolExecutor(max_workers=4, thread_name_prefix="pennywise-preload")


class _Slot:
    """Shared cache of running or finished jobs for one function, keyed by its argument."""

    def __init__(self, fn, ttl: float, usable=lambda result: True):
        self.fn, self.ttl, self.usable = fn, ttl, usable   # usable(result) False = do not keep it (retry next time)
        self._jobs: dict = {}                # argument -> (future, start time)
        self._lock = threading.Lock()

    def start(self, arg) -> Future:
        """Return the job for `arg`, starting it if there is none, or it failed, or it is too old."""
        with self._lock:
            job = self._jobs.get(arg)
            if job:
                future, started = job
                running = not future.done()
                fresh = (future.done() and not future.exception() and self.usable(future.result())
                         and time.time() - started < self.ttl)
                if running or fresh:
                    return future
            future = _POOL.submit(self.fn, arg)
            self._jobs[arg] = (future, time.time())
            return future

    def get(self, arg):
        """The result for `arg`; waits if the job is still running; raises if the job failed."""
        return self.start(arg).result()

    def clear(self):
        with self._lock:
            self._jobs.clear()


_quotes = _Slot(load_quotes, ttl=5 * 60)
_prices = _Slot(lambda _unused: load_prices(), ttl=6 * 3600)
_news = _Slot(load_news, ttl=15 * 60)
# an AI answer that failed (scores is None) is not kept, so a short Google outage does not last 15 minutes
_scores = _Slot(lambda headlines: score_headlines(list(headlines)), ttl=15 * 60, usable=lambda r: r[0] is not None)


def _stock_bundle(_unused):
    """Stock prices, SOFR, fundamentals and the stock scores (utils/stockscore.py). Slow the first time (about half a
    minute), then quick because every download has a saved copy in data/."""
    from utils.stockscore import load_bundle
    sector_prices, _source = _prices.get("")
    return load_bundle(group_returns(monthly_returns(sector_prices)))


_stocks = _Slot(_stock_bundle, ttl=6 * 3600)


def stocks():
    """The stock bundle (scores, picks, prices, SOFR, sources). Raises DataUnavailable / FileNotFoundError if it can't be built."""
    return _stocks.get("")


def quotes(key: str):
    """(quotes table, source text) for today's sector moves."""
    return _quotes.get(key)


def prices():
    """(month-end prices of the sector ETFs, source text)."""
    return _prices.get("")


def news(key: str):
    """(news table, source text) for the latest market headlines."""
    return _news.get(key)


def scores(headlines: tuple):
    """(list of AI scores or None, error text or None) for these headlines."""
    return _scores.get(tuple(headlines))


def clear():
    """Forget everything (the Refresh button on the Market Sentiment page)."""
    for slot in (_quotes, _prices, _news, _scores, _stocks):
        slot.clear()


_warm_lock = threading.Lock()
_warm_thread: threading.Thread | None = None


def warm(key: str) -> bool:
    """Start loading the Market Sentiment data in the background. Returns False if a warm-up is already running.
    Never raises: a failure here just means the page loads the data itself when it is opened."""
    global _warm_thread
    with _warm_lock:
        if _warm_thread and _warm_thread.is_alive():
            return False

        def work():
            try:
                _quotes.start(key)                       # these three download side by side
                _prices.start("")
                _stocks.start("")                        # waits for the sector prices inside its own job
                table, _source = _news.get(key)
                if gemini_available():
                    _scores.get(tuple(table["headline"]))
                _prices.get("")
            except Exception:
                pass

        _warm_thread = threading.Thread(target=work, name="pennywise-warm", daemon=True)
        _warm_thread.start()
        return True
