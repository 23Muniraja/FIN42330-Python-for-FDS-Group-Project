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
APP_VERSION = "1.6"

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

# --- v1.5: the 11 ETFs are combined into 9 sector GROUPS, and the portfolio is built on the groups ---
# Each group's monthly return is the equal-weighted average of its ETFs. Consumer Staples (defensive)
# and Consumer Discretionary (cyclical) stay separate so the defensive/cyclical split still holds.
# Pharmaceutical companies are already part of Health Care (XLV).
GROUPS = {
    "TECH": {"sector": "Technology & Communication", "style": "Cyclical", "etfs": ["XLK", "XLC"]},
    "INDM": {"sector": "Industrials & Materials", "style": "Cyclical", "etfs": ["XLI", "XLB"]},
    "DISC": {"sector": "Consumer Discretionary", "style": "Cyclical", "etfs": ["XLY"]},
    "FIN": {"sector": "Financials", "style": "Cyclical", "etfs": ["XLF"]},
    "ENRG": {"sector": "Energy", "style": "Cyclical", "etfs": ["XLE"]},
    "REAL": {"sector": "Real Estate", "style": "Cyclical", "etfs": ["XLRE"]},
    "HLTH": {"sector": "Health Care", "style": "Defensive", "etfs": ["XLV"]},
    "STAP": {"sector": "Consumer Staples", "style": "Defensive", "etfs": ["XLP"]},
    "UTIL": {"sector": "Utilities", "style": "Defensive", "etfs": ["XLU"]},
}
GROUP_NAMES = [g["sector"] for g in GROUPS.values()]
ETF_TO_GROUP = {etf: gid for gid, g in GROUPS.items() for etf in g["etfs"]}
SECTOR_TO_GROUP_NAME = {SECTORS[etf]["sector"]: GROUPS[gid]["sector"] for etf, gid in ETF_TO_GROUP.items()}


def to_group_name(sector_name: str) -> str:
    """Map one of the 11 sector names (e.g. 'Materials') to its group ('Industrials & Materials')."""
    return SECTOR_TO_GROUP_NAME.get(sector_name, sector_name)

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

# Dark-mode versions (v1.6). Custom CSS uses the CSS light-dark() function with COLOURS / DARK_COLOURS,
# so it switches instantly; charts pick their palette from the current theme (utils/charts.py).
DARK_COLOURS = {
    **COLOURS,
    "Defensive": "#4d96ec", "Cyclical": "#f58a4e", "Cash": "#1fc9a5",
    "positive": "#4d96ec", "negative": "#f06566", "neutral": "#7d8b90",
    "brand": "#5fb3c9", "brand_dark": "#e6f0f2", "brand_tint": "#14262b", "check": "#3fb07c",
    "band": "#2f5578", "text": "#e6f0f2", "text_secondary": "#a9c0c6", "grid": "#26363b", "axis": "#4a5d63",
}
SURFACE = {"light": "#ffffff", "dark": "#18272b"}   # card backgrounds

DISCLAIMER = (
    "**Educational purposes only.** This website explains investing ideas using an "
    "example portfolio. It is not financial advice and does not recommend that you "
    "buy or sell anything. Past performance does not predict future returns, and "
    "you could get back less than you invest."
)
