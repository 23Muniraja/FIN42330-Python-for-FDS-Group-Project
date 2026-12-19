"""
Portfolio manager: load a portfolio file saved from "My portfolio", see how far it has drifted from
its target mix, and get an educational rebalancing example. Nothing is stored: the user keeps the file.
"""

from datetime import date

import streamlit as st

from utils import charts
from utils.config import SECTORS, get_finnhub_key
from utils.manager import (drift_table, make_record, parse_upload, prices_at, rebalance_trades,
                           record_to_csv, record_to_json, top_up_plan)
from utils.news import NewsUnavailable
from utils.portfolio import DataUnavailable, build_portfolio, group_returns, monthly_returns
from utils.profile_options import top_up_default
from utils.portfolio import PORTFOLIO_KINDS
from utils.stockportfolio import build_mixes
from utils.ui import (cached_prices, cached_quotes, cached_returns, cached_stock_bundle, disclaimer,
                      reset_portfolio_manager)

ss = st.session_state
rev = ss.get("manager_rev", 0)       # the Reset button raises this, so the file box and the sliders start again (see below)
st.title(":material/tune: Portfolio manager")
st.markdown("Load a portfolio file you downloaded from **My portfolio** to see how it has changed since you "
            "saved it, and what keeping it on track (rebalancing) would involve. Your file stays with you: "
            "Pennywise doesn't store it. The file lists the **example stocks** (and cash) of the portfolio you chose: they "
            "are examples worked out from past data, not advice. Files from earlier versions, with sector ETFs, still work.")

# ----------------------------------------------------------------------------
# 1. Load a portfolio (upload, or a demo built from the user's example portfolio)
# ----------------------------------------------------------------------------
up_col, demo_col = st.columns([3, 2])
with up_col:
    uploaded = st.file_uploader("Upload your Pennywise portfolio file (.json or .csv)", type=["json", "csv"],
                                key=f"manager_upload_{rev}")
    # Read a file only when a NEW one is uploaded; otherwise every click would reload it and undo a demo
    if uploaded is not None and ss.get("upload_id") != uploaded.file_id:
        ss.upload_id = uploaded.file_id
        try:
            ss.loaded_record = parse_upload(uploaded.name, uploaded.getvalue())
        except ValueError as err:
            ss.upload_error = str(err)
        else:
            ss.upload_error = None
    if uploaded is not None and ss.get("upload_error"):
        st.error(ss.upload_error)
with demo_col:
    with st.container(border=True):
        st.markdown("**No file yet? Try a demo**")
        st.caption("Pretend you invested your example portfolio some months ago, using real past prices.")
        months = st.slider("Invested this many months ago", 3, 36, 12, step=3, key=f"manager_months_{rev}")
        if st.button("Create demo portfolio", disabled=ss.result is None, width="stretch"):
            try:
                level = ss.result["level"]
                amount = float((ss.profile or {}).get("start_amount") or 1000) or 1000.0
                try:                       # v2: the demo holds stocks (the risk-level mix), priced months ago
                    bundle = cached_stock_bundle()
                    returns, _source = cached_returns()
                    stock_prices = bundle["prices"].ffill()
                    past_prices, when = prices_at(stock_prices, months)
                    mix = build_mixes(level, returns, bundle)["risk"]["stocks"]
                    held = mix[(mix["Ticker"] == "CASH") | mix["Ticker"].isin([t for t, p in past_prices.items() if p == p and p > 0])]
                    held = held.assign(Weight=held["Weight"] / held["Weight"].sum())      # drop a stock with no price back then
                    ss.loaded_record = make_record(held, level, amount, past_prices, created=when.date(), kind="risk")
                except Exception:          # no stock data: the older demo with sector ETFs
                    prices_df, _ = cached_prices()
                    past_prices, when = prices_at(prices_df, months)
                    ss.loaded_record = make_record(build_portfolio(level, group_returns(monthly_returns(prices_df))),
                                                   level, amount, past_prices, created=when.date())
            except DataUnavailable as err:
                st.error(str(err))
        if ss.result is None:
            st.caption("Build your profile first to use the demo.")

record = ss.get("loaded_record")
if record or uploaded is not None or ss.get("upload_error"):     # something to clear: a file, a demo or an error message
    st.button(":material/restart_alt: Reset", key="manager_reset", on_click=reset_portfolio_manager,
              help="Clears the uploaded file or the demo and everything below, and puts the sliders back, so you can start again.")
if not record:
    st.info("Upload a file or create a demo to get started.")
    disclaimer()
    st.stop()

# ----------------------------------------------------------------------------
# 2. Today's prices: live Finnhub quotes if possible, otherwise the latest month-end prices
# ----------------------------------------------------------------------------
holds_stocks = any(h["ticker"] not in SECTORS and h["ticker"] != "CASH" for h in record["holdings"])
prices_now, price_note = None, ""
if holds_stocks:                           # stock holdings: the latest month-end prices (live quotes are for the ETFs)
    try:
        bundle = cached_stock_bundle()
        latest = bundle["prices"].ffill().iloc[-1]
        prices_now = {k: v for k, v in latest.items() if v == v}
        price_note = f"latest month-end prices ({bundle['prices'].index[-1]:%b %Y})"
    except Exception as err:
        st.error(f"No current stock prices available, so drift can't be calculated. {err}")
        st.stop()
else:
    try:
        quotes, quote_source = cached_quotes(get_finnhub_key())
        prices_now = dict(zip(quotes["Ticker"], quotes["Price ($)"]))
        price_note = quote_source
    except NewsUnavailable:
        try:
            prices_df, _ = cached_prices()
            prices_now = prices_df.iloc[-1].to_dict()
            price_note = f"latest month-end prices ({prices_df.index[-1]:%b %Y}); live prices unavailable"
        except DataUnavailable as err:
            st.error(f"No current prices available, so drift can't be calculated. {err}")
            st.stop()

df = drift_table(record, prices_now)
value_start, value_now = df["Value at start"].sum(), df["Value now"].sum()

# ----------------------------------------------------------------------------
# 3. Summary and drift
# ----------------------------------------------------------------------------
st.divider()
st.header(f"Level {record['risk_level']} – {record['risk_level_name']} · "
          f"{PORTFOLIO_KINDS.get(record.get('portfolio_kind', 'risk'), 'Risk-level mix')}")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Saved on", record["created"])
k2.metric("Value then", f"€{value_start:,.0f}")
k3.metric("Value now", f"€{value_now:,.0f}", f"{value_now / value_start - 1:+.1%}")
k4.metric("Largest drift", f"{df['Drift (points)'].abs().max():.1f} points",
          help="How far the holding furthest from its target has moved, in percentage points.")
st.caption(f"Prices now: {price_note}. Prices are in US$; amounts are shown in € and currency changes are "
           "ignored. No fees or taxes. Past changes don't predict future ones.")

left, right = st.columns([1.3, 1])
with left:
    st.altair_chart(charts.alt_drift(df), width="stretch", theme=None)
with right:
    st.markdown("**Each holding**")
    st.dataframe(
        df[["Sector", "Target weight", "Current weight", "Drift (points)", "Price change"]],
        hide_index=True, width="stretch",
        column_config={
            "Target weight": st.column_config.NumberColumn("Target", format="percent"),
            "Current weight": st.column_config.NumberColumn("Now", format="percent"),
            "Drift (points)": st.column_config.NumberColumn("Drift", format="%+.1f"),
            "Price change": st.column_config.NumberColumn("Price change", format="percent"),
        },
    )
    st.caption("Holdings whose prices rose more now make up a bigger share than planned, so the mix (and its "
               "risk) has drifted from what suits your risk level.")

# ----------------------------------------------------------------------------
# 4. Rebalancing (educational example)
# ----------------------------------------------------------------------------
st.divider()
st.header(":material/autorenew: Keeping it on track")
threshold = st.slider("Rebalance holdings that have drifted by more than (percentage points)", 1.0, 10.0, 5.0, 0.5,
                      help="Many investors rebalance once a year, or when a holding drifts past a set band like "
                           "5 points. Small drifts usually aren't worth the trading costs.", key=f"manager_threshold_{rev}")
trades = rebalance_trades(df, threshold)
opt1, opt2 = st.columns(2)
with opt1:
    with st.container(border=True):
        st.markdown("**Option 1: sell and buy back to target**")
        if trades.empty:
            st.success(f"Every holding is within {threshold:.1f} points of its target, so no rebalancing is needed.")
        else:
            st.dataframe(trades, hide_index=True, width="stretch", column_config={
                "Target weight": st.column_config.NumberColumn("Target", format="percent"),
                "Current weight": st.column_config.NumberColumn("Now", format="percent"),
                "Drift (points)": st.column_config.NumberColumn("Drift", format="%+.1f"),
            })
            st.caption("Moves the drifted holdings back to target. Selling can mean fees and tax.")
with opt2:
    with st.container(border=True):
        st.markdown("**Option 2: top up with new money instead (no selling)**")
        default_new = top_up_default(ss.profile)
        new_money = st.number_input("New money to add (€)", min_value=0, step=25, value=int(default_new),
                                    key=f"manager_newmoney_{rev}")
        plan = top_up_plan(df, float(new_money))
        if plan.empty:
            st.info("Nothing is below target, or no new money was entered.")
        else:
            st.dataframe(plan, hide_index=True, width="stretch",
                         column_config={"Add (€)": st.column_config.NumberColumn(format="€%.0f")})
            st.caption("Puts new money only into holdings below target, which nudges the mix back without selling.")

# ----------------------------------------------------------------------------
# 5. Save an updated file
# ----------------------------------------------------------------------------
st.divider()
st.markdown("**Save this portfolio again**")
st.caption("Your file's targets and units, unchanged, plus today's date in the file name, so you can compare "
           "again later.")
stamp = date.today().isoformat()
c1, c2, _ = st.columns([1, 1, 2])
c1.download_button(":material/download: JSON", record_to_json(record), file_name=f"pennywise_portfolio_{stamp}.json",
                   mime="application/json", width="stretch")
c2.download_button(":material/download: CSV", record_to_csv(record), file_name=f"pennywise_portfolio_{stamp}.csv",
                   mime="text/csv", width="stretch")

disclaimer()
