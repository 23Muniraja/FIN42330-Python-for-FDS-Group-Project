"""
The stock score and the ranked screen (v2). Plain Python, no Streamlit.

For every stock we work out up to six numbers (all from past data, all computed here):
    Treynor ratio      excess return over SOFR per unit of beta, last 60 months          (higher is better)
    Beta               against the S&P 500, last 60 monthly returns                       (lower is better for a
                                                                                          Defensive sector group,
                                                                                          higher for a Cyclical one)
    P/E                trailing price/earnings, shown next to its sector median          (lower is better)
    Return, 1 year     the stock's return minus its sector group's return, last 12 months (higher is better)
    Return, 3 years    the same over 36 months                                            (higher is better)
    Quality            return on equity (higher is better); if missing, debt-to-equity (lower is better)
News sentiment (utils/stocknews.py) is worked out only for the stocks a user holds, so it is shown next to the score
and is not part of it. Each number is turned into a rank from 0 to 100 among the stocks of the SAME sector group (100 = best), and the
score is the plain average of the ranks that exist (DEFAULT: equal weights). A number that is missing is skipped,
and the screen says which ones were skipped. The score is a way to order stocks on past data. It is not advice.
"""

import numpy as np
import pandas as pd

from utils import stockdata as sd
from utils.config import GROUPS, SAMPLE_PER_GROUP, SAMPLE_STOCKS

METRICS = ["treynor", "beta", "pe", "return_1y", "return_3y", "quality"]
METRIC_LABELS = {"treynor": "Treynor ratio", "beta": "Beta", "pe": "P/E", "return_1y": "1-year return vs sector",
                 "return_3y": "3-year return vs sector", "quality": "Return on equity"}
WEIGHTS = {m: 1.0 for m in METRICS}        # DEFAULT: equal weights
MIN_BETA_FOR_TREYNOR = 0.1                 # Treynor divides by beta, so a beta near zero gives no usable ratio
MIN_METRICS = 3                            # a stock needs at least this many numbers to be ranked
PICKS_PER_GROUP = SAMPLE_PER_GROUP         # DEFAULT: the whole sample (2 stocks per sector group, see config.SAMPLE_STOCKS)
NEWS_LABEL = "News sentiment"                # a separate column on the screen (see utils/stocknews.py)


def _compound(returns: pd.Series, months: int):
    """Total return over the last `months` months, or None if any of those months is missing."""
    last = returns.tail(months)
    return float((1 + last).prod() - 1) if len(last) == months and last.notna().all() else None


def stock_metrics(prices: pd.DataFrame, rf_monthly: pd.Series, fundamentals: pd.DataFrame,
                  group_index_returns: pd.DataFrame, group_of: dict[str, str]) -> pd.DataFrame:
    """One row per stock with the raw numbers (None / NaN where a number is not available)."""
    rets = sd.stock_returns(prices)
    market = rets[sd.MARKET_TICKER]
    rf = sd.align_rf(rets.index, rf_monthly)
    rows = []
    for t in prices.columns:
        if t == sd.MARKET_TICKER or t not in group_of:
            continue
        r = rets[t]
        b = sd.beta(r, market)
        window = pd.concat([r, rf], axis=1, join="inner").dropna().tail(sd.BETA_MONTHS)
        excess = float((window.iloc[:, 0] - window.iloc[:, 1]).mean() * 12) if len(window) >= sd.BETA_MIN_MONTHS else None
        treynor = excess / b if (b is not None and excess is not None and b > MIN_BETA_FOR_TREYNOR) else None
        g = group_index_returns[group_of[t]] if group_of[t] in group_index_returns else pd.Series(dtype=float)
        ret = {}
        for name, months in (("return_1y", 12), ("return_3y", 36)):
            own, ref = _compound(r, months), _compound(g.reindex(r.index), months)
            ret[name] = own - ref if own is not None and ref is not None else None
        f = fundamentals.loc[t] if t in fundamentals.index else pd.Series(dtype=float)
        rows.append({"ticker": t, "group_id": group_of[t], "months": int(r.notna().sum()), "beta": b,
                     "treynor": treynor, "pe": f.get("pe", np.nan), **ret, "roe": f.get("roe", np.nan),
                     "debt_to_equity": f.get("debt_to_equity", np.nan)})
    out = pd.DataFrame(rows).set_index("ticker")
    return out.astype({c: float for c in out.columns if c not in ("group_id", "months")})


def _pct_rank(values: pd.Series, higher_is_better: bool) -> pd.Series:
    """0-100 rank among the non-missing values (100 = best, ties share the average)."""
    return values.rank(pct=True, ascending=higher_is_better) * 100


def score_stocks(metrics: pd.DataFrame, weights: dict | None = None) -> pd.DataFrame:
    """Add the 0-100 rank of each number, the score, which numbers were skipped, and the order inside each group."""
    w = {**WEIGHTS, **(weights or {})}
    out = metrics.copy()
    ranks = pd.DataFrame(index=out.index, columns=METRICS, dtype=float)
    for gid, part in out.groupby("group_id"):
        defensive = GROUPS[gid]["style"] == "Defensive"
        idx = part.index
        ranks.loc[idx, "treynor"] = _pct_rank(part["treynor"], True)
        ranks.loc[idx, "beta"] = _pct_rank(part["beta"], higher_is_better=not defensive)
        ranks.loc[idx, "pe"] = _pct_rank(part["pe"], False)
        ranks.loc[idx, "return_1y"] = _pct_rank(part["return_1y"], True)
        ranks.loc[idx, "return_3y"] = _pct_rank(part["return_3y"], True)
        roe_rank = _pct_rank(part["roe"], True)
        de_rank = _pct_rank(part["debt_to_equity"].where(part["roe"].isna()), False)   # only where ROE is missing
        ranks.loc[idx, "quality"] = roe_rank.fillna(de_rank)
    for m in METRICS:
        out[f"rank_{m}"] = ranks[m]
    weight = pd.Series({m: w[m] for m in METRICS})
    have = ranks.notna()
    out["n_metrics"] = have.sum(axis=1)
    out["score"] = (ranks.fillna(0) * weight).sum(axis=1) / (have * weight).sum(axis=1).replace(0, np.nan)
    out["missing"] = [", ".join(METRIC_LABELS[m] for m in METRICS if not have.loc[t, m]) for t in out.index]
    out["eligible"] = out["beta"].notna() & (out["n_metrics"] >= MIN_METRICS)
    med = out.groupby("group_id")["pe"].transform("median")
    out["pe_vs_sector_median"] = out["pe"] / med
    order = out[out["eligible"]].sort_values(["group_id", "score", "ticker"], ascending=[True, False, True])
    out["rank_in_group"] = order.groupby("group_id").cumcount() + 1
    return out


def ranked_screen(scored: pd.DataFrame, group_id: str) -> pd.DataFrame:
    """The ranked list of one sector group: ranked stocks first (best score first), then the unranked ones."""
    part = scored[scored["group_id"] == group_id]
    ranked = part[part["eligible"]].sort_values(["score", "ticker"], ascending=[False, True])
    return pd.concat([ranked, part[~part["eligible"]].sort_index()])


def top_picks(scored: pd.DataFrame, n: int = PICKS_PER_GROUP) -> dict[str, list[str]]:
    """The best `n` stocks of every sector group (only stocks that can be ranked)."""
    return {gid: [t for t in ranked_screen(scored, gid).index if scored.loc[t, "eligible"] and t != "CASH"][:n]
            for gid in GROUPS}     # "CASH" is reserved for the cash holding (it is also a real company's ticker)


def screen_table(scored: pd.DataFrame, group_id: str, held: set | None = None,
                 news: pd.DataFrame | None = None) -> pd.DataFrame:
    """
    The ranked screen of one sector group as text for the page: every number with its 0-100 rank in brackets, for
    example "2.46 (rank 12)". A number that is missing reads "not available". The news column comes from `news`
    (utils/stocknews.summarise) for the stocks that have it; it is not part of the score. Stocks that could not be ranked come last.
    """
    held = held or set()
    part = ranked_screen(scored, group_id)
    kinds = {"treynor": "number", "beta": "number", "pe": "pe", "return_1y": "pct", "return_3y": "pct"}
    rows = []
    for t, m in part.iterrows():
        row = {"Rank": int(m["rank_in_group"]) if pd.notna(m["rank_in_group"]) else "not ranked", "Ticker": t,
               "Company": m["name"], "Score": f"{m['score']:.0f}" if pd.notna(m["score"]) else sd.NOT_AVAILABLE,
               "In your mix": "yes" if t in held else ""}
        for key, kind in kinds.items():
            value = sd.format_metric(m[key] if pd.notna(m[key]) else None, kind)
            row[METRIC_LABELS[key]] = value if value == sd.NOT_AVAILABLE or pd.isna(m[f"rank_{key}"]) \
                else f"{value} (rank {m[f'rank_{key}']:.0f})"
        if pd.notna(m["roe"]):
            quality = f"{sd.format_metric(m['roe'], 'pct')} (rank {m['rank_quality']:.0f})"
        elif pd.notna(m["debt_to_equity"]):
            quality = f"debt-to-equity {m['debt_to_equity'] / 100:.2f} (rank {m['rank_quality']:.0f})"
        else:
            quality = sd.NOT_AVAILABLE
        row[METRIC_LABELS["quality"]] = quality
        from utils.stocknews import sentiment_text
        row[NEWS_LABEL] = sentiment_text(news.loc[t, "sentiment"]) if news is not None and t in news.index else sd.NOT_AVAILABLE
        rows.append(row)
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------
# Putting the data together
# ----------------------------------------------------------------------------
def build_bundle(companies: pd.DataFrame, prices: pd.DataFrame, rf_monthly: pd.Series, fundamentals: pd.DataFrame,
                 group_index_returns: pd.DataFrame) -> dict:
    """Metrics, scores and the top picks for the stocks in `companies` (a table with ticker, name and group_id)."""
    group_of = dict(zip(companies["ticker"], companies["group_id"]))
    names = dict(zip(companies["ticker"], companies["name"]))
    metrics = stock_metrics(prices, rf_monthly, fundamentals, group_index_returns, group_of)
    scored = score_stocks(metrics)
    scored.insert(0, "name", [names.get(t, t) for t in scored.index])
    returns = sd.stock_returns(prices)
    return {"scored": scored, "picks": top_picks(scored), "prices": prices, "returns": returns,
            "rf_monthly": rf_monthly, "market": returns[sd.MARKET_TICKER], "names": names,
            "sources": {"prices": "data given", "sofr": "SOFR (data given)", "fundamentals": "data given",
                        "list": "list given"}}


def sample_companies(companies: pd.DataFrame, sample: dict[str, list[str]] | None = None) -> pd.DataFrame:
    """Keep only the sample stocks (config.SAMPLE_STOCKS: 2 per sector group, 18 in all) from a list of companies.
    A sample ticker that is not in the list (for example it left the index) is simply skipped."""
    sample = SAMPLE_STOCKS if sample is None else sample
    wanted = {t: g for g, tickers in sample.items() for t in tickers}
    part = companies[companies["ticker"].isin(wanted)].copy()
    part["group_id"] = part["ticker"].map(wanted)       # the sample says which group each stock is shown in
    return part.reset_index(drop=True)


def load_bundle(group_index_returns: pd.DataFrame, index_name: str = "S&P 500") -> dict:
    """The real thing: saved constituent list + prices + SOFR + fundamentals (each with its own saved copy).
    Only the 18-stock sample (config.SAMPLE_STOCKS) is downloaded, scored and ranked."""
    from utils import universe
    companies, sources = universe.load_constituents()
    companies = sample_companies(companies[companies["index"] == index_name])
    tickers = list(companies["ticker"])
    prices, price_source = sd.load_stock_prices(tickers)
    sofr, sofr_source = sd.load_sofr()
    fundamentals, fund_source = sd.load_fundamentals(list(prices.columns.drop(sd.MARKET_TICKER, errors="ignore")))
    bundle = build_bundle(companies, prices, sd.sofr_monthly(sofr), fundamentals, group_index_returns)
    bundle["sources"] = {"prices": price_source, "sofr": sofr_source, "fundamentals": fund_source,
                         "list": universe.source_note(sources, index_name)}
    return bundle
