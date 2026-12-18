"""
Markets page (v2 M4): the top performing stocks of each sector group and the constituent lists. Plain Python, no Streamlit.

The top lists come from the stocks that have a stock score (utils/stockscore.py): the 18-stock sample, 2 for each
sector group (config.SAMPLE_STOCKS), so a list has at most 2 rows (TOP_N is the most a list could ever show). They are RANKED
SCREENS of past numbers, not advice. The lists of companies (S&P 500, S&P SmallCap 600 and the sector indices) are
the saved Wikipedia lists described in utils/universe.py.
"""

import pandas as pd

from utils.config import GROUPS
from utils.stockdata import format_metric

TOP_N = 10
RETURN_PERIODS = {"1 year": 12, "3 years": 36}   # the periods offered for "by return"


def period_label(prices: pd.DataFrame, months: int) -> str:
    """'Nov 2025 – Nov 2026': the month-end prices the return is measured between."""
    last = prices.index[-1]
    first = prices.index[-1 - months] if len(prices) > months else prices.index[0]
    return f"{first:%b %Y} – {last:%b %Y}"


def period_returns(prices: pd.DataFrame, months: int) -> pd.Series:
    """Total return of every column over the last `months` months (NaN if a price is missing at either end)."""
    if len(prices) <= months:
        return pd.Series(float("nan"), index=prices.columns)
    return prices.iloc[-1] / prices.iloc[-1 - months] - 1


def top_by_score(scored: pd.DataFrame, group_id: str, n: int = TOP_N) -> pd.DataFrame:
    """The `n` best-scoring stocks of a sector group (only stocks that could be ranked), best first."""
    part = scored[(scored["group_id"] == group_id) & scored["eligible"] & (scored.index != "CASH")]
    top = part.assign(_t=part.index).sort_values(["score", "_t"], ascending=[False, True]).head(n)
    out = pd.DataFrame({"Rank": range(1, len(top) + 1), "Ticker": top.index, "Company": top["name"].to_numpy(),
                        "Score": top["score"].to_numpy(), "Treynor ratio": top["treynor"].to_numpy(),
                        "Beta": top["beta"].to_numpy(), "P/E": top["pe"].to_numpy(),
                        "1-year return vs sector": top["return_1y"].to_numpy(),
                        "3-year return vs sector": top["return_3y"].to_numpy()})
    return out.reset_index(drop=True)


def screen_text(table: pd.DataFrame) -> pd.DataFrame:
    """The top-by-score table as text for the screen: a number that is missing reads "not available", never a blank or a guess."""
    kinds = {"Score": "score", "Treynor ratio": "number", "Beta": "number", "P/E": "pe",
             "1-year return vs sector": "pct", "3-year return vs sector": "pct"}
    out = table.copy()
    for col, kind in kinds.items():
        if col in out.columns:
            out[col] = [f"{v:.0f}" if kind == "score" and v == v else format_metric(v, "number" if kind == "score" else kind)
                        for v in out[col]]
    return out


def top_by_return(scored: pd.DataFrame, prices: pd.DataFrame, group_id: str, months: int, n: int = TOP_N) -> pd.DataFrame:
    """The `n` stocks of a sector group with the highest total return over the last `months` months, best first."""
    members = [t for t in scored.index[(scored["group_id"] == group_id)] if t in prices.columns and t != "CASH"]
    ret = period_returns(prices[members], months).dropna().sort_values(ascending=False)
    top = ret.head(n)
    out = pd.DataFrame({"Rank": range(1, len(top) + 1), "Ticker": top.index,
                        "Company": [scored.loc[t, "name"] for t in top.index], "Return": top.to_numpy(),
                        "Score": [scored.loc[t, "score"] if pd.notna(scored.loc[t, "score"]) else None for t in top.index]})
    return out.reset_index(drop=True)


def constituent_table(companies: pd.DataFrame, index_name: str, gics_sector: str | None = None) -> pd.DataFrame:
    """The companies of one list (optionally one GICS sector), sorted by ticker."""
    part = companies[companies["index"] == index_name]
    if gics_sector:
        part = part[part["gics_sector"] == gics_sector]
    out = part.rename(columns={"ticker": "Ticker", "name": "Company", "gics_sector": "Sector",
                               "gics_sub_industry": "Sub-industry"}).copy()
    out["Pennywise group"] = out["group_id"].map(lambda g: GROUPS[g]["sector"] if g in GROUPS else g)
    return out[["Ticker", "Company", "Sector", "Sub-industry", "Pennywise group"]].sort_values("Ticker").reset_index(drop=True)


def sector_counts(companies: pd.DataFrame, index_name: str) -> pd.DataFrame:
    """How many companies of a list are in each GICS sector (the 'sector index' lists)."""
    part = companies[companies["index"] == index_name]
    return (part.groupby("gics_sector").size().rename("Companies").reset_index()
            .rename(columns={"gics_sector": "Sector"}).sort_values("Companies", ascending=False).reset_index(drop=True))
