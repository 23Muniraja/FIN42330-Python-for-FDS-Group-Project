"""
Maths and scoring for the Learn page examples and quizzes (v1.13). Plain Python, no Streamlit,
so every number can be tested. The page (views/learn.py) only draws the results.
"""

import random

import pandas as pd


# ----------------------------------------------------------------------------
# Quizzes: the first option written in utils/education.py is the correct one; the page shows them shuffled
# ----------------------------------------------------------------------------
def quiz_options(slug: str, number: int, question: dict) -> list[str]:
    """The answer options in a fixed (but shuffled) order, the same on every run for the same question."""
    options = list(question["options"])
    random.Random(f"{slug}-{number}").shuffle(options)
    return options


def score_quiz(quiz: list[dict], picks: list[str | None]) -> dict:
    """Mark a quiz. `picks` has one chosen option text (or None) per question."""
    results = [{"correct": pick == q["options"][0], "pick": pick, "answer": q["options"][0], "why": q["why"]}
               for q, pick in zip(quiz, picks)]
    return {"score": sum(r["correct"] for r in results), "total": len(quiz), "results": results}


# ----------------------------------------------------------------------------
# Topic 4: diversification (uses the real sector curve from utils/portfolio.diversification_curve)
# ----------------------------------------------------------------------------
def diversification_point(curve: pd.DataFrame, n: int) -> dict:
    """Typical yearly risk when holding n sectors, compared with holding just one."""
    by_n = curve.set_index("Number of sectors")["Average yearly volatility"]
    n = int(min(max(n, by_n.index.min()), by_n.index.max()))
    one, now = float(by_n.iloc[0]), float(by_n.loc[n])
    return {"n": n, "risk": now, "risk_one": one, "fall": (one - now) / one if one else 0.0}


# ----------------------------------------------------------------------------
# Topic 5: one sector's past facts (uses utils/portfolio.sector_risk_return)
# ----------------------------------------------------------------------------
def sector_facts(table: pd.DataFrame, sector: str) -> dict:
    row = table[table["Sector"] == sector].iloc[0]
    return {"sector": sector, "style": row["Style"], "volatility": float(row["Yearly volatility"]),
            "avg_return": float(row["Average yearly return"]),
            "most_volatile": bool(row["Yearly volatility"] >= table["Yearly volatility"].max() - 1e-12)}


# ----------------------------------------------------------------------------
# Topic 7: what inflation does to cash
# ----------------------------------------------------------------------------
def cash_after_inflation(amount: float, interest: float, inflation: float, years: int) -> dict:
    """Cash left after `years` at `interest`, and what it can buy in today's prices. Rates are fractions (0.02)."""
    nominal = amount * (1 + interest) ** years
    real = amount * ((1 + interest) / (1 + inflation)) ** years
    return {"nominal": nominal, "real": real, "lost": amount - real}


# ----------------------------------------------------------------------------
# Topic 8: drift and rebalancing
# ----------------------------------------------------------------------------
def drift_example(total: float, shares_pct: float, shares_growth: float, cash_growth: float) -> dict:
    """
    Start with `shares_pct` (0-1) of `total` in shares and the rest in cash, let each grow by its rate for a year,
    then say how far the mix has drifted and how much to move to get back to the start.
    """
    shares0, cash0 = total * shares_pct, total * (1 - shares_pct)
    shares1, cash1 = shares0 * (1 + shares_growth), cash0 * (1 + cash_growth)
    new_total = shares1 + cash1
    now_pct = shares1 / new_total if new_total else 0.0
    move = shares1 - new_total * shares_pct            # positive: move this much from shares to cash
    return {"shares": shares1, "cash": cash1, "total": new_total, "shares_pct_now": now_pct,
            "drift": now_pct - shares_pct, "move_to_cash": move}


# ----------------------------------------------------------------------------
# Topic 11: spot the red flags
# ----------------------------------------------------------------------------
def score_flags(picked: list[int], correct: list[int]) -> dict:
    picked, correct = set(picked), set(correct)
    return {"found": sorted(picked & correct), "missed": sorted(correct - picked),
            "extra": sorted(picked - correct), "perfect": picked == correct}
