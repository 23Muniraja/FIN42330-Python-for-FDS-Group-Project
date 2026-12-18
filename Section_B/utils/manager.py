"""
Portfolio manager: save an example portfolio to a file, load it back later, and see how it has
drifted from its target mix.

No accounts and nothing stored on our side: the user keeps the file (JSON or CSV).

How drift works:
  * When the file is made we record, for each holding, its target weight, the price at the time and
    the number of units the invested amount would buy (units = amount x weight / price).
  * Later, value now = units x today's price (cash stays the same). Holdings that rose now make up
    more of the portfolio than planned, so the mix has "drifted".
  * Rebalancing = moving money back to the target weights. We show two ways: selling/buying, or
    putting new money only into the holdings that are below target.
v2: a file now lists individual stocks (from the S&P 500 and S&P SmallCap 600 lists) and CASH. Files made by
earlier versions (sector ETFs) still load. Each stock is its own row; ETFs of one sector group are shown together.
Prices are in US dollars; amounts are shown in euro and currency changes are ignored (a simplification).
"""

import io
import json
from datetime import date

import pandas as pd

from utils.config import APP_NAME, APP_VERSION, ETF_TO_GROUP, GROUPS, RISK_LEVELS, SECTORS

REQUIRED_CSV_COLUMNS = ["created", "risk_level", "risk_level_name", "invested", "ticker", "sector", "style",
                        "target_weight", "price_at_start", "units"]
CSV_COLUMNS = REQUIRED_CSV_COLUMNS + ["company", "portfolio_kind"]      # the last two are new in v2 and optional when loading


# ----------------------------------------------------------------------------
# Making and saving a record
# ----------------------------------------------------------------------------
def make_record(portfolio: pd.DataFrame, level: int, invested: float, prices: dict[str, float],
                created: date | None = None, kind: str = "risk") -> dict:
    """
    Turn an example portfolio into a record of holdings (units bought at the given prices).
    A stock-level portfolio (v2) lists its stocks and CASH. A sector-level portfolio (a row whose ticker is a
    sector group) is split equally between the group's ETFs, as before (e.g. Technology & Communication ->
    half XLK, half XLC). `kind` is "risk", "sharpe" or "treynor" (which of the three portfolios it is).
    """
    holdings = []
    for row in portfolio.itertuples():
        name = getattr(row, "Name", "")
        if row.Ticker == "CASH":
            parts = [("CASH", "Cash", "Cash", "Cash", float(row.Weight), 1.0)]
        elif row.Ticker in GROUPS:
            etfs = GROUPS[row.Ticker]["etfs"]
            parts = [(etf, row.Sector, row.Style, etf, float(row.Weight) / len(etfs), float(prices[etf]))
                     for etf in etfs]
        else:
            if row.Ticker not in prices or not float(prices[row.Ticker]) > 0:
                raise ValueError(f"No price for {row.Ticker}, so it can't be put in the file.")
            parts = [(row.Ticker, row.Sector, row.Style, name or row.Ticker, float(row.Weight), float(prices[row.Ticker]))]
        for ticker, sector, style, label, weight, price in parts:
            holdings.append({
                "ticker": ticker, "sector": sector, "style": style, "company": label,
                "target_weight": round(weight, 6), "price_at_start": round(price, 4),
                "units": round(invested * weight / price, 6),
            })
    return {
        "app": APP_NAME, "version": APP_VERSION,
        "created": (created or date.today()).isoformat(),
        "risk_level": int(level), "risk_level_name": RISK_LEVELS[level]["name"], "portfolio_kind": kind,
        "invested": float(invested), "holdings": holdings,
        "note": "Educational example portfolio from Pennywise, not financial advice. Prices in US$.",
    }


def record_to_json(record: dict) -> str:
    return json.dumps(record, indent=2)


def record_to_csv(record: dict) -> str:
    rows = [{**{k: record[k] for k in ("created", "risk_level", "risk_level_name", "invested")},
             "portfolio_kind": record.get("portfolio_kind", "risk"), **h} for h in record["holdings"]]
    return pd.DataFrame(rows, columns=CSV_COLUMNS).to_csv(index=False)


# ----------------------------------------------------------------------------
# Loading a file back (checked carefully, because users can edit files)
# ----------------------------------------------------------------------------
def parse_upload(filename: str, data: bytes) -> dict:
    """Read a JSON or CSV file made by Pennywise. Raises ValueError with a friendly message."""
    try:
        if filename.lower().endswith(".json"):
            try:
                record = json.loads(data.decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError) as err:
                raise ValueError("This JSON file couldn't be read. Is it the file Pennywise gave you?") from err
        elif filename.lower().endswith(".csv"):
            df = pd.read_csv(io.BytesIO(data))
            missing = [c for c in REQUIRED_CSV_COLUMNS if c not in df.columns]
            if missing:
                raise ValueError(f"The CSV is missing these columns: {', '.join(missing)}.")
            first = df.iloc[0]
            record = {"created": str(first["created"]), "risk_level": int(first["risk_level"]),
                      "risk_level_name": str(first["risk_level_name"]), "invested": float(first["invested"]),
                      "portfolio_kind": str(first["portfolio_kind"]) if "portfolio_kind" in df.columns else "risk",
                      "holdings": df[[c for c in ["ticker", "sector", "style", "company", "target_weight",
                                                  "price_at_start", "units"] if c in df.columns]].to_dict("records")}
        else:
            raise ValueError("Please upload the .json or .csv file you downloaded from Pennywise.")
    except ValueError:
        raise
    except Exception as err:
        raise ValueError(f"This file couldn't be read ({type(err).__name__}). Is it a Pennywise file?") from err
    return validate_record(record)


def known_stocks() -> dict[str, tuple[str, str]]:
    """ticker -> (sector group name, style) for the stocks in the saved S&P 500 and S&P SmallCap 600 lists."""
    try:
        from utils.universe import load_constituents
        companies, _ = load_constituents()
    except Exception:
        return {}
    # "CASH" is reserved for the cash holding (a real company, Pathward Financial, also trades under that ticker)
    return {r.ticker: (GROUPS[r.group_id]["sector"], GROUPS[r.group_id]["style"]) for r in companies.itertuples()
            if r.group_id in GROUPS and r.ticker != "CASH"}


def validate_record(record: dict, stocks: dict | None = None) -> dict:
    """`stocks` = ticker -> (sector, style) of the stocks that are allowed (default: the saved index lists)."""
    if not isinstance(record, dict) or not record.get("holdings"):
        raise ValueError("No holdings found in this file. Is it a Pennywise portfolio file?")
    stocks = known_stocks() if stocks is None else stocks
    clean = []
    for h in record["holdings"]:
        ticker = str(h.get("ticker", "")).upper()
        if ticker != "CASH" and ticker not in SECTORS and ticker not in stocks:
            raise ValueError(f"Unknown holding '{ticker}'. Only stocks from Pennywise's S&P 500 and S&P SmallCap 600 "
                             "lists, its 11 sector ETFs and CASH are supported.")
        try:
            weight, price, units = float(h["target_weight"]), float(h["price_at_start"]), float(h["units"])
        except (KeyError, TypeError, ValueError) as err:
            raise ValueError(f"Holding {ticker} has a missing or non-numeric value.") from err
        if weight < 0 or price <= 0 or units < 0:
            raise ValueError(f"Holding {ticker} has a negative or zero value.")
        if ticker == "CASH":
            info = {"sector": "Cash", "style": "Cash"}
        elif ticker in ETF_TO_GROUP:                     # an ETF from an earlier version: its sector group
            info = GROUPS[ETF_TO_GROUP[ticker]]
        elif ticker in stocks:
            info = {"sector": stocks[ticker][0], "style": stocks[ticker][1]}
        else:
            info = {"sector": "Cash", "style": "Cash"}
        clean.append({"ticker": ticker, "sector": info["sector"], "style": info["style"],
                      "company": str(h.get("company") or ticker),
                      "target_weight": weight, "price_at_start": price, "units": units})
    total = sum(h["target_weight"] for h in clean)
    if abs(total - 1) > 0.02:
        raise ValueError(f"Target weights add up to {total:.0%}, not 100%. Was the file edited?")
    try:
        created = date.fromisoformat(str(record.get("created"))[:10])
    except ValueError:
        created = None
    kind = record.get("portfolio_kind", "risk")
    return {**record, "created": created.isoformat() if created else "unknown",
            "portfolio_kind": kind if kind in ("risk", "sharpe", "treynor") else "risk", "holdings": clean}


# ----------------------------------------------------------------------------
# Drift and rebalancing
# ----------------------------------------------------------------------------
def drift_table(record: dict, prices_now: dict[str, float]) -> pd.DataFrame:
    """Value at the start, value now, target vs current weight and drift (percentage points)."""
    rows = []
    for h in record["holdings"]:
        price_now = 1.0 if h["ticker"] == "CASH" else float(prices_now.get(h["ticker"], h["price_at_start"]))
        is_etf = h["ticker"] in SECTORS or h["ticker"] == "CASH"
        label = h["sector"] if is_etf else f"{h['ticker']} ({h['sector']})"       # ETFs of one group are shown together
        rows.append({"Ticker": h["ticker"], "Sector": label, "Style": h["style"],
                     "Target weight": h["target_weight"],
                     "Value at start": h["units"] * h["price_at_start"],
                     "Value now": h["units"] * price_now,
                     "Price change": price_now / h["price_at_start"] - 1})
    df = pd.DataFrame(rows)
    # Show one row per sector group for ETFs (e.g. XLK + XLC together) and one row per stock
    df = (df.groupby(["Sector", "Style"], as_index=False)
            .agg(Ticker=("Ticker", " + ".join), **{"Target weight": ("Target weight", "sum"),
                 "Value at start": ("Value at start", "sum"), "Value now": ("Value now", "sum")}))
    df["Price change"] = df["Value now"] / df["Value at start"] - 1
    df["Target weight"] = df["Target weight"] / df["Target weight"].sum()  # exactly 100% after file rounding
    df["Current weight"] = df["Value now"] / df["Value now"].sum()
    df["Drift (points)"] = (df["Current weight"] - df["Target weight"]) * 100
    return df.sort_values("Drift (points)", ascending=False).reset_index(drop=True)


def rebalance_trades(df: pd.DataFrame, threshold_points: float) -> pd.DataFrame:
    """Sell/buy amounts that return every holding drifted by more than the threshold to its target."""
    total = df["Value now"].sum()
    out = df[df["Drift (points)"].abs() > threshold_points].copy()
    out["Move (€)"] = total * out["Target weight"] - out["Value now"]
    out["Action"] = out["Move (€)"].map(lambda m: f"Buy about €{m:,.0f}" if m > 0 else f"Sell about €{-m:,.0f}")
    return out[["Sector", "Ticker", "Target weight", "Current weight", "Drift (points)", "Action"]]


def top_up_plan(df: pd.DataFrame, new_money: float) -> pd.DataFrame:
    """Rebalance without selling: split new money across holdings that are below target."""
    total_after = df["Value now"].sum() + new_money
    gap = (total_after * df["Target weight"] - df["Value now"]).clip(lower=0)
    if gap.sum() == 0 or new_money <= 0:
        return pd.DataFrame(columns=["Sector", "Ticker", "Add (€)"])
    plan = df.assign(**{"Add (€)": new_money * gap / gap.sum()})
    plan = plan[plan["Add (€)"] >= 1].copy()                    # skip amounts under €1...
    plan["Add (€)"] = new_money * plan["Add (€)"] / plan["Add (€)"].sum()  # ...and share their money out again
    return plan[["Sector", "Ticker", "Add (€)"]].sort_values("Add (€)", ascending=False)


def prices_at(prices: pd.DataFrame, months_ago: int) -> tuple[dict[str, float], pd.Timestamp]:
    """Month-end prices from `months_ago` months before the latest month (for the demo)."""
    idx = max(0, len(prices) - 1 - months_ago)
    return prices.iloc[idx].to_dict(), prices.index[idx]
