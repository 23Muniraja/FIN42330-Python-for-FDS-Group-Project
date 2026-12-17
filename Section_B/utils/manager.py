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
    putting new money only into the sectors that are below target.
Prices are in US dollars; amounts are shown in euro and currency changes are ignored (a simplification).
"""

import io
import json
from datetime import date

import pandas as pd

from utils.config import APP_NAME, APP_VERSION, ETF_TO_GROUP, GROUPS, RISK_LEVELS, SECTORS

CSV_COLUMNS = ["created", "risk_level", "risk_level_name", "invested", "ticker", "sector", "style",
               "target_weight", "price_at_start", "units"]


# ----------------------------------------------------------------------------
# Making and saving a record
# ----------------------------------------------------------------------------
def make_record(portfolio: pd.DataFrame, level: int, invested: float, prices: dict[str, float],
                created: date | None = None) -> dict:
    """
    Turn an example portfolio into a record of holdings (units bought at the given prices).
    The portfolio is built on 9 sector groups; each group's share is split equally between its
    ETFs (e.g. Technology & Communication -> half XLK, half XLC), so the file lists real ETFs.
    """
    holdings = []
    for row in portfolio.itertuples():
        if row.Ticker == "CASH":
            parts = [("CASH", "Cash", "Cash", float(row.Weight), 1.0)]
        else:
            etfs = GROUPS[row.Ticker]["etfs"]
            parts = [(etf, row.Sector, row.Style, float(row.Weight) / len(etfs), float(prices[etf]))
                     for etf in etfs]
        for ticker, sector, style, weight, price in parts:
            holdings.append({
                "ticker": ticker, "sector": sector, "style": style,
                "target_weight": round(weight, 6), "price_at_start": round(price, 4),
                "units": round(invested * weight / price, 6),
            })
    return {
        "app": APP_NAME, "version": APP_VERSION,
        "created": (created or date.today()).isoformat(),
        "risk_level": int(level), "risk_level_name": RISK_LEVELS[level]["name"],
        "invested": float(invested), "holdings": holdings,
        "note": "Educational example portfolio from DAMM Hub, not financial advice. Prices in US$.",
    }


def record_to_json(record: dict) -> str:
    return json.dumps(record, indent=2)


def record_to_csv(record: dict) -> str:
    rows = [{**{k: record[k] for k in ("created", "risk_level", "risk_level_name", "invested")}, **h}
            for h in record["holdings"]]
    return pd.DataFrame(rows, columns=CSV_COLUMNS).to_csv(index=False)


# ----------------------------------------------------------------------------
# Loading a file back (checked carefully, because users can edit files)
# ----------------------------------------------------------------------------
def parse_upload(filename: str, data: bytes) -> dict:
    """Read a JSON or CSV file made by DAMM Hub. Raises ValueError with a friendly message."""
    try:
        if filename.lower().endswith(".json"):
            try:
                record = json.loads(data.decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError) as err:
                raise ValueError("This JSON file couldn't be read. Is it the file DAMM Hub gave you?") from err
        elif filename.lower().endswith(".csv"):
            df = pd.read_csv(io.BytesIO(data))
            missing = [c for c in CSV_COLUMNS if c not in df.columns]
            if missing:
                raise ValueError(f"The CSV is missing these columns: {', '.join(missing)}.")
            first = df.iloc[0]
            record = {"created": str(first["created"]), "risk_level": int(first["risk_level"]),
                      "risk_level_name": str(first["risk_level_name"]), "invested": float(first["invested"]),
                      "holdings": df[["ticker", "sector", "style", "target_weight", "price_at_start",
                                      "units"]].to_dict("records")}
        else:
            raise ValueError("Please upload the .json or .csv file you downloaded from DAMM Hub.")
    except ValueError:
        raise
    except Exception as err:
        raise ValueError(f"This file couldn't be read ({type(err).__name__}). Is it a DAMM Hub file?") from err
    return validate_record(record)


def validate_record(record: dict) -> dict:
    if not isinstance(record, dict) or not record.get("holdings"):
        raise ValueError("No holdings found in this file. Is it a DAMM Hub portfolio file?")
    clean = []
    for h in record["holdings"]:
        ticker = str(h.get("ticker", "")).upper()
        if ticker != "CASH" and ticker not in SECTORS:
            raise ValueError(f"Unknown holding '{ticker}'. Only DAMM Hub's 11 sector ETFs and CASH are supported.")
        try:
            weight, price, units = float(h["target_weight"]), float(h["price_at_start"]), float(h["units"])
        except (KeyError, TypeError, ValueError) as err:
            raise ValueError(f"Holding {ticker} has a missing or non-numeric value.") from err
        if weight < 0 or price <= 0 or units < 0:
            raise ValueError(f"Holding {ticker} has a negative or zero value.")
        info = (GROUPS[ETF_TO_GROUP[ticker]] if ticker in ETF_TO_GROUP  # sector group of this ETF
                else {"sector": "Cash", "style": "Cash"})
        clean.append({"ticker": ticker, "sector": info["sector"], "style": info["style"],
                      "target_weight": weight, "price_at_start": price, "units": units})
    total = sum(h["target_weight"] for h in clean)
    if abs(total - 1) > 0.02:
        raise ValueError(f"Target weights add up to {total:.0%}, not 100%. Was the file edited?")
    try:
        created = date.fromisoformat(str(record.get("created"))[:10])
    except ValueError:
        created = None
    return {**record, "created": created.isoformat() if created else "unknown", "holdings": clean}


# ----------------------------------------------------------------------------
# Drift and rebalancing
# ----------------------------------------------------------------------------
def drift_table(record: dict, prices_now: dict[str, float]) -> pd.DataFrame:
    """Value at the start, value now, target vs current weight and drift (percentage points)."""
    rows = []
    for h in record["holdings"]:
        price_now = 1.0 if h["ticker"] == "CASH" else float(prices_now.get(h["ticker"], h["price_at_start"]))
        rows.append({"Ticker": h["ticker"], "Sector": h["sector"], "Style": h["style"],
                     "Target weight": h["target_weight"],
                     "Value at start": h["units"] * h["price_at_start"],
                     "Value now": h["units"] * price_now,
                     "Price change": price_now / h["price_at_start"] - 1})
    df = pd.DataFrame(rows)
    # Show one row per sector group (e.g. XLK + XLC together), as on the My portfolio page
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
