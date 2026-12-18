"""
Markets (v2): the top performing stocks of each sector group, by score and by return, and the lists of companies in the
S&P 500, the S&P SmallCap 600 and the sector indices. Everything here is a ranked screen of past data, not advice.
"""

import streamlit as st

from utils.config import GROUPS, SAMPLE_PER_GROUP, SAMPLE_SIZE, STOCK_WARNINGS
from utils.markets import (RETURN_PERIODS, constituent_table, period_label, screen_text, sector_counts, top_by_return,
                           top_by_score)
from utils.stockscore import METRIC_LABELS
from utils.ui import cached_stock_bundle, disclaimer
from utils.universe import LICENCE, LICENCE_URL, load_constituents, source_note

st.title(":material/monitoring: Markets")
st.markdown("Which stocks of each sector group did best on past data, and who is in each stock index. "
            "These are **ranked screens of past numbers**: they show what happened, not what will happen, and "
            "they are not advice.")

# ----------------------------------------------------------------------------
# a) Top performing stocks by sector
# ----------------------------------------------------------------------------
st.header(":material/leaderboard: Top performing stocks by sector")
try:
    bundle = cached_stock_bundle()
except Exception as err:
    bundle = None
    st.warning(f"Stock data isn't available right now ({err}), so the top lists can't be shown. "
               "The lists of companies below still work.", icon=":material/cloud_off:")

st.warning("\n".join(f"- {w}" for w in STOCK_WARNINGS), icon=":material/warning:")
if bundle:
    names = {gid: g["sector"] for gid, g in GROUPS.items()}
    group_id = st.selectbox("Sector", list(names), format_func=names.get, key="markets_group")
    scored, prices = bundle["scored"], bundle["prices"]
    by_score, by_return = st.tabs(["By stock score", "By return"])
    with by_score:
        table = top_by_score(scored, group_id)
        st.caption(f"The best-scoring stocks in {names[group_id]}, from the sample of {SAMPLE_SIZE} S&P 500 stocks "
                   f"({SAMPLE_PER_GROUP} per sector group). The score (0-100) is the average rank in this sector group on "
                   + ", ".join(METRIC_LABELS.values()) +
                   f". Prices up to {prices.index[-1]:%b %Y}. A number that is missing is skipped in the score and "
                   "shown as \"not available\".")
        st.dataframe(screen_text(table), hide_index=True, width="stretch", column_config={
            "Score": st.column_config.TextColumn("Score (0-100)"),
            "Treynor ratio": st.column_config.TextColumn(help="Extra return over SOFR per unit of beta, last 60 months."),
            "Beta": st.column_config.TextColumn(help="How much it moves with the S&P 500."),
            "P/E": st.column_config.TextColumn(help="Trailing price/earnings; \"not available\" if the data has none.")})
    with by_return:
        label = st.segmented_control("Period", list(RETURN_PERIODS), default="1 year", key="markets_period") or "1 year"
        months = RETURN_PERIODS[label]
        table = top_by_return(scored, prices, group_id, months)
        st.caption(f"Total return over the period **{period_label(prices, months)}** (month-end prices, dividends "
                   f"included), for the sample stocks in {names[group_id]}. Past returns do not predict future returns.")
        st.dataframe(table, hide_index=True, width="stretch", column_config={
            "Return": st.column_config.NumberColumn("Return", format="percent"),
            "Score": st.column_config.NumberColumn("Score (0-100)", format="%.0f")})
    st.caption("Stocks that did well in the past do not necessarily do well in the future. Scores and returns use past "
               "data and are not recommendations.")

# ----------------------------------------------------------------------------
# b) Lists of companies
# ----------------------------------------------------------------------------
st.divider()
st.header(":material/list_alt: Who is in each index")
try:
    companies, sources = load_constituents()
except FileNotFoundError:
    st.error("The saved company lists are missing. Run `python refresh_data.py` once (needs internet).")
    disclaimer()
    st.stop()

large, small, sector = st.tabs(["S&P 500 (large cap)", "S&P SmallCap 600 (small cap)", "Sector indices"])
with large:
    n = int((companies["index"] == "S&P 500").sum())
    st.markdown(f"**{n} companies.** The S&P 500 holds large US companies.")
    st.dataframe(constituent_table(companies, "S&P 500"), hide_index=True, width="stretch", height=420)
with small:
    n = int((companies["index"] == "S&P 600").sum())
    st.markdown(f"**{n} companies.** The S&P SmallCap 600 holds smaller US companies (the Russell 2000 is not used).")
    st.dataframe(constituent_table(companies, "S&P 600"), hide_index=True, width="stretch", height=420)
with sector:
    st.markdown("The sector indices are the 11 GICS sectors of the S&P 500. Pick one to see its companies.")
    counts = sector_counts(companies, "S&P 500")
    left, right = st.columns([1, 2])
    left.dataframe(counts, hide_index=True, width="stretch")
    chosen = right.selectbox("Sector", list(counts["Sector"]), key="markets_sector")
    right.dataframe(constituent_table(companies, "S&P 500", chosen), hide_index=True, width="stretch", height=330)

st.caption(f"**Where the lists come from:** {source_note(sources)}. Wikipedia text is shared under "
           f"[{LICENCE}]({LICENCE_URL}); the saved copy in `reference_data/` keeps that licence. "
           "Index membership changes over time, so a list can be a little out of date. Tickers are written the way "
           "Yahoo Finance writes them.")
disclaimer()
