"""
Target planner: "How long might it take to reach my target amount?"

Method (a bootstrap simulation, NOT a forecast):
  1. Take the example portfolio's real past monthly returns.
  2. Optionally scale the average return down (the "cautious" setting halves it), because
     2018 onwards was a strong period and assuming it repeats would be optimistic.
  3. Build 2,000 possible futures by randomly re-drawing past months, adding the monthly
     contribution at the start of each month.
  4. For each future, record the first month the target is reached.
The spread of those months gives a fast case, a typical case and a slow case.
"""

import numpy as np
import pandas as pd

MAX_YEARS = 40
N_PATHS = 2000


def portfolio_monthly_returns(portfolio: pd.DataFrame, returns: pd.DataFrame,
                              stock_returns: pd.DataFrame | None = None) -> pd.Series:
    """
    Monthly return of the whole example portfolio (cash earns 0%). With `stock_returns` (v2) the portfolio holds
    individual stocks, so the stocks' own past returns are used (over the months where every stock has one); a
    sector row without stocks uses its sector group's return from `returns`.
    """
    if stock_returns is not None:
        from utils.stockportfolio import portfolio_returns
        return portfolio_returns(portfolio, stock_returns, returns)
    weights = portfolio.set_index("Ticker")["Weight"]
    sector_w = weights.drop("CASH", errors="ignore").reindex(returns.columns).fillna(0)
    return returns @ sector_w


def simulate_values(port_returns: pd.Series, start: float, monthly: float,
                    months: int = MAX_YEARS * 12, return_scale: float = 0.5,
                    n_paths: int = N_PATHS, seed: int = 7) -> np.ndarray:
    """
    Simulated portfolio values, shape (n_paths, months + 1).
    Value next month = (value now + monthly contribution) * (1 + drawn return).
    """
    r = port_returns.to_numpy()
    adjusted = r - r.mean() + r.mean() * return_scale  # same ups and downs, smaller average
    rng = np.random.default_rng(seed)
    draws = rng.choice(adjusted, size=(n_paths, months), replace=True)
    values = np.empty((n_paths, months + 1))
    values[:, 0] = start
    for t in range(months):
        values[:, t + 1] = (values[:, t] + monthly) * (1 + draws[:, t])
    return values


def months_to_target(values: np.ndarray, target: float) -> np.ndarray:
    """First month each simulated path reaches the target (inf if it never does)."""
    reached = values >= target
    first = np.argmax(reached, axis=1).astype(float)
    first[~reached.any(axis=1)] = np.inf
    return first


def summarise(values: np.ndarray, target: float, start: float, monthly: float,
              target_months: int | None) -> dict:
    """Fast / typical / slow time to target, chance of reaching it by the target date, and fan-chart data."""
    hits = months_to_target(values, target)
    fast, typical, slow = np.percentile(hits, [10, 50, 90])  # inf stays inf
    chance = float(np.mean(hits <= target_months)) if target_months is not None else None

    # Fan chart: show until the slow case reaches the target (or 40 years), at least 3 years
    shown = int(min(values.shape[1] - 1, max(36, slow if np.isfinite(slow) else values.shape[1] - 1)))
    shown = min(values.shape[1] - 1, int(shown * 1.1) + 1)
    p10, p50, p90 = np.percentile(values[:, :shown + 1], [10, 50, 90], axis=0)
    months = np.arange(shown + 1)
    fan = pd.DataFrame({
        "Month": months,
        "Date": pd.Timestamp.today().normalize() + pd.to_timedelta(months * 30.44, unit="D"),
        "Weak markets (1 in 10)": p10,
        "Typical": p50,
        "Strong markets (1 in 10)": p90,
        "Money you put in": start + monthly * months,
    })
    return {"fast": fast, "typical": typical, "slow": slow, "chance_by_target": chance, "fan": fan}


def describe_months(m: float) -> str:
    """'4 years 3 months', or a message if the target is never reached."""
    if not np.isfinite(m):
        return f"not within {MAX_YEARS} years"
    m = int(round(m))
    if m == 0:
        return "already reached"
    years, months = divmod(m, 12)
    parts = ([f"{years} year{'s' if years != 1 else ''}"] if years else []) + \
            ([f"{months} month{'s' if months != 1 else ''}"] if months else [])
    return " ".join(parts)


def date_after(m: float) -> str:
    if not np.isfinite(m):
        return "–"
    return (pd.Timestamp.today() + pd.DateOffset(months=int(round(m)))).strftime("%b %Y")
