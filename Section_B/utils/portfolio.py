"""
Portfolio maths: price data, return estimates, the sector optimiser and the back-test.

The equity part of the portfolio uses the mean-variance rule from Section A:
    maximise   w'mu - (lambda / 2) * w' Sigma w
with three extra rules so the result is sensible for a beginner:
    * weights add up to 1   (fully invested in the equity part)
    * no short selling      (every weight >= 0)
    * no sector above 25%   (spreads the risk)
    * every sector group at least 2% (v1.2: real diversification; 9 groups since v1.5)
The cash share for each risk level is set in config.RISK_LEVELS.
"""

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from utils.config import (GROUPS, MAX_SECTOR_WEIGHT, MIN_SECTOR_WEIGHT, PRICE_START_DATE,
                          PRICES_CACHE, RISK_LEVELS, SECTORS)


class DataUnavailable(Exception):
    """Raised when neither the live download nor the saved copy is available."""


# ----------------------------------------------------------------------------
# Data
# ----------------------------------------------------------------------------
def download_prices() -> pd.DataFrame:
    """Download month-end adjusted prices for the 11 sector ETFs from Yahoo Finance."""
    import yfinance as yf  # imported here so the rest of the app works without it

    raw = yf.download(list(SECTORS), start=PRICE_START_DATE, interval="1mo",
                      auto_adjust=True, progress=False)
    if raw is None or raw.empty:
        raise DataUnavailable("Yahoo Finance returned no data.")
    prices = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw
    prices = prices[list(SECTORS)].dropna(how="all")
    # yfinance can include the current, unfinished month: drop it
    today = pd.Timestamp.today()
    if prices.index[-1].year == today.year and prices.index[-1].month == today.month:
        prices = prices.iloc[:-1]
    if prices.isna().any().any() or len(prices) < 36:
        raise DataUnavailable("Downloaded price data is incomplete.")
    return prices


def load_prices() -> tuple[pd.DataFrame, str]:
    """
    Get prices: try a live download first and save it as the backup copy;
    if that fails, use the backup copy saved in data/.
    Returns (prices, description of the source).
    """
    try:
        prices = download_prices()
        prices.to_csv(PRICES_CACHE)
        return prices, f"Yahoo Finance (downloaded live, up to {prices.index[-1]:%b %Y})"
    except Exception as live_error:  # network down, yfinance error, etc.
        if PRICES_CACHE.exists():
            prices = pd.read_csv(PRICES_CACHE, index_col=0, parse_dates=True)
            return prices, (f"saved copy in data/ (up to {prices.index[-1]:%b %Y}); "
                            f"the live download failed")
        raise DataUnavailable(
            "Couldn't download sector prices and there is no saved copy. "
            "Check your internet connection, or run `python refresh_data.py` once."
        ) from live_error


def monthly_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Simple monthly returns of the 11 ETFs, R_t = P_t / P_{t-1} - 1."""
    return prices.pct_change().dropna()


def group_returns(etf_returns: pd.DataFrame) -> pd.DataFrame:
    """
    Monthly returns of the 9 sector groups (v1.5): each group is an equal-weighted mix of its ETFs,
    rebalanced monthly. Columns are the group ids (TECH, INDM, ...). Everything that builds or tests
    portfolios uses these group returns.
    """
    return pd.DataFrame({gid: etf_returns[g["etfs"]].mean(axis=1) for gid, g in GROUPS.items()})


def estimate_inputs(returns: pd.DataFrame, shrink: float = 0.5) -> tuple[np.ndarray, np.ndarray]:
    """
    Monthly expected returns (mu) and covariance matrix (Sigma).

    Average returns from a few years of data are very noisy, so each sector's mean
    is pulled halfway towards the average of all sectors ("shrinkage"). Without this,
    the optimiser would put as much as allowed into whichever sector happened to do
    best in the sample.
    """
    sample_mu = returns.mean().to_numpy()
    mu = (1 - shrink) * sample_mu + shrink * sample_mu.mean()
    sigma = returns.cov().to_numpy()
    return mu, sigma


def optimise_weights(mu: np.ndarray, sigma: np.ndarray, risk_aversion: float,
                     max_weight: float = MAX_SECTOR_WEIGHT,
                     min_weight: float = MIN_SECTOR_WEIGHT) -> np.ndarray:
    """Long-only mean-variance weights between a floor and a cap per sector (solved with SLSQP)."""
    n = len(mu)

    def negative_utility(w):
        return -(w @ mu - 0.5 * risk_aversion * w @ sigma @ w)

    result = minimize(
        negative_utility,
        x0=np.full(n, 1 / n),
        bounds=[(min_weight, max_weight)] * n,
        constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}],
        method="SLSQP",
    )
    if not result.success:
        return np.full(n, 1 / n)  # safe fallback: equal weights
    weights = np.clip(result.x, 0, None)
    weights[weights < 0.02] = 0.0  # drop tiny positions (< 2% of the shares part)
    return weights / weights.sum()


# ----------------------------------------------------------------------------
# v2: three ways to choose the sector weights (same cash share, 25% cap and 2% floor for all three)
# ----------------------------------------------------------------------------
PORTFOLIO_KINDS = {
    "risk": "Risk-level mix",
    "sharpe": "Highest Sharpe ratio",
    "treynor": "Highest Treynor ratio",
}


def _ratio(excess: float, denominator: float) -> float:
    """excess / denominator for a positive excess return. A negative excess is scaled the other way
    (excess x denominator), so the optimiser always prefers 'less negative' and the curve has no jump at 0."""
    if denominator <= 1e-12:
        return -1e6
    return excess / denominator if excess > 0 else excess * denominator


def optimise_ratio(mu: np.ndarray, sigma: np.ndarray, cash: float, rf: float, kind: str,
                   betas: np.ndarray | None = None, max_weight: float = MAX_SECTOR_WEIGHT,
                   min_weight: float = MIN_SECTOR_WEIGHT) -> np.ndarray:
    """
    Sector weights (adding to 1 inside the shares part) that give the highest Sharpe or Treynor ratio of the WHOLE
    portfolio, with the same rules as optimise_weights: no short selling, every group between the floor and the cap,
    and the cash share of the risk level (cash earns 0%, as in the back-test). `rf` is the monthly risk-free rate (SOFR).
        Sharpe  = (portfolio return - rf) / portfolio volatility
        Treynor = (portfolio return - rf) / portfolio beta           (beta against the S&P 500)
    """
    if kind not in ("sharpe", "treynor"):
        raise ValueError(f"Unknown portfolio kind '{kind}'.")
    if kind == "treynor" and betas is None:
        raise ValueError("Treynor needs the betas of the sector groups.")
    n, k = len(mu), 1 - cash

    def negative_ratio(w):
        excess = k * float(w @ mu) - rf
        denominator = k * float(np.sqrt(max(w @ sigma @ w, 0.0))) if kind == "sharpe" else k * float(w @ betas)
        return -_ratio(excess, denominator)

    best = None
    for start in (np.full(n, 1 / n), optimise_weights(mu, sigma, 4.0, max_weight, min_weight)):
        result = minimize(negative_ratio, x0=start, bounds=[(min_weight, max_weight)] * n,
                          constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}], method="SLSQP")
        if result.success and (best is None or result.fun < best.fun):
            best = result
    if best is None:
        return np.full(n, 1 / n)
    weights = np.clip(best.x, 0, None)
    return weights / weights.sum()


def portfolio_ratio(weights: np.ndarray, mu: np.ndarray, sigma: np.ndarray, cash: float, rf: float, kind: str,
                    betas: np.ndarray | None = None):
    """The yearly Sharpe or Treynor ratio of the whole portfolio for these sector weights (None if it cannot be worked out)."""
    k = 1 - cash
    excess = (k * float(weights @ mu) - rf) * 12
    denominator = (k * float(np.sqrt(max(weights @ sigma @ weights, 0.0))) * np.sqrt(12) if kind == "sharpe"
                   else k * float(weights @ betas))
    return excess / denominator if denominator > 1e-12 else None


def group_betas(returns: pd.DataFrame, market: pd.Series, months: int = 60) -> np.ndarray:
    """Beta of each sector group (equal-weight mix of its ETFs) against the S&P 500, from the last `months` months."""
    both = pd.concat([returns, market.rename("_m")], axis=1, join="inner").dropna().tail(months)
    var = both["_m"].var()
    return np.array([both[c].cov(both["_m"]) / var for c in returns.columns])


def sector_weights(level: int, returns: pd.DataFrame, kind: str = "risk", rf: float = 0.0,
                   betas: np.ndarray | None = None) -> np.ndarray:
    """The weights inside the shares part for one of the three kinds of portfolio."""
    settings = RISK_LEVELS[level]
    mu, sigma = estimate_inputs(returns)
    if kind == "risk":
        return optimise_weights(mu, sigma, settings["lambda"])
    return optimise_ratio(mu, sigma, settings["cash"], rf, kind, betas)


def build_portfolio(level: int, returns: pd.DataFrame, kind: str = "risk", rf: float = 0.0,
                    betas: np.ndarray | None = None) -> pd.DataFrame:
    """
    Full example portfolio for a risk level: cash share + sector weights.
    Weights in the table are shares of the WHOLE portfolio (they add up to 100%).
    kind: "risk" (mean-variance, the default), "sharpe" or "treynor" (see optimise_ratio).
    """
    settings = RISK_LEVELS[level]
    equity_w = sector_weights(level, returns, kind, rf, betas)
    equity_share = 1 - settings["cash"]

    rows = [{"Ticker": gid, "ETFs": " + ".join(GROUPS[gid]["etfs"]), "Sector": GROUPS[gid]["sector"],
             "Style": GROUPS[gid]["style"], "Weight": w * equity_share}
            for gid, w in zip(returns.columns, equity_w)]
    if settings["cash"] > 0:
        rows.append({"Ticker": "CASH", "ETFs": "–", "Sector": "Cash", "Style": "Cash",
                     "Weight": settings["cash"]})
    table = pd.DataFrame(rows).sort_values("Weight", ascending=False).reset_index(drop=True)
    return table


# ----------------------------------------------------------------------------
# Back-test (what this mix WOULD have done in the past)
# ----------------------------------------------------------------------------
def backtest(portfolio: pd.DataFrame, returns: pd.DataFrame, start_value: float = 1000.0) -> pd.Series:
    """
    Value of `start_value` invested in the portfolio, rebalanced every month.
    Cash is assumed to earn 0% (a cautious simplification).
    """
    weights = portfolio.set_index("Ticker")["Weight"]
    sector_w = weights.drop("CASH", errors="ignore").reindex(returns.columns).fillna(0)
    port_ret = returns @ sector_w  # cash part adds 0
    value = start_value * (1 + port_ret).cumprod()
    first = pd.Series([start_value], index=[returns.index[0] - pd.offsets.MonthEnd(1)])
    return pd.concat([first, value])


def ratio_stats(portfolio_returns: pd.Series, market: pd.Series, rf: pd.Series) -> dict:
    """
    Sharpe and Treynor ratio of a portfolio's monthly returns over the months where all three series exist.
    Yearly numbers: (average monthly return - rf) x 12, divided by yearly volatility (Sharpe) or beta (Treynor).
    A value is None when it cannot be worked out (too few months, no variation, beta near zero).
    """
    both = pd.concat([portfolio_returns.rename("p"), market.rename("m"), rf.rename("rf")], axis=1, join="inner").dropna()
    if len(both) < 12:
        return {"Sharpe ratio": None, "Treynor ratio": None, "Beta": None}
    excess = float((both["p"] - both["rf"]).mean() * 12)
    vol = float(both["p"].std() * np.sqrt(12))
    var_m = float(both["m"].var())
    beta = float(both["p"].cov(both["m"]) / var_m) if var_m > 0 else None
    return {"Sharpe ratio": excess / vol if vol > 0 else None,
            "Treynor ratio": excess / beta if beta is not None and beta > 0.1 else None,
            "Beta": beta}


def performance_stats(value: pd.Series) -> dict:
    """Annualised summary statistics for a back-test value series."""
    rets = value.pct_change().dropna()
    drawdown = value / value.cummax() - 1
    rolling_12m = (1 + rets).rolling(12).apply(np.prod, raw=True) - 1
    return {
        "Average yearly return": rets.mean() * 12,
        "Yearly volatility": rets.std() * np.sqrt(12),
        "Worst month": rets.min(),
        "Worst 12 months": rolling_12m.min(),
        "Biggest fall from a peak": drawdown.min(),
        "Final value": value.iloc[-1],
    }


def sector_risk_return(returns: pd.DataFrame) -> pd.DataFrame:
    """Annualised average return and volatility for each sector group (for the Learn page)."""
    out = pd.DataFrame({
        "Sector": [GROUPS[t]["sector"] for t in returns.columns],
        "Style": [GROUPS[t]["style"] for t in returns.columns],
        "Average yearly return": returns.mean().to_numpy() * 12,
        "Yearly volatility": returns.std().to_numpy() * np.sqrt(12),
    }, index=returns.columns)
    return out


def diversification_curve(returns: pd.DataFrame, trials: int = 300, seed: int = 42) -> pd.DataFrame:
    """
    Average volatility of equal-weight portfolios holding k randomly chosen sector groups,
    for k = 1..9. Shows how spreading money across sectors lowers risk.
    """
    rng = np.random.default_rng(seed)
    cols = returns.columns.to_numpy()
    rows = []
    for k in range(1, len(cols) + 1):
        vols = []
        for _ in range(trials):
            pick = rng.choice(cols, size=k, replace=False)
            vols.append(returns[pick].mean(axis=1).std() * np.sqrt(12))
        rows.append({"Number of sectors": k, "Average yearly volatility": float(np.mean(vols))})
    return pd.DataFrame(rows)


def compare_levels(level: int, returns: pd.DataFrame) -> list[dict]:
    """The user's level and the levels either side of it, each with its portfolio and past statistics."""
    out = []
    for lvl in (level - 1, level, level + 1):
        if lvl not in RISK_LEVELS:
            continue
        port = build_portfolio(lvl, returns)
        out.append({"level": lvl, "name": RISK_LEVELS[lvl]["name"], "portfolio": port,
                    "stats": performance_stats(backtest(port, returns)), "is_user": lvl == level})
    return out
