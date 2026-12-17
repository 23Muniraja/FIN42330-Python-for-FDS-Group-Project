"""
Shared settings for DAMM Hub: API keys, sector list, risk levels and chart colours.

Every other module imports from here, so a change (for example a new risk level
or a different Gemini model) only has to be made in one place.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# --- Website name ---------------------------------------------------------------
APP_NAME = "DAMM Hub"
APP_TAGLINE = "Investing and Learning"
APP_VERSION = "1.3"

# --- Paths -------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

PRICES_CACHE = DATA_DIR / "sector_prices_monthly.csv"
NEWS_CACHE = DATA_DIR / "news_cache.csv"
QUOTES_CACHE = DATA_DIR / "quotes_cache.csv"
REVIEWS_FILE = DATA_DIR / "reviews.json"
SENTIMENT_HISTORY = DATA_DIR / "sentiment_history.csv"  # scored headlines kept for the 5-day trend

# --- API keys (read from the .env file next to app.py) -----------------------
load_dotenv(BASE_DIR / ".env")


def get_gemini_key() -> str:
    """Return the Gemini API key, or an empty string if it is missing."""
    return os.getenv("GEMINI_API_KEY", "").strip()


def get_finnhub_key() -> str:
    """Return the Finnhub API key, or an empty string if it is missing."""
    return os.getenv("FINNHUB_API_KEY", "").strip()


# Cheapest current Gemini model by default; can be changed in .env
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "").strip() or "gemini-3.5-flash-lite"

# --- The 11 US sector ETFs used for the equity part of the portfolio ---------
# style: "Defensive" sectors tend to hold up better in downturns,
#        "Cyclical" sectors move more with the economy (Bodie, Kane & Marcus).
SECTORS = {
    "XLK": {"sector": "Technology", "style": "Cyclical"},
    "XLY": {"sector": "Consumer Discretionary", "style": "Cyclical"},
    "XLC": {"sector": "Communication Services", "style": "Cyclical"},
    "XLF": {"sector": "Financials", "style": "Cyclical"},
    "XLI": {"sector": "Industrials", "style": "Cyclical"},
    "XLE": {"sector": "Energy", "style": "Cyclical"},
    "XLB": {"sector": "Materials", "style": "Cyclical"},
    "XLRE": {"sector": "Real Estate", "style": "Cyclical"},
    "XLV": {"sector": "Health Care", "style": "Defensive"},
    "XLP": {"sector": "Consumer Staples", "style": "Defensive"},
    "XLU": {"sector": "Utilities", "style": "Defensive"},
}
SECTOR_NAMES = [v["sector"] for v in SECTORS.values()]

# XLC (the youngest ETF) started trading in June 2018, so all ETFs share data from July 2018
PRICE_START_DATE = "2018-07-01"

# --- Risk levels: questionnaire score -> risk aversion (lambda) and cash share ---
# Level 4 uses lambda = 3, the same value as Section A of the project.
RISK_LEVELS = {
    1: {"name": "Cautious", "lambda": 10, "cash": 0.30},
    2: {"name": "Careful", "lambda": 6, "cash": 0.20},
    3: {"name": "Balanced", "lambda": 4, "cash": 0.10},
    4: {"name": "Growth", "lambda": 3, "cash": 0.05},
    5: {"name": "Adventurous", "lambda": 1, "cash": 0.00},  # v1.3: was 2; 1 makes level 5 clearly bolder
}
MAX_SECTOR_WEIGHT = 0.25  # no single sector gets more than 25% of the equity part
MIN_SECTOR_WEIGHT = 0.02  # every sector keeps at least 2% of the equity part (real diversification)

# --- Chart colours (validated colour-blind-safe palette) -----------------------
COLOURS = {
    "Defensive": "#257de0",   # blue
    "Cyclical": "#f47230",    # orange
    "Cash": "#00b894",        # aqua
    "positive": "#257de0",    # diverging pair for sentiment: blue = positive
    "negative": "#ec4647",    #                               red  = negative
    "neutral": "#c2c2c2",
    "brand": "#245b70",       # DAMM Hub teal (design option C, "Calm Clarity")
    "brand_dark": "#12313a",  # headings
    "brand_tint": "#d5e9ec",  # soft teal panels
    "check": "#3f9a6e",       # green tick circles
    "band": "#9cc5f2",        # light blue for ranges in charts
    "text": "#191919",
    "text_secondary": "#666666",
    "grid": "#e7e7e7",
    "axis": "#c2c2c2",
}

DISCLAIMER = (
    "**Educational purposes only.** This website explains investing ideas using an "
    "example portfolio. It is not financial advice and does not recommend that you "
    "buy or sell anything. Past performance does not predict future returns, and "
    "you could get back less than you invest."
)
