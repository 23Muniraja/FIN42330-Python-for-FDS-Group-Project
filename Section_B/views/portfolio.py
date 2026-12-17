"""My example portfolio: risk level, sector split, past back-test and the AI explanation."""

import json

import pandas as pd
import streamlit as st

from utils import charts
from utils.config import RISK_LEVELS
from utils.llm import (build_portfolio_facts, explain_portfolio, fallback_explanation,
                       gemini_available)
from utils.portfolio import DataUnavailable, backtest, build_portfolio, performance_stats
from utils.ui import cached_returns, disclaimer

st.title("📊 My example portfolio")

result = st.session_state.result
profile = st.session_state.profile
if not result or not profile:
    st.info("Finish your profile and the 10 questions first, then your example portfolio appears here.")
    st.page_link("views/profile.py", label="Go to the questionnaire →", icon="📝")
    st.stop()

level = result["level"]
settings = RISK_LEVELS[level]

# ----------------------------------------------------------------------------
# Risk level
# ----------------------------------------------------------------------------
st.header(f"Your risk level: {level} of 5 – {settings['name']}")
m1, m2, m3 = st.columns(3)
m1.metric("Risk level", f"{level} / 5", settings["name"], delta_color="off")
m2.metric("Cash safety buffer", f"{settings['cash']:.0%}")
m3.metric("Risk aversion (λ)", settings["lambda"],
          help="Higher λ = the calculation penalises risk more. Section A of the project used λ = 3.")

left, right = st.columns([1.1, 1])
with left:
    st.pyplot(charts.score_bars(result["capacity"], result["willingness"]), width="stretch")
with right:
    st.markdown("**How we got here**")
    st.markdown(
        f"- *Ability to take risk* (your situation): **{result['capacity']:.1f} / 5**\n"
        f"- *Comfort with risk* (your feelings and goal): **{result['willingness']:.1f} / 5**\n"
        f"- We use the **lower** of the two, so your level is never above what you can afford."
    )
    for reason in result["reasons"]:
        st.warning(reason, icon="🛡️")

# ----------------------------------------------------------------------------
# Portfolio (calculated in Python)
# ----------------------------------------------------------------------------
st.divider()
st.header("How your example portfolio is split")
try:
    returns, source = cached_returns()
except DataUnavailable as err:
    st.error(str(err))
    st.stop()

portfolio = build_portfolio(level, returns)
value = backtest(portfolio, returns)
stats = performance_stats(value)

st.pyplot(charts.style_split(portfolio), width="stretch")
c1, c2 = st.columns([1.3, 1])
with c1:
    st.pyplot(charts.allocation_bar(portfolio), width="stretch")
with c2:
    st.markdown("**The holdings**")
    table = portfolio.copy()
    table["Weight"] = table["Weight"].map("{:.1%}".format)
    st.dataframe(table, hide_index=True, width="stretch")
    st.caption(
        "**Defensive** sectors sell everyday essentials and tend to move less. "
        "**Cyclical** sectors move more with the economy. No sector gets more than 25% "
        "of the shares part. Tickers are US sector ETFs, used here only as examples."
    )

# ----------------------------------------------------------------------------
# Past back-test
# ----------------------------------------------------------------------------
st.divider()
st.header("How this mix behaved in the past")
st.pyplot(charts.backtest_line(value), width="stretch")
s1, s2, s3, s4 = st.columns(4)
s1.metric("Average yearly return", f"{stats['Average yearly return']:.1%}")
s2.metric("Yearly ups and downs (volatility)", f"{stats['Yearly volatility']:.1%}")
s3.metric("Worst single month", f"{stats['Worst month']:.1%}")
s4.metric("Biggest fall from a peak", f"{stats['Biggest fall from a peak']:.1%}")
st.caption(
    f"Monthly data from {returns.index[0]:%b %Y} to {returns.index[-1]:%b %Y}; source: {source}. "
    "Rebalanced monthly, cash assumed to earn 0%, no fees or taxes. The weights were chosen "
    "using this same data, so the past results look better than a real investor would "
    "have seen. **Past performance does not predict future returns.**"
)

# ----------------------------------------------------------------------------
# AI explanation
# ----------------------------------------------------------------------------
st.divider()
st.header("🤖 Explain it to me")
st.caption("The AI explains the numbers above. It doesn't choose them, and it never sees your name or gender.")

if st.button("Explain my example portfolio", type="primary",
             disabled=st.session_state.explanation is not None):
    facts = build_portfolio_facts(profile, st.session_state.answers, result,
                                  settings["name"], portfolio, stats)
    with st.spinner("Writing a plain-English explanation…"):
        text, error = explain_portfolio(facts)
    if error:
        st.warning(f"{error} Here's a simple explanation instead.")
        text = fallback_explanation(result, settings["name"], portfolio)
    st.session_state.explanation = text

if st.session_state.explanation:
    with st.container(border=True):
        st.markdown(st.session_state.explanation)
    if st.button("Write a new explanation"):
        st.session_state.explanation = None
        st.rerun()
elif not gemini_available():
    st.caption("🔴 No Gemini key found, so a simple built-in explanation will be shown.")

# ----------------------------------------------------------------------------
# Download (no name or gender included)
# ----------------------------------------------------------------------------
summary = {
    "risk_level": level, "risk_level_name": settings["name"],
    "capacity_score": result["capacity"], "willingness_score": result["willingness"],
    "portfolio": {r.Sector: round(r.Weight, 4) for r in portfolio.itertuples()},
    "note": "Educational example, not financial advice.",
}
st.download_button("Download my results (JSON)", json.dumps(summary, indent=2),
                   file_name="my_example_portfolio.json", mime="application/json")
st.page_link("views/sentiment.py", label="Next: see today's market mood for these sectors →", icon="📰")

disclaimer()
