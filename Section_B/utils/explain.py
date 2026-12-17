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
from utils.portfolio import estimate_inputs, optimise_weights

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


def why_this_mix(level: int, returns: pd.DataFrame) -> dict:
    """Return a table with one reason per sector, plus summary sentences about the whole mix."""
    settings = RISK_LEVELS[level]
    mu, sigma = estimate_inputs(returns)
    weights = optimise_weights(mu, sigma, settings["lambda"])
    equity_share = 1 - settings["cash"]
    n = len(mu)

    vol = np.sqrt(np.diag(sigma)) * np.sqrt(12)       # yearly volatility
    exp_ret = mu * 12                                  # yearly expected return used by the optimiser
    vol_rank = vol.argsort().argsort() + 1             # 1 = lowest risk
    ret_rank = (-exp_ret).argsort().argsort() + 1      # 1 = highest return

    rows = []
    for i, ticker in enumerate(returns.columns):
        name, style = GROUPS[ticker]["sector"], GROUPS[ticker]["style"]
        facts = (f"{_risk_phrase(vol_rank[i], n)} of the {n} sector groups ({vol[i]:.0%} a year) and "
                 f"{_return_phrase(ret_rank[i], n)} ({exp_ret[i]:.1%} a year)")
        if weights[i] >= MAX_SECTOR_WEIGHT - TOLERANCE:
            role = "At the maximum"
            why = (f"Reached the {MAX_SECTOR_WEIGHT:.0%} maximum (of the shares part): for a {settings['name']} investor it was one "
                   f"of the most attractive sectors, with {facts}. The cap stops any one sector dominating.")
        elif weights[i] <= MIN_SECTOR_WEIGHT + TOLERANCE:
            role = "At the minimum"
            why = (f"Kept only at the {MIN_SECTOR_WEIGHT:.0%} minimum (of the shares part), for diversification: at your risk level "
                   f"its expected return didn't make up for the risk it adds to the mix. It has {facts}.")
        else:
            role = "In between"
            why = (f"A middle share: more would add more risk than return at your risk level, but it still "
                   f"helps balance the mix. It has {facts}.")
        short = {"At the maximum": "Best return for its risk: capped at 25%",
                 "At the minimum": "Too risky for its return: kept at the 2% floor",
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
    return {"table": table, "summary": summary, "short_summary": short_summary}


def reasons_for_ai(why: dict) -> dict:
    """Compact version of the reasons to add to the AI's facts."""
    return {
        "summary": [s.replace("**", "") for s in why["summary"]],
        "per_sector": {row["Sector"]: f"{row['Role']}: {row['Why']}" for row in why["table"].to_dict("records")},
    }
