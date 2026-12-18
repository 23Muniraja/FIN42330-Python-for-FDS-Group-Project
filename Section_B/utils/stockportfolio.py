"""
Stock-level example portfolios (v2). Plain Python, no Streamlit.

The sector weights come from utils/portfolio.py (three kinds: risk-level mix, highest Sharpe, highest Treynor).
Each sector group's share is then split equally between its top stocks from the stock score (utils/stockscore.py).
The user can change the weight of any stock; the others move so that the weights still add up to 100%.
The table is the same shape as the sector table, with one row per stock (and one CASH row).
"""

import numpy as np
import pandas as pd

from utils.config import GROUPS

TOLERANCE = 1e-9


def expand_to_stocks(sector_table: pd.DataFrame, picks: dict[str, list[str]], names: dict[str, str]) -> pd.DataFrame:
    """
    Replace each sector row by its picked stocks, splitting the sector's weight equally. A sector with no pick
    keeps its sector row (ticker = the group id) so the weights still add up. Columns: Ticker, Name, Group, Sector,
    Style, Sector weight (share of the sector in the whole portfolio), Weight (this holding's share of the whole).
    """
    rows = []
    for r in sector_table.itertuples():
        if r.Ticker == "CASH":
            rows.append({"Ticker": "CASH", "Name": "Cash", "Group": "CASH", "Sector": "Cash", "Style": "Cash",
                         "Sector weight": float(r.Weight), "Weight": float(r.Weight)})
            continue
        chosen = list(picks.get(r.Ticker, []))
        if not chosen:
            rows.append({"Ticker": r.Ticker, "Name": f"{r.Sector} (no stock could be ranked)", "Group": r.Ticker,
                         "Sector": r.Sector, "Style": r.Style, "Sector weight": float(r.Weight), "Weight": float(r.Weight)})
            continue
        for t in chosen:
            rows.append({"Ticker": t, "Name": names.get(t, t), "Group": r.Ticker, "Sector": r.Sector, "Style": r.Style,
                         "Sector weight": float(r.Weight), "Weight": float(r.Weight) / len(chosen)})
    return pd.DataFrame(rows).sort_values(["Weight", "Ticker"], ascending=[False, True]).reset_index(drop=True)


def check_weights(portfolio: pd.DataFrame) -> None:
    """Raise ValueError unless every weight is 0 or more and the weights add up to 100%."""
    if (portfolio["Weight"] < -TOLERANCE).any():
        raise ValueError("A weight is negative.")
    if abs(float(portfolio["Weight"].sum()) - 1) > 1e-6:
        raise ValueError(f"The weights add up to {portfolio['Weight'].sum():.1%}, not 100%.")


def replace_stock(portfolio: pd.DataFrame, old: str, new: str, names: dict[str, str],
                  group_of: dict[str, str]) -> pd.DataFrame:
    """
    Swap one stock for another from the same sector group. The new stock takes the old one's weight, so the sector
    weight and the total do not change. Raises ValueError for CASH, a stock that is not held, a stock that is already
    held, or a stock from another sector group.
    """
    if old == "CASH" or new == "CASH":
        raise ValueError("Cash can't be replaced.")
    held = set(portfolio["Ticker"])
    if old not in held:
        raise ValueError(f"{old} is not in this portfolio.")
    if new in held:
        raise ValueError(f"{new} is already in this portfolio.")
    group = portfolio.loc[portfolio["Ticker"] == old, "Group"].iloc[0]
    if group_of.get(new) != group:
        raise ValueError(f"{new} is not in the same sector group as {old}.")
    out = portfolio.copy()
    out.loc[out["Ticker"] == old, ["Name", "Ticker"]] = [names.get(new, new), new]
    check_weights(out)
    return out


def apply_replacements(portfolio: pd.DataFrame, swaps: dict[str, str], names: dict[str, str],
                       group_of: dict[str, str]) -> pd.DataFrame:
    """Apply the user's replacements one after the other ({old ticker: new ticker})."""
    out = portfolio
    for old, new in swaps.items():
        out = replace_stock(out, old, new, names, group_of)
    return out


def apply_weight_edits(portfolio: pd.DataFrame, new_weights: dict[str, float]) -> pd.DataFrame:
    """
    The user types new weights for some holdings (shares of the whole portfolio, 0-1). Those weights are kept;
    the other holdings are scaled up or down in proportion so the total is exactly 100% again. CASH is never edited.
    Raises ValueError if a weight is negative or the edited weights alone already pass 100%.
    """
    table = portfolio.copy()
    edits = {t: float(w) for t, w in new_weights.items() if t in set(table["Ticker"]) and t != "CASH"}
    if any(w < 0 or not np.isfinite(w) for w in edits.values()):
        raise ValueError("Weights can't be negative.")
    changed = {t: w for t, w in edits.items()
               if abs(w - float(table.loc[table["Ticker"] == t, "Weight"].iloc[0])) > TOLERANCE}
    if not changed:
        return table
    fixed_total = sum(changed.values())
    free = table[~table["Ticker"].isin(changed) & (table["Ticker"] != "CASH")]
    cash = float(table.loc[table["Ticker"] == "CASH", "Weight"].sum())
    room = 1 - cash - fixed_total                       # what is left for the holdings that were not edited
    if room < -TOLERANCE:
        raise ValueError(f"Those weights add up to more than the {1 - cash:.0%} available for stocks.")
    if free.empty or free["Weight"].sum() <= 0:
        if abs(room) > 1e-6:
            raise ValueError(f"The weights must add up to {1 - cash:.0%} (plus {cash:.0%} cash).")
        scale = 1.0
    else:
        scale = max(room, 0.0) / free["Weight"].sum()
    out = table.copy()
    for t, w in changed.items():
        out.loc[out["Ticker"] == t, "Weight"] = w
    out.loc[out["Ticker"].isin(free["Ticker"]), "Weight"] = free["Weight"].to_numpy() * scale
    sector_total = out[out["Ticker"] != "CASH"].groupby("Group")["Weight"].transform("sum")
    out.loc[out["Ticker"] != "CASH", "Sector weight"] = sector_total
    return out.sort_values(["Weight", "Ticker"], ascending=[False, True]).reset_index(drop=True)


def contribution_split(amount: float, portfolio: pd.DataFrame) -> pd.DataFrame:
    """A regular amount (for example the monthly SIP) split by the portfolio weights. The pieces add up to the amount."""
    out = portfolio[["Ticker", "Name", "Sector", "Weight"]].copy()
    out["Amount (€)"] = float(amount) * out["Weight"] / out["Weight"].sum()
    return out


def portfolio_returns(portfolio: pd.DataFrame, stock_returns: pd.DataFrame,
                      group_returns: pd.DataFrame | None = None) -> pd.Series:
    """
    Monthly return of the portfolio (rebalanced every month, cash earns 0%), over the months where every holding has
    a return. A holding that is a sector group (no stock could be ranked) uses the group's own return.
    """
    cols, weights = {}, {}
    for r in portfolio.itertuples():
        if r.Ticker == "CASH":
            continue
        if r.Ticker in stock_returns.columns:
            cols[r.Ticker] = stock_returns[r.Ticker]
        elif group_returns is not None and r.Ticker in group_returns.columns:
            cols[r.Ticker] = group_returns[r.Ticker]
        else:
            raise ValueError(f"No return history for {r.Ticker}.")
        weights[r.Ticker] = float(r.Weight)
    frame = pd.DataFrame(cols).dropna()
    return frame @ pd.Series(weights)


def backtest_value(port_ret: pd.Series, start_value: float = 1000.0) -> pd.Series:
    """Value of `start_value` invested in a portfolio with these monthly returns (same shape as portfolio.backtest)."""
    value = start_value * (1 + port_ret).cumprod()
    first = pd.Series([start_value], index=[port_ret.index[0] - pd.offsets.MonthEnd(1)])
    return pd.concat([first, value])


BACKTEST_HORIZONS = {"1 year": 12, "3 years": 36, "5 years": 60, "10 years": 120}   # button label -> months looked back


def lookback(port_ret: pd.Series, months: int, market: pd.Series | None = None, rf: pd.Series | None = None) -> dict:
    """
    How the portfolio behaved over the LAST `months` months of the back-test (past data, not a forecast).
    If less history is saved than asked for, all of it is used and "short" is True (so the page can say so).
    Returns the value of 1,000 over the window, the summary numbers (with "Total return" added) and, when the market
    and risk-free series are given, the Sharpe and Treynor ratios and beta over the same months.
    """
    from utils.portfolio import performance_stats, ratio_stats
    window = port_ret.dropna().tail(months)
    value = backtest_value(window)
    stats = performance_stats(value)
    stats["Total return"] = float(value.iloc[-1] / value.iloc[0] - 1)
    ratios = ratio_stats(window, market, rf) if market is not None and rf is not None else {}
    return {"months": len(window), "short": len(port_ret.dropna()) < months, "value": value, "stats": stats,
            "ratios": ratios, "first": window.index[0], "last": window.index[-1]}


def style_totals(portfolio: pd.DataFrame) -> dict[str, float]:
    return portfolio.groupby("Style")["Weight"].sum().to_dict()


def sector_view(portfolio: pd.DataFrame) -> pd.DataFrame:
    """The stock table summed up by sector group (columns Ticker = group id, ETFs, Sector, Style, Weight), for charts and AI facts."""
    rows = []
    for gid, part in portfolio.groupby("Group", sort=False):
        first = part.iloc[0]
        rows.append({"Ticker": gid, "ETFs": " + ".join(GROUPS[gid]["etfs"]) if gid in GROUPS else "–",
                     "Sector": first["Sector"], "Style": first["Style"], "Weight": float(part["Weight"].sum())})
    return pd.DataFrame(rows).sort_values("Weight", ascending=False).reset_index(drop=True)


def build_mixes(level: int, returns: pd.DataFrame, bundle: dict | None, edits: dict | None = None,
                swaps: dict | None = None) -> dict:
    """
    The example portfolios for a risk level. With stock data (a bundle from utils/stockscore.py) there are three:
    "risk" (mean-variance), "sharpe" and "treynor", each with its stocks. Without it, only the sector-level "risk" mix.
    Returns {kind: {"sectors": sector table, "stocks": stock table, "view": sector_view(stocks), "error": text or None}}.
    `swaps` = {kind: {old ticker: new ticker}}: stocks the user replaced from the ranked list (applied first).
    `edits` = {kind: {ticker: weight}}: the weights the user typed (a bad edit is ignored and reported in "error").
    After every change the weights are checked: they must be 0 or more and add up to 100%.
    """
    from utils import stockdata as sd
    from utils.portfolio import PORTFOLIO_KINDS, build_portfolio, group_betas
    if bundle is None:
        sec = build_portfolio(level, returns)
        stocks = expand_to_stocks(sec, {}, {})
        return {"risk": {"sectors": sec, "stocks": stocks, "view": sector_view(stocks), "error": None}}
    rf = sd.mean_rf(returns.index, bundle["rf_monthly"])
    betas = group_betas(returns, bundle["market"])
    out = {}
    for kind in PORTFOLIO_KINDS:
        sec = build_portfolio(level, returns, kind, rf, betas)
        stocks, error = expand_to_stocks(sec, bundle["picks"], bundle["names"]), None
        group_of = dict(zip(bundle["scored"].index, bundle["scored"]["group_id"]))
        try:
            if swaps and swaps.get(kind):
                stocks = apply_replacements(stocks, swaps[kind], bundle["names"], group_of)
            if edits and edits.get(kind):
                stocks = apply_weight_edits(stocks, edits[kind])
            check_weights(stocks)
        except ValueError as err:
            error = str(err)
            stocks = expand_to_stocks(sec, bundle["picks"], bundle["names"])     # fall back to the calculated mix
        out[kind] = {"sectors": sec, "stocks": stocks, "view": sector_view(stocks), "error": error}
    return out
