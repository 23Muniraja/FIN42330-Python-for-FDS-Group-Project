"""
Shared settings for Pennywise: API keys, sector list, risk levels and chart colours.

Every other module imports from here, so a change (for example a new risk level
or a different Gemini model) only has to be made in one place.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# --- Website name ---------------------------------------------------------------
APP_NAME = "Pennywise"
APP_TAGLINE = "Investing and Learning"
APP_VERSION = "2.1"

# --- Paths -------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

PRICES_CACHE = DATA_DIR / "sector_prices_monthly.csv"
NEWS_CACHE = DATA_DIR / "news_cache.csv"
QUOTES_CACHE = DATA_DIR / "quotes_cache.csv"
REVIEWS_FILE = DATA_DIR / "reviews.json"
SENTIMENT_HISTORY = DATA_DIR / "sentiment_history.csv"  # scored headlines kept for the 5-day trend
# v2 stock data (saved copies, not committed; see utils/stockdata.py)
STOCK_PRICES_CACHE = DATA_DIR / "stock_prices_monthly.csv"   # monthly prices of single stocks, ^GSPC and sector ETFs
SOFR_CACHE = DATA_DIR / "sofr_daily.csv"                      # daily SOFR (percent a year) from the NY Fed
FUNDAMENTALS_CACHE = DATA_DIR / "fundamentals_cache.csv"      # P/E, debt-to-equity, ROE per stock
STOCK_SENTIMENT_FILE = DATA_DIR / "stock_sentiment.csv"       # scored company headlines (kept apart from the sector history)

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

# --- Colours: v1.10 "photo-led" palette, used on every page (see DESIGN.md) -------------------
# Chart roles use the colour-blind-safe Okabe-Ito hues and are always paired with a label.
# Gains / losses are blue vs vermilion with an up / down triangle, never red vs green.
# Text is at least 4.5:1 on its background; chart marks, borders and focus rings at least 3:1.
COLOURS = {
    "Defensive": "#0072B2",   # Deep Water Blue
    "Cyclical": "#D55E00",    # Buoy Vermilion
    "Cash": "#009E73",        # Tide Pool
    "positive": "#0072B2",    # sentiment / gains: Deep Water Blue (with ▲)
    "negative": "#D55E00",    #                    losses: Buoy Vermilion (with ▼)
    "neutral": "#6b7885",     # slate grey
    "brand": "#2f6db5",       # action blue: buttons, links, focus ring
    "on_brand": "#ffffff",    # text on an action-blue button
    "brand_dark": "#14213d",  # navy ink: headings
    "brand_tint": "#e3edf8",  # soft blue: selected-answer fill, hover
    "check": "#2f6db5",       # tick circles
    "band": "#b3d4e8",        # light blue for ranges in charts
    "warning": "#9c3d1a",     # Rust Buoy: warning / error text
    "text": "#14213d",        # navy ink: body text
    "text_secondary": "#4a5560",  # muted text
    "grid": "#e2e8ee",
    "axis": "#6b7885",        # borders and axis lines (3:1)
    "eyebrow": "#5b6772",     # small label above a headline
    "card_border": "#d6dde0", # 0.5px card outline (decorative: the photo and text already bound the card)
}

# Dark-mode versions. Custom CSS uses the CSS light-dark() function with COLOURS / DARK_COLOURS,
# so it switches instantly; charts pick their palette from the current theme (utils/charts.py).
DARK_COLOURS = {
    **COLOURS,
    "Defensive": "#56B4E9", "Cyclical": "#E69F00", "Cash": "#009E73",   # Sky Water, Lantern Orange, Tide Pool
    "positive": "#56B4E9", "negative": "#E69F00", "neutral": "#5f7f88",
    "brand": "#7fb2ea", "on_brand": "#0f1a1d", "brand_dark": "#e6f0f2", "brand_tint": "#1d3550",
    "check": "#7fb2ea", "band": "#1f4a66", "warning": "#f0a37a",
    "text": "#e6f0f2", "text_secondary": "#b4c2c8", "grid": "#26363b", "axis": "#5f7f88",
    "eyebrow": "#9fb6bc", "card_border": "#3a4f56",
}
# Home-page names for the same colours (one palette, two names, so they can never drift apart)
for _palette in (COLOURS, DARK_COLOURS):
    _palette.update(ink=_palette["brand_dark"], action=_palette["brand"],
                    on_action=_palette["on_brand"], muted=_palette["text_secondary"])
SURFACE = {"light": "#ffffff", "dark": "#18272b"}   # card backgrounds (Foam / Deep Channel)

# --- Market Sentiment: which headlines are listed on the page (v1.11) --------------------------------
# All headlines are still fetched, scored and saved; only the list shown on the page is shortened.
HEADLINES_SHOWN = 10
MAJOR_SOURCES = ["Reuters", "CNBC", "Bloomberg", "Financial Times", "Wall Street Journal", "Associated Press"]

# --- Which market? One place for the wording used on Home, Market Sentiment and the READMEs --------------
MARKET_NOTE = (
    "Pennywise follows the **US stock market**. The example portfolio uses the 11 US sector ETFs, grouped into "
    "9 sectors, and their prices are in US dollars. Amounts are shown in euro and currency changes are ignored "
    "(a simplification), so a real euro investor would also carry currency risk. Market Sentiment reads global "
    "headlines from Finnhub and keeps only the ones that matter for US sectors. It does not cover the UK, "
    "Ireland or other markets."
)

DISCLAIMER = (
    "**Educational purposes only.** This website explains investing ideas using an "
    "example portfolio. It is not financial advice and does not recommend that you "
    "buy or sell anything. Past performance does not predict future returns, and "
    "you could get back less than you invest."
)


# --- v2.1: the stock sample. Only these 18 stocks (2 for each of the 9 sector groups) are scored, ranked and used in
# the example portfolios, instead of every S&P 500 company. A small, fixed sample loads in seconds and is easy to
# check by hand. They are large, well-known S&P 500 companies picked once (Dec 2026); the lists on the Markets page
# ("Who is in each index") still show every company. To change the sample, edit this table (nothing else).
SAMPLE_STOCKS = {
    "TECH": ["AAPL", "MSFT"],
    "INDM": ["GE", "CAT"],
    "DISC": ["AMZN", "HD"],
    "FIN": ["JPM", "V"],
    "ENRG": ["XOM", "CVX"],
    "REAL": ["PLD", "AMT"],
    "HLTH": ["LLY", "JNJ"],
    "STAP": ["WMT", "PG"],
    "UTIL": ["NEE", "SO"],
}
SAMPLE_SIZE = sum(len(v) for v in SAMPLE_STOCKS.values())     # 18
SAMPLE_PER_GROUP = max(len(v) for v in SAMPLE_STOCKS.values())  # 2


# --- v2: warnings shown wherever stocks are chosen or ranked (Markets and My portfolio) ------------------------
STOCK_WARNINGS = [
    "**The back-test is in-sample.** The sectors and stocks were chosen using the same past data they are tested "
    "on, so the past results look better than a real investor would have seen.",
    "**Past outperformance does not predict future returns.** A stock that did well can do badly next year.",
    "**Stock choices use past data and are not recommendations.** The score and the top lists only order stocks "
    "by numbers from the past. They are examples for learning, not advice.",
]
