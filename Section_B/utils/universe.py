"""
The stock universe (v2): which companies are in the S&P 500 (large cap) and the S&P SmallCap 600 (small cap),
and which of the project's 9 sector groups each one belongs to.

Source: the English Wikipedia pages "List of S&P 500 companies" and "List of S&P 600 companies"
(https://en.wikipedia.org/wiki/List_of_S%26P_500_companies, .../List_of_S%26P_600_companies), licensed
CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/). Copying the lists is allowed if the source is
credited and the copy keeps the same licence. The saved copy is reference_data/constituents.csv (committed to the
repository); reference_data/constituents_sources.csv says where each list came from and when.
The Russell 2000 is NOT used. The sector ETFs' own holdings files are not used either (see future_work.md).

Pure Python, no Streamlit.
"""

import io
from datetime import date

import pandas as pd
import requests

from utils.config import BASE_DIR, GROUPS

REFERENCE_DIR = BASE_DIR / "reference_data"
CONSTITUENTS_CSV = REFERENCE_DIR / "constituents.csv"
SOURCES_CSV = REFERENCE_DIR / "constituents_sources.csv"

LICENCE = "CC BY-SA 4.0"
LICENCE_URL = "https://creativecommons.org/licenses/by-sa/4.0/"
USER_AGENT = "pennywise-education-project/2.0 (student coursework; python-requests)"
LISTS = {
    "S&P 500": {"label": "large cap", "url": "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
                "page": "List of S&P 500 companies"},
    "S&P 600": {"label": "small cap", "url": "https://en.wikipedia.org/wiki/List_of_S%26P_600_companies",
                "page": "List of S&P 600 companies"},
}
COLUMNS = ["index", "ticker", "name", "gics_sector", "gics_sub_industry", "group_id"]

# The 11 GICS sectors -> the project's 9 sector groups (Technology + Communication and Industrials + Materials are merged)
GICS_TO_GROUP = {
    "Information Technology": "TECH", "Communication Services": "TECH",
    "Industrials": "INDM", "Materials": "INDM",
    "Consumer Discretionary": "DISC", "Financials": "FIN", "Energy": "ENRG", "Real Estate": "REAL",
    "Health Care": "HLTH", "Consumer Staples": "STAP", "Utilities": "UTIL",
}


def yahoo_ticker(symbol: str) -> str:
    """Wikipedia writes BRK.B; Yahoo Finance writes BRK-B."""
    return str(symbol).strip().upper().replace(".", "-")


def parse_wikipedia_list(html: str, index_name: str) -> pd.DataFrame:
    """The first table of the page with a Symbol column, as a table with COLUMNS. Raises ValueError if the layout changed."""
    for table in pd.read_html(io.StringIO(html)):
        cols = {str(c).strip(): c for c in table.columns}
        if "Symbol" in cols and "GICS Sector" in cols:
            name_col = cols.get("Security") or cols.get("Company")
            if name_col is None:
                continue
            out = pd.DataFrame({
                "index": index_name,
                "ticker": table[cols["Symbol"]].map(yahoo_ticker),
                "name": table[name_col].astype(str).str.strip(),
                "gics_sector": table[cols["GICS Sector"]].astype(str).str.strip(),
                "gics_sub_industry": table[cols.get("GICS Sub-Industry", cols["GICS Sector"])].astype(str).str.strip(),
            })
            out["group_id"] = out["gics_sector"].map(GICS_TO_GROUP)
            out = out.dropna(subset=["group_id"]).drop_duplicates("ticker")
            if len(out) >= 100:
                return out[COLUMNS].reset_index(drop=True)
    raise ValueError(f"Could not find the company table for {index_name}: the Wikipedia page layout may have changed.")


def fetch_constituents(get=requests.get, today: date | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Download both lists from Wikipedia. Returns (companies, one row of source information per list)."""
    frames, sources = [], []
    for name, info in LISTS.items():
        answer = get(info["url"], headers={"User-Agent": USER_AGENT}, timeout=30)
        answer.raise_for_status()
        frame = parse_wikipedia_list(answer.text, name)
        frames.append(frame)
        sources.append({"index": name, "size": info["label"], "source": f"Wikipedia: {info['page']}", "url": info["url"],
                        "licence": LICENCE, "licence_url": LICENCE_URL,
                        "retrieved": (today or date.today()).isoformat(), "companies": len(frame)})
    return pd.concat(frames, ignore_index=True), pd.DataFrame(sources)


def refresh_constituents(get=requests.get, today: date | None = None, path=None, sources_path=None):
    """Download the lists and save them in reference_data/ (run `python refresh_data.py`)."""
    companies, sources = fetch_constituents(get, today)
    (path or CONSTITUENTS_CSV).parent.mkdir(exist_ok=True)
    companies.to_csv(path or CONSTITUENTS_CSV, index=False)
    sources.to_csv(sources_path or SOURCES_CSV, index=False)
    return companies, sources


def load_constituents(path=None, sources_path=None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The saved lists and their source information. Raises FileNotFoundError if refresh_constituents was never run."""
    companies = pd.read_csv(path or CONSTITUENTS_CSV)
    sources = pd.read_csv(sources_path or SOURCES_CSV)
    return companies, sources


def source_note(sources: pd.DataFrame, index_name: str | None = None) -> str:
    """One line for the page: where the list comes from, the licence and the date."""
    rows = sources if index_name is None else sources[sources["index"] == index_name]
    return "; ".join(f"{r['index']} ({r['size']}): {r['source']}, {r['licence']}, retrieved {r['retrieved']}"
                     for _, r in rows.iterrows())


def group_universe(companies: pd.DataFrame, index_name: str = "S&P 500") -> dict[str, list[str]]:
    """Group id -> tickers in that group (for one index). Every group id of the project is present."""
    sub = companies[companies["index"] == index_name]
    return {gid: sorted(sub.loc[sub["group_id"] == gid, "ticker"]) for gid in GROUPS}
