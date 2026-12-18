"""
"Why this mix?": rule-based reasons for every weight in the example portfolio.

The reasons come from the optimiser's own numbers, so they are always true:
  * each sector's risk (yearly volatility) and the expected return the optimiser used,
    both ranked against the other 10 sectors;
  * where the weight ended up: at the 25% maximum, at the 2% minimum, or in between.

Why the position tells the story (mean-variance maths in plain words):
  at the best mix, every sector "in between" adds exactly as much benefit as risk at the
  margin. A sector stuck at the 25% maximum would still have been worth adding more of; a
  sector held at the 2% minimum would have been cut further if the rules allowed. Its "risk
  added" includes how much it moves with the other sectors, not only its own volatility.

The AI may re-phrase these reasons in the chat, but it is given them as facts and may not change them.
"""

import numpy as np
import pandas as pd

from utils.config import GROUPS, MAX_SECTOR_WEIGHT, MIN_SECTOR_WEIGHT, RISK_LEVELS
from utils.portfolio import PORTFOLIO_KINDS, estimate_inputs, portfolio_ratio, sector_weights

TOLERANCE = 0.003  # weights this close to a limit count as "at" the limit


def _ordinal(n: int) -> str:
    return f"{n}{'th' if 11 <= n % 100 <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _risk_phrase(rank: int, n: int) -> str:
    if rank == 1:
        return "the lowest risk"
    if rank == n:
        return "the highest risk"
    if rank <= n / 2:
        return f"the {_ordinal(rank)}-lowest risk"
    return f"the {_ordinal(n - rank + 1)}-highest risk"


def _return_phrase(rank: int, n: int) -> str:
    if rank == 1:
        return "the highest expected return"
    if rank == n:
        return "the lowest expected return"
    if rank <= n / 2:
        return f"the {_ordinal(rank)}-highest expected return"
    return f"the {_ordinal(n - rank + 1)}-lowest expected return"


def why_this_mix(level: int, returns: pd.DataFrame, kind: str = "risk", rf: float = 0.0,
                 betas: np.ndarray | None = None) -> dict:
    """
    Return a table with one reason per sector, plus summary sentences about the whole mix.
    kind: "risk" (the risk-level mix), "sharpe" or "treynor" (v2). rf = monthly risk-free rate (SOFR), betas = group betas.
    """
    settings = RISK_LEVELS[level]
    mu, sigma = estimate_inputs(returns)
    weights = sector_weights(level, returns, kind, rf, betas)
    equity_share = 1 - settings["cash"]
    n = len(mu)

    vol = np.sqrt(np.diag(sigma)) * np.sqrt(12)       # yearly volatility
    exp_ret = mu * 12                                  # yearly expected return used by the optimiser
    vol_rank = vol.argsort().argsort() + 1             # 1 = lowest risk
    ret_rank = (-exp_ret).argsort().argsort() + 1      # 1 = highest return
    ratio_name = {"sharpe": "Sharpe ratio", "treynor": "Treynor ratio"}.get(kind)
    if kind == "sharpe":                               # each group on its own: extra return per unit of risk
        own_ratio = (exp_ret - rf * 12) / vol
    elif kind == "treynor":                            # each group on its own: extra return per unit of beta
        own_ratio = (exp_ret - rf * 12) / betas
    ratio_rank = (-own_ratio).argsort().argsort() + 1 if ratio_name else None

    rows = []
    for i, ticker in enumerate(returns.columns):
        name, style = GROUPS[ticker]["sector"], GROUPS[ticker]["style"]
        facts = (f"{_risk_phrase(vol_rank[i], n)} of the {n} sector groups ({vol[i]:.0%} a year) and "
                 f"{_return_phrase(ret_rank[i], n)} ({exp_ret[i]:.1%} a year)")
        if ratio_name:
            facts += (f"; its own {ratio_name} was {own_ratio[i]:.2f}, "
                      f"{_ordinal(ratio_rank[i])}-highest of {n}" + (f" (beta {betas[i]:.2f})" if kind == "treynor" else ""))
        if weights[i] >= MAX_SECTOR_WEIGHT - TOLERANCE:
            role = "At the maximum"
            why = (f"Reached the {MAX_SECTOR_WEIGHT:.0%} maximum (of the shares part): for a {settings['name']} investor it was one "
                   f"of the most attractive sectors, with {facts}. The cap stops any one sector dominating.")
        elif weights[i] <= MIN_SECTOR_WEIGHT + TOLERANCE:
            role = "At the minimum"
            why = (f"Kept only at the {MIN_SECTOR_WEIGHT:.0%} minimum (of the shares part), for diversification: at your risk level "
                   f"its expected return didn't make up for the risk it adds to the mix. It has {facts}."
                   if not ratio_name else
                   f"Kept only at the {MIN_SECTOR_WEIGHT:.0%} minimum (of the shares part), for diversification: it adds less "
                   f"to the {ratio_name} of the whole mix than the other groups. It has {facts}.")
        else:
            role = "In between"
            why = (f"A middle share: more would add more risk than return at your risk level, but it still "
                   f"helps balance the mix. It has {facts}." if not ratio_name else
                   f"A middle share: it helps the {ratio_name} of the whole mix, but more of it would not help more. "
                   f"It has {facts}.")
        short = {"At the maximum": "Best return for its risk: capped at 25%" if not ratio_name else
                                   f"Strong {ratio_name}: capped at 25%",
                 "At the minimum": "Too risky for its return: kept at the 2% floor" if not ratio_name else
                                   f"Weak {ratio_name}: kept at the 2% floor",
                 "In between": "Balances the mix"}[role]
        rows.append({"Sector": name, "Ticker": ticker, "Style": style,
                     "Share of portfolio": weights[i] * equity_share, "Role": role, "In short": short,
                     "Yearly volatility": vol[i], "Expected return used": exp_ret[i], "Why": why})
    table = pd.DataFrame(rows).sort_values("Share of portfolio", ascending=False).reset_index(drop=True)

    styles = np.array([GROUPS[t]["style"] for t in returns.columns])
    def_vol, cyc_vol = vol[styles == "Defensive"].mean(), vol[styles == "Cyclical"].mean()
    def_share = weights[styles == "Defensive"].sum() * equity_share
    cyc_share = weights[styles == "Cyclical"].sum() * equity_share
    # Two short lines for the page (v1.6); the longer summary below goes to the AI and the "details" section
    short_summary = [
        f"**Cash {settings['cash']:.0%}** comes from your risk level. **Defensive {def_share:.0%} / cyclical "
        f"{cyc_share:.0%}**: defensive groups moved less in the past ({def_vol:.0%} vs {cyc_vol:.0%} a year).",
        f"Every group keeps {MIN_SECTOR_WEIGHT:.0%}–{MAX_SECTOR_WEIGHT:.0%} of the shares part. Expected returns are "
        "smoothed past averages: inputs, not predictions.",
    ]
    summary = [
        f"**Cash {settings['cash']:.0%}:** set by your risk level ({settings['name']}). More cautious levels "
        f"keep a bigger safety buffer that doesn't fall when markets do.",
        f"**Defensive {def_share:.0%} vs cyclical {cyc_share:.0%}:** in the data, defensive sectors had an "
        f"average volatility of {def_vol:.0%} a year against {cyc_vol:.0%} for cyclical sectors. Your risk "
        f"aversion (λ = {settings['lambda']}) decides how much that lower risk is worth to you.",
        f"**Rules:** every sector keeps at least {MIN_SECTOR_WEIGHT:.0%} and none gets more than "
        f"{MAX_SECTOR_WEIGHT:.0%} of the shares part, so the mix stays spread across all {n} sector groups.",
        "**Expected returns** are each sector's past average pulled halfway towards the average of all "
        "sectors, because a few years of data are a noisy guide. They are inputs, not predictions.",
    ]
    if ratio_name:
        mine = portfolio_ratio(weights, mu, sigma, settings["cash"], rf, kind, betas)
        base = portfolio_ratio(sector_weights(level, returns, "risk"), mu, sigma, settings["cash"], rf, kind, betas)
        objective = ("the extra return over the risk-free rate (SOFR) for each unit of ups and downs (volatility)"
                     if kind == "sharpe" else
                     "the extra return over the risk-free rate (SOFR) for each unit of market risk (beta, how much it "
                     "moves with the S&P 500)")
        line = (f"**{PORTFOLIO_KINDS[kind]}:** these weights were chosen to make {objective} as large as possible, with "
                f"the same cash share and the same {MIN_SECTOR_WEIGHT:.0%}–{MAX_SECTOR_WEIGHT:.0%} limits. On the past data "
                f"its {ratio_name} is {mine:.2f}, against {base:.2f} for the risk-level mix. These are inputs from past "
                f"data, not predictions." if mine is not None and base is not None else
                f"**{PORTFOLIO_KINDS[kind]}:** chosen to make {objective} as large as possible.")
        summary.insert(0, line)
        short_summary.insert(0, line)
    return {"table": table, "summary": summary, "short_summary": short_summary}


def reasons_for_ai(why: dict) -> dict:
    """Compact version of the reasons to add to the AI's facts."""
    return {
        "summary": [s.replace("**", "") for s in why["summary"]],
        "per_sector": {row["Sector"]: f"{row['Role']}: {row['Why']}" for row in why["table"].to_dict("records")},
    }


def stock_reasons(portfolio: pd.DataFrame, scored: pd.DataFrame, replaced: dict[str, str] | None = None,
                  news: pd.DataFrame | None = None) -> pd.DataFrame:
    """
    One reason per stock in the portfolio: its rank and score in its sector group and the numbers behind them.
    `replaced` = {old ticker: new ticker}: a stock the user chose from the ranked list is described as such.
    """
    chosen = {new: old for old, new in (replaced or {}).items()}
    rows = []
    sizes = scored[scored["eligible"]].groupby("group_id").size().to_dict()
    for r in portfolio.itertuples():
        if r.Ticker == "CASH" or r.Ticker not in scored.index:
            continue
        m = scored.loc[r.Ticker]
        bits = []
        if pd.notna(m["treynor"]):
            bits.append(f"Treynor ratio {m['treynor']:.2f}")
        if pd.notna(m["beta"]):
            bits.append(f"beta {m['beta']:.2f}")
        if pd.notna(m["pe"]):
            bits.append(f"P/E {m['pe']:.1f}" + (f" ({m['pe_vs_sector_median']:.1f}× the sector median)"
                                                if pd.notna(m["pe_vs_sector_median"]) else ""))
        for key, label in (("return_1y", "1-year return vs sector"), ("return_3y", "3-year return vs sector")):
            if pd.notna(m[key]):
                bits.append(f"{label} {m[key]:+.0%}")
        if pd.notna(m["roe"]):
            bits.append(f"return on equity {m['roe']:.0%}")
        elif pd.notna(m["debt_to_equity"]):
            bits.append(f"debt-to-equity {m['debt_to_equity'] / 100:.2f}")
        skipped = f" Not available, so left out of the score: {m['missing']}." if m["missing"] else ""
        rank = f"{int(m['rank_in_group'])} of {sizes.get(m['group_id'], 0)}" if pd.notna(m["rank_in_group"]) else "not ranked"
        mine = (f"You chose this stock from the ranked list to replace {scored.loc[chosen[r.Ticker], 'name'] if chosen[r.Ticker] in scored.index else chosen[r.Ticker]}. "
                if r.Ticker in chosen else "")
        from utils.stocknews import sentiment_text
        headlines = (f" News over the last 5 days (not part of the score): {sentiment_text(news.loc[r.Ticker, 'sentiment'])} "
                     f"from {int(news.loc[r.Ticker, 'headlines'])} headline(s)."
                     if news is not None and r.Ticker in news.index else "")
        why = (f"{mine}Ranked {rank} in {r.Sector} on past data, with a score of {m['score']:.0f} out of 100 "
               f"({'; '.join(bits)}).{skipped}{headlines} The score only orders stocks by past numbers; it is not a forecast.")
        rows.append({"Ticker": r.Ticker, "Name": r.Name, "Sector": r.Sector, "Share of portfolio": r.Weight,
                     "Rank in sector": rank, "Score": float(m["score"]), "Why": why})
    return pd.DataFrame(rows)
