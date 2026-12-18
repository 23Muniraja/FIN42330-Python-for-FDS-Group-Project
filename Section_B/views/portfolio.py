"""
My portfolio: risk level, sector split, target planner, past back-test and a chat
about the portfolio (question box fixed at the bottom, conversation scrolls).
"""

from datetime import date

import pandas as pd
import streamlit as st

from utils import charts
from utils.config import GROUPS, MIN_SECTOR_WEIGHT, RISK_LEVELS, STOCK_WARNINGS, get_finnhub_key
from utils.explain import reasons_for_ai, stock_reasons, why_this_mix
from utils.manager import make_record, record_to_csv, record_to_json
from utils.news import NewsUnavailable
from utils.llm import (build_portfolio_facts, fallback_explanation, gemini_available,
                       portfolio_chat_reply)
from utils import stockdata as sd
from utils import stocknews
from utils.portfolio import (PORTFOLIO_KINDS, DataUnavailable, compare_levels, group_betas, performance_stats,
                             ratio_stats)
from utils.stockscore import ranked_screen, screen_table
from utils.stockportfolio import (BACKTEST_HORIZONS, apply_weight_edits, backtest_value, build_mixes, contribution_split,
                                  lookback, portfolio_returns)
from utils.llm import score_headlines
from utils.projection import (date_after, describe_months, portfolio_monthly_returns,
                              simulate_values, summarise)
from utils.profile_options import current_goal, monthly_equivalent, profile_has_target, sip_settings
from utils.ui import (AVATARS, cached_prices, cached_quotes, cached_returns, cached_stock_bundle, disclaimer,
                      metric_box_css, reset_editor_widgets)

ss = st.session_state
st.title(":material/bar_chart: My example portfolio")

result, profile = ss.result, ss.profile
if not result or not profile or "goal" not in profile:
    st.info("Fill your piggy bank first: build your profile and answer the questions.")
    if st.button(":material/savings: Build my profile →", type="primary"):
        st.switch_page("views/profile.py")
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
    st.altair_chart(charts.alt_scores(result["capacity"], result["willingness"]), width="stretch", theme=None)
with right:
    st.markdown("**How we got here**")
    st.markdown("We use the **lower** of your two scores, so your level is never above what you can afford.")
    for reason in result["reasons"]:
        st.warning(reason, icon=":material/shield:")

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

try:
    bundle = cached_stock_bundle()
except Exception as err:      # no connection and no saved copy, or the saved list is missing
    bundle = None
    st.warning(f"Stock data isn't available right now ({err}), so only the sector-level portfolio is shown.",
               icon=":material/cloud_off:")
mixes = build_mixes(level, returns, bundle, ss.stock_edits, ss.stock_swaps)
kinds = list(mixes)
rf = sd.mean_rf(returns.index, bundle["rf_monthly"]) if bundle else 0.0
betas = group_betas(returns, bundle["market"]) if bundle else None
scored = bundle["scored"] if bundle else None
news_summary = stocknews.summarise(stocknews.load_stock_scores())      # saved news scores of single stocks (v2 M6)

st.caption("Three ways to choose the sector weights, each with the same cash share and the same "
           f"{MIN_SECTOR_WEIGHT:.0%}–25% limits: the **risk-level mix** (balances return against risk for your λ), "
           "the mix with the **highest Sharpe ratio** (most extra return per unit of ups and downs) and the mix "
           "with the **highest Treynor ratio** (most extra return per unit of market risk). Both ratios use SOFR "
           "as the risk-free rate. Inside each sector the best stocks by our score share the weight equally; you "
           "can change any stock's weight. These are examples worked out from past data, not advice.")


def draw_mix(kind: str):
    """One portfolio: charts, sectors, stocks with editable weights, and the reasons."""
    mix = mixes[kind]
    view, stocks = mix["view"], mix["stocks"]
    st.altair_chart(charts.alt_style_split(view), width="stretch", theme=None)
    c1, c2 = st.columns([1.4, 1])
    with c1:
        st.altair_chart(charts.alt_allocation(view), width="stretch", theme=None)
    with c2:
        st.markdown("**The sectors**")
        sector_table = view[["Sector", "Style", "Weight"]].copy()
        sector_table["Weight"] = sector_table["Weight"].map("{:.1%}".format)
        st.dataframe(sector_table, hide_index=True, width="stretch")
        st.caption("**Defensive** sectors provide everyday essentials and tend to move less. **Cyclical** sectors "
                   "move more with the economy. Hover over the charts to see values.")

    st.markdown("**The stocks**")
    holdings = stocks[stocks["Ticker"] != "CASH"]
    labels_all = {t: f"{n} ({t})" for t, n in zip(holdings["Ticker"], holdings["Name"])}
    cash = float(stocks.loc[stocks["Ticker"] == "CASH", "Weight"].sum())
    frame = pd.DataFrame({
        "Stock": holdings["Name"].to_numpy(), "Ticker": holdings["Ticker"].to_numpy(),
        "Sector": holdings["Sector"].to_numpy(),
        "Score": [float(scored.loc[t, "score"]) if scored is not None and t in scored.index else None
                  for t in holdings["Ticker"]],
        "News (5 days)": [stocknews.sentiment_text(news_summary.loc[t, "sentiment"]) if t in news_summary.index
                          else stocknews.NOT_AVAILABLE for t in holdings["Ticker"]],
        "Weight (%)": (holdings["Weight"] * 100).to_numpy()})
    st.dataframe(frame, hide_index=True, width="stretch", height=300, column_config={
        "Score": st.column_config.NumberColumn("Score (0-100)", format="%.0f",
                                               help="How the stock ranks in its sector on past data. See below."),
        "Weight (%)": st.column_config.NumberColumn("Weight (%)", format="%.2f")})
    st.warning("\n".join(f"- {w}" for w in STOCK_WARNINGS), icon=":material/warning:")
    rev = ss.stock_edit_rev.get(kind, 0)
    with st.expander(":material/newspaper: News on these stocks"):
        st.caption("Recent company headlines from Finnhub, scored from -1 (negative) to +1 (positive) by the AI in batches "
                   "of 40 (a simple word count if the AI is busy). Only the stocks in this mix are scored, and the "
                   "result is shown next to the score, not inside it. Saved apart from the sector news history.")
        mine_tickers = list(holdings["Ticker"])
        if not get_finnhub_key():
            st.info("No Finnhub key found, so company news can't be loaded.")
        elif st.button(":material/refresh: Load news for these stocks", key=f"news_{kind}"):
            with st.spinner(f"Loading news for {len(mine_tickers)} stocks (about a second each)…"):
                result_news = stocknews.refresh(mine_tickers, get_finnhub_key(), score_headlines)
            ss.news_note = (f"Scored {result_news['headlines']} headlines ({result_news['method']}); "
                            f"{result_news['added']} new." + (f" No answer for: {', '.join(result_news['failed'])}."
                                                              if result_news["failed"] else ""))
            st.rerun()
        if ss.get("news_note"):
            st.caption(ss.news_note)
        shown = news_summary[news_summary.index.isin(mine_tickers)]
        if shown.empty:
            st.caption("No saved news for these stocks yet. A stock with no headline reads \"not available\".")
        else:
            table_news = pd.DataFrame({
                "Stock": [labels_all.get(t, t) for t in shown.index], "Sentiment": [stocknews.sentiment_text(v) for v in shown["sentiment"]],
                "Headlines": shown["headlines"].to_numpy(), "Latest headline": shown["latest"].to_numpy()})
            st.dataframe(table_news, hide_index=True, width="stretch")
    with st.container(border=True, key=f"weight_edit_{kind}"):
        st.markdown("**Change a weight**")
        e1, e2, e3 = st.columns([2, 1, 1])
        labels = {t: f"{n} ({t})" for t, n in zip(holdings["Ticker"], holdings["Name"])}
        pick = e1.selectbox("Stock", list(labels), format_func=labels.get, key=f"pick_{kind}_{rev}")
        current = float(holdings.loc[holdings["Ticker"] == pick, "Weight"].iloc[0]) * 100
        new = e2.number_input("New weight (%)", min_value=0.0, max_value=100.0, value=round(current, 2), step=0.1,
                              key=f"new_{kind}_{pick}_{rev}")
        e3.write("")
        if e3.button("Change weight", key=f"apply_{kind}", width="stretch"):
            ss.stock_edits = {**ss.stock_edits, kind: {**ss.stock_edits.get(kind, {}), pick: new / 100}}
            ss.stock_edit_rev = {**ss.stock_edit_rev, kind: rev + 1}
            st.rerun()
    if mix["error"]:
        st.error(f"{mix['error']} Your changes were not used, so the calculated mix is shown.")
        ss.stock_edits = {**ss.stock_edits, kind: {}}
        ss.stock_swaps = {**ss.stock_swaps, kind: {}}
    total = stocks["Weight"].sum()
    st.caption(f"Total {total:.1%} (cash {cash:.1%} + stocks {total - cash:.1%}). When you change one weight, the "
               "others move in proportion so the total stays at 100%.")
    if scored is not None:
        with st.expander(":material/swap_horiz: Ranked screen and replacing a stock"):
            in_mix = [g for g in stocks["Group"].unique() if g in GROUPS]
            gid = st.selectbox("Sector group", in_mix, format_func=lambda g: GROUPS[g]["sector"], key=f"screen_group_{kind}")
            held = set(stocks["Ticker"])
            st.caption("Every S&P 500 stock of this sector group, best score first. Each number is shown with its rank "
                       "from 0 to 100 in the group (100 = best). A number that is missing is skipped in the score and "
                       "reads \"not available\". Past data only.")
            st.dataframe(screen_table(scored, gid, held, news_summary), hide_index=True, width="stretch", height=320)
            mine = stocks[stocks["Group"] == gid]
            if mine.empty or mine["Ticker"].isin(["CASH"]).all():
                st.info("No stock could be ranked for this sector group, so there is nothing to replace.")
            else:
                st.markdown("**Replace a stock**")
                names_here = {t: f"{n} ({t})" for t, n in zip(mine["Ticker"], mine["Name"])}
                r1, r2, r3 = st.columns([1, 1.4, 0.8])
                old = r1.selectbox("Stock to replace", list(names_here), format_func=names_here.get,
                                   key=f"swap_old_{kind}_{gid}_{rev}")
                order = ranked_screen(scored, gid)
                options = [t for t in order.index if scored.loc[t, "eligible"] and t not in held and t != "CASH"][:50]
                new = r2.selectbox("Replace it with (best score first)", options,
                                   format_func=lambda t: f"#{int(scored.loc[t, 'rank_in_group'])} {scored.loc[t, 'name']} ({t}), "
                                                         f"score {scored.loc[t, 'score']:.0f}", key=f"swap_new_{kind}_{gid}_{rev}")
                r3.write("")
                if r3.button("Replace stock", key=f"swap_btn_{kind}", width="stretch") and new:
                    ss.stock_swaps = {**ss.stock_swaps, kind: {**ss.stock_swaps.get(kind, {}), old: new}}
                    ss.stock_edits = {**ss.stock_edits, kind: {t: w for t, w in ss.stock_edits.get(kind, {}).items() if t != old}}
                    ss.stock_edit_rev = {**ss.stock_edit_rev, kind: rev + 1}
                    st.rerun()
                st.caption("The new stock takes the old one's weight, the weights are checked to still add up to 100%, "
                           "and the reasons below are updated.")
    if ss.stock_edits.get(kind) or ss.stock_swaps.get(kind):
        if st.button(":material/restart_alt: Back to the calculated mix", key=f"reset_{kind}"):
            ss.stock_edits = {**ss.stock_edits, kind: {}}
            ss.stock_swaps = {**ss.stock_swaps, kind: {}}
            ss.stock_edit_rev = {**ss.stock_edit_rev, kind: rev + 1}
            st.rerun()

    st.markdown("**Why this mix?**")
    why = why_this_mix(level, returns, kind, rf, betas)
    for line in why["short_summary"]:
        st.markdown(f"- {line}")
    why_table = why["table"][["Sector", "Share of portfolio", "In short", "Yearly volatility", "Expected return used"]]
    st.dataframe(
        why_table, hide_index=True, width="stretch",
        column_config={
            "Sector": "Sector group",
            "Share of portfolio": st.column_config.NumberColumn("Share", format="percent"),
            "In short": st.column_config.TextColumn("Why it got this share", width="medium"),
            "Yearly volatility": st.column_config.NumberColumn("Risk (a year)", format="percent"),
            "Expected return used": st.column_config.NumberColumn("Expected return", format="percent"),
        },
    )
    with st.expander(":material/menu_book: Detailed reasons for the sectors"):
        for r in why["table"].to_dict("records"):
            st.markdown(f"**{r['Sector']}** · {r['Share of portfolio']:.1%}  \n{r['Why']}")
    if scored is not None:
        with st.expander(":material/lightbulb: Why these stocks?"):
            st.caption("The best stocks of each sector group by our score (an equal-weight average of ranks from 0 to "
                       "100 on Treynor ratio, beta, P/E, returns against the sector and quality). News is shown next to it. Numbers that "
                       "are missing are skipped and named. The score orders stocks on past data; it does not "
                       "predict anything.")
            for r in stock_reasons(stocks, scored, ss.stock_swaps.get(kind), news_summary).to_dict("records"):
                st.markdown(f"**{r['Name']} ({r['Ticker']})** · {r['Share of portfolio']:.1%}  \n{r['Why']}")


tabs = st.tabs([PORTFOLIO_KINDS[k] for k in kinds])
for tab, kind in zip(tabs, kinds):
    with tab:
        draw_mix(kind)
st.caption("Worked out in Python from the optimiser's own numbers, so the reasons always match the weights.")

chosen = kinds[0]
if len(kinds) > 1:
    chosen = st.segmented_control("Use this portfolio below (planner, past behaviour, file and chat)", kinds,
                                  default="risk", format_func=PORTFOLIO_KINDS.get, key="chosen_portfolio") or "risk"
portfolio = mixes[chosen]["stocks"]           # one row per stock (and CASH)
sector_table = mixes[chosen]["view"]          # the same portfolio summed by sector
if bundle:
    port_ret = portfolio_returns(portfolio, bundle["returns"], returns)
else:
    port_ret = returns @ sector_table.set_index("Ticker")["Weight"].drop("CASH", errors="ignore").reindex(
        returns.columns).fillna(0)
value = backtest_value(port_ret)
stats = performance_stats(value)
ratios = (ratio_stats(port_ret, bundle["market"], sd.align_rf(port_ret.index, bundle["rf_monthly"]))
          if bundle else {})

# ----------------------------------------------------------------------------
# Compare with the levels either side (sample portfolios)
# ----------------------------------------------------------------------------
st.divider()
st.header(":material/balance: Compare with the levels either side")
st.caption("The same calculation for one level more cautious and one level more adventurous, so you can see "
           "the trade-off between a smoother ride and more growth.")
levels = compare_levels(level, returns)
st.altair_chart(charts.alt_compare_levels(levels), width="stretch", theme=None)
for col, item in zip(st.columns(len(levels)), levels):
    with col:
        with st.container(border=True):
            tag = " · you" if item["is_user"] else ""
            st.markdown(f"**Level {item['level']} – {item['name']}{tag}**")
            totals = item["portfolio"].groupby("Style")["Weight"].sum()
            st.markdown(f"Cash **{totals.get('Cash', 0):.0%}** · Defensive **{totals.get('Defensive', 0):.0%}** · "
                        f"Cyclical **{totals.get('Cyclical', 0):.0%}**")
            st_ = item["stats"]
            st.markdown(f"Past average yearly return: **{st_['Average yearly return']:.1%}**  \n"
                        f"Yearly ups and downs: **{st_['Yearly volatility']:.1%}**  \n"
                        f"Biggest fall from a peak: **{st_['Biggest fall from a peak']:.1%}**")
st.caption("Past figures from the same back-test as below (in-sample, not a prediction).")

# ----------------------------------------------------------------------------
# Target planner (bootstrap simulation from past monthly returns)
# ----------------------------------------------------------------------------
st.divider()
st.header(":material/flag: How long might it take to reach your target?")
sip = sip_settings(profile)
if not profile_has_target(profile):
    st.info(f"Your goal, **{current_goal(profile)}**, has no target amount, so there is nothing to time. "
            "To use the target planner, choose House or rent deposit, Further education or Retirement "
            "under **My profile** at the top of the page.")
    plan_facts = None
else:
    p1, p2, p3, p4 = st.columns(4)
    # Target and starting amount are linked to the profile: changing them here updates the profile everywhere,
    # and changing the profile (My profile at the top) resets them, so old values never linger.
    for key, initial in (("plan_target", profile["target_amount"]), ("plan_start", profile["start_amount"]),
                         ("plan_sipamt", sip["amount"])):
        if key not in ss:
            ss[key] = int(initial)

    def _sync_plan_to_profile():
        reset_editor_widgets()
        ss.profile.update(target_amount=float(ss.plan_target), start_amount=float(ss.plan_start))
        if sip["sip"]:
            ss.profile.update(sip="Yes", sip_frequency=sip["frequency"], sip_amount=float(ss.plan_sipamt))

    target = p1.number_input("Target portfolio value (€)", min_value=100, step=500, key="plan_target",
                             on_change=_sync_plan_to_profile)
    start = p2.number_input("Starting amount (€)", min_value=0, step=100, key="plan_start",
                            on_change=_sync_plan_to_profile)
    if sip["sip"]:
        p3.number_input(f"{sip['frequency']} amount (€)", min_value=0, step=25, key="plan_sipamt",
                        on_change=_sync_plan_to_profile)
    else:
        p3.caption("No regular plan (SIP). You can add one under My profile.")
    monthly = monthly_equivalent(profile)
    assumption = p4.selectbox("Future returns", ["Cautious (half the past average)", "Same as the past average"],
                              help="2018 onwards was a strong period for shares. The cautious setting assumes "
                                   "only half the past average return, with the same ups and downs.")
    scale = 0.5 if assumption.startswith("Cautious") else 1.0
    plan_facts = None

if profile_has_target(profile) and target <= start:
    st.success("Your starting amount already covers this target.")
elif profile_has_target(profile):
    plan_ret = portfolio_monthly_returns(portfolio, returns, bundle["returns"] if bundle else None)
    target_months = (profile["target_year"] - date.today().year) * 12
    sim = simulate_values(plan_ret, start, monthly, return_scale=scale)
    plan = summarise(sim, target, start, monthly, target_months)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Typical time", describe_months(plan["typical"]), date_after(plan["typical"]), delta_color="off")
    k2.metric("If markets are strong", describe_months(plan["fast"]), "1 in 10 chance of being this fast",
              delta_color="off")
    k3.metric("If markets are weak", describe_months(plan["slow"]), "1 in 10 chance of being this slow",
              delta_color="off")
    k4.metric(f"Chance of reaching it by {profile['target_year']}", f"{plan['chance_by_target']:.0%}")
    st.altair_chart(charts.alt_projection(plan["fan"], target), width="stretch", theme=None)
    st.caption(
        f"How this works: we take this portfolio's real monthly returns ({returns.index[0]:%b %Y}–"
        f"{returns.index[-1]:%b %Y}), {'halve the average return, ' if scale < 1 else ''}then create 2,000 "
        "possible futures by re-drawing past months at random, adding your regular amount each month "
        "(an annual amount is spread over 12 months). "
        "It ignores fees, taxes and inflation. **This is a simulation of possibilities, not a forecast.**"
    )
    plan_facts = {
        "target": f"€{target:,.0f}", "start": f"€{start:,.0f}",
        "regular_plan": (f"€{sip['amount']:,.0f} {sip['frequency'].lower()}" if sip["sip"] else "none"),
        "assumption": assumption,
        "typical_time": describe_months(plan["typical"]),
        "fast_case_1_in_10": describe_months(plan["fast"]),
        "slow_case_1_in_10": describe_months(plan["slow"]),
        f"chance_by_{profile['target_year']}": f"{plan['chance_by_target']:.0%}",
    }

if sip["sip"] and sip["amount"] > 0:
    with st.expander(f":material/call_split: How your {sip['frequency'].lower()} amount is split"):
        split = contribution_split(sip["amount"], portfolio)
        st.dataframe(split[["Name", "Sector", "Weight", "Amount (€)"]], hide_index=True, width="stretch",
                     column_config={"Weight": st.column_config.NumberColumn("Weight", format="percent"),
                                    "Amount (€)": st.column_config.NumberColumn(f"Each {sip['frequency'].lower()} (€)",
                                                                                 format="€%.2f")})
        st.caption("Each regular amount is shared out by the portfolio weights above, so the mix stays close to its "
                   "weights as you add money. If you change a weight, this split changes with it.")

# ----------------------------------------------------------------------------
# Past back-test
# ----------------------------------------------------------------------------
st.divider()
st.header("How this mix behaved in the past")
st.html(f"<style>{metric_box_css('backtest_box')}</style>")
horizon = st.segmented_control("Look back over", list(BACKTEST_HORIZONS), default="1 year", key="backtest_horizon",
                               help="How far back to look. The chart and every number below cover only this period.") or "1 year"
past = lookback(port_ret, BACKTEST_HORIZONS[horizon], bundle["market"] if bundle else None,
                sd.align_rf(port_ret.index, bundle["rf_monthly"]) if bundle else None)
years_saved = past["months"] / 12
period_text = f"the last {horizon}" if not past["short"] else f"all {years_saved:.1f} years saved"
if past["short"]:
    st.info(f"Only about {years_saved:.1f} years of prices are saved for this mix ({past['first']:%b %Y} to "
            f"{past['last']:%b %Y}), so **{horizon}** shows all of it.", icon=":material/info:")
st.altair_chart(charts.alt_backtest(past["value"], f"over {period_text}"), width="stretch", theme=None)

p_stats, p_ratios = past["stats"], past["ratios"]
gain = p_stats["Total return"]
with st.container(key="backtest_box"):
    s1, s2, s3, s4 = st.columns(4)
    s1.metric(f"Total return, {period_text.replace('the last ', 'last ')}", f"{'▲' if gain >= 0 else '▼'} {gain:+.1%}",
              f"€1,000 became €{p_stats['Final value']:,.0f}", delta_color="off", delta_arrow="off")
    s2.metric("Average yearly return", f"{p_stats['Average yearly return']:.1%}")
    s3.metric("Yearly ups and downs (volatility)", f"{p_stats['Yearly volatility']:.1%}")
    s4.metric("Worst single month", f"{p_stats['Worst month']:.1%}")
    r1, r2, r3, r4 = st.columns(4)
    r1.metric("Biggest fall from a peak", f"{p_stats['Biggest fall from a peak']:.1%}")
    if p_ratios:
        r2.metric("Sharpe ratio (SOFR)", f"{p_ratios['Sharpe ratio']:.2f}" if p_ratios["Sharpe ratio"] is not None else "not available",
                  help="Extra return over SOFR (the risk-free rate) per unit of yearly volatility, over the same months.")
        r3.metric("Treynor ratio (SOFR)", f"{p_ratios['Treynor ratio']:.2f}" if p_ratios["Treynor ratio"] is not None else "not available",
                  help="Extra return over SOFR per unit of beta (how much the portfolio moves with the S&P 500).")
        r4.metric("Beta vs the S&P 500", f"{p_ratios['Beta']:.2f}" if p_ratios["Beta"] is not None else "not available")
if past["months"] < 36:
    st.caption("A short period is only a few monthly numbers, so the averages and ratios can swing a lot. "
               "Compare it with the longer periods.")
st.caption(
    f"Monthly data from {past['value'].index[1]:%b %Y} to {past['value'].index[-1]:%b %Y}"
    + (" (the months when every stock in the mix has a price)" if bundle else "") + f"; source: {source}. "
    "Rebalanced monthly, cash assumed to earn 0%, no fees or taxes. "
    + (f"Risk-free rate: {bundle['sources']['sofr']}. " if bundle else "")
    + "**This is an in-sample back-test:** the sectors and stocks were chosen using this same past data, so the "
    "past results look better than a real investor would have seen. Stocks that did well in the past do not "
    "necessarily do well in the future, and the stock choices here use past data and are not recommendations. "
    "**Past performance does not predict future returns.**"
)

# ----------------------------------------------------------------------------
# Save this portfolio to a file for the Portfolio manager (we store nothing)
# ----------------------------------------------------------------------------
st.divider()
st.header(":material/save: Keep this portfolio")
st.caption("Download your example portfolio and load it on the **Portfolio manager** page later to see how it "
           "has drifted. The file stays with you; Pennywise doesn't store it. It lists the **example stocks** and the "
           "cash share of the portfolio you chose above, with the weights you see now. The stocks are examples "
           "worked out from past data: they are not advice.")
if bundle:
    latest = bundle["prices"].iloc[-1].dropna()
    start_prices = latest.to_dict()
    price_note = f"the latest month-end prices ({bundle['prices'].index[-1]:%b %Y})"
else:
    try:
        quotes, quote_source = cached_quotes(get_finnhub_key())
        start_prices = dict(zip(quotes["Ticker"], quotes["Price ($)"]))
        price_note = f"today's prices ({quote_source})"
    except NewsUnavailable:
        prices_df, _ = cached_prices()
        start_prices = prices_df.iloc[-1].to_dict()
        price_note = f"the latest month-end prices ({prices_df.index[-1]:%b %Y})"
invest_amount = max(float(profile.get("start_amount") or 0), 1.0)
record = make_record(portfolio, level, invest_amount, start_prices, kind=chosen)
e1, e2, e3 = st.columns([1, 1, 2])
e1.download_button(":material/download: Download (JSON)", record_to_json(record), file_name="pennywise_portfolio.json",
                   mime="application/json", width="stretch")
e2.download_button(":material/download: Download (CSV)", record_to_csv(record), file_name="pennywise_portfolio.csv",
                   mime="text/csv", width="stretch")
e3.caption(f"Records €{invest_amount:,.0f} (your starting amount) split by the weights above, at {price_note}. "
           "No name or personal details are in the file.")

# ----------------------------------------------------------------------------
# Chat about the portfolio: conversation scrolls, question box fixed at the bottom
# ----------------------------------------------------------------------------
st.divider()
st.header(":material/auto_awesome: Explain it to me")
st.caption("Ask anything about your example portfolio. The AI explains the numbers above; it doesn't choose "
           "them, and it never sees your name or gender.")

extra = ({"type": PORTFOLIO_KINDS[chosen],
          "holdings": {f"{r.Name} ({r.Ticker})": f"{r.Weight:.1%}" for r in portfolio.itertuples() if r.Ticker != "CASH"},
          "ratios": {k: (f"{v:.2f}" if v is not None else "not available") for k, v in ratios.items()}}
         if bundle else None)
facts = build_portfolio_facts(profile, ss.answers, result, settings["name"], sector_table, stats, plan_facts, extra)
facts["why_this_mix"] = reasons_for_ai(why_this_mix(level, returns, chosen, rf, betas))
EXPLAIN = "Explain my example portfolio"
SUGGESTIONS = [EXPLAIN, "Why did some sectors get only 2%?", "What does defensive vs cyclical mean?",
               "How realistic is my target?" if profile_has_target(profile) else "What does a regular plan (SIP) do?"]
picked = None
for col, text in zip(st.columns(len(SUGGESTIONS)), SUGGESTIONS):
    if col.button(text, width="stretch", key=f"sugg_{text}"):
        picked = text

chat_box = st.container(height=440, border=True)
with chat_box:
    if not ss.portfolio_chat:
        with st.chat_message("assistant", avatar=AVATARS["assistant"]):
            st.markdown(f"Hi {profile['name']}! Tap **{EXPLAIN}** or type a question below.")
    for message in ss.portfolio_chat:
        with st.chat_message(message["role"], avatar=AVATARS[message["role"]]):
            st.markdown(message["content"])

# The question box sits right under the conversation (not pinned to the window), so the page no
# longer jumps to the bottom on its own; the floating ↓ button gets you there in one click.
with st.container(key="portfolio_chat_input"):
    typed = st.chat_input("Ask about your example portfolio…")
question = typed or picked
if question:
    ss.portfolio_chat.append({"role": "user", "content": question})
    with chat_box:
        with st.chat_message("user", avatar=AVATARS["user"]):
            st.markdown(question)
        with st.chat_message("assistant", avatar=AVATARS["assistant"]):
            with st.spinner("Thinking…"):
                answer, error = portfolio_chat_reply(facts, ss.portfolio_chat)
            if error and question == EXPLAIN:
                answer = f"*{error}* Here's a simple explanation instead.\n\n" + \
                         fallback_explanation(result, settings["name"], sector_table)
            elif error:
                answer = f"Sorry, I can't answer right now: {error}"
            st.markdown(answer)
    ss.portfolio_chat.append({"role": "assistant", "content": answer})

if not gemini_available():
    st.caption("✖ No Gemini key found: only the built-in explanation is available.")

disclaimer()
