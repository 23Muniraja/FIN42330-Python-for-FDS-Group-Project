"""
My portfolio: risk level, sector split, target planner, past back-test and a chat
about the portfolio (question box fixed at the bottom, conversation scrolls).
"""

from datetime import date

import streamlit as st

from utils import charts
from utils.config import MIN_SECTOR_WEIGHT, RISK_LEVELS, get_finnhub_key
from utils.explain import reasons_for_ai, why_this_mix
from utils.manager import make_record, record_to_csv, record_to_json
from utils.news import NewsUnavailable
from utils.llm import (build_portfolio_facts, fallback_explanation, gemini_available,
                       portfolio_chat_reply)
from utils.portfolio import (DataUnavailable, backtest, build_portfolio, compare_levels,
                             performance_stats)
from utils.projection import (date_after, describe_months, portfolio_monthly_returns,
                              simulate_values, summarise)
from utils.profile_options import current_goal, monthly_equivalent, profile_has_target, sip_settings
from utils.ui import AVATARS, reset_editor_widgets, cached_prices, cached_quotes, cached_returns, disclaimer

ss = st.session_state
st.title(":material/bar_chart: My example portfolio")

result, profile = ss.result, ss.profile
if not result or not profile or "goal" not in profile:
    st.info("Fill your piggy bank first: build your profile and answer the 10 questions.")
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

portfolio = build_portfolio(level, returns)
value = backtest(portfolio, returns)
stats = performance_stats(value)

st.altair_chart(charts.alt_style_split(portfolio), width="stretch", theme=None)
c1, c2 = st.columns([1.4, 1])
with c1:
    st.altair_chart(charts.alt_allocation(portfolio), width="stretch", theme=None)
with c2:
    st.markdown("**The holdings**")
    table = portfolio.copy()
    table["Weight"] = table["Weight"].map("{:.1%}".format)
    st.dataframe(table, hide_index=True, width="stretch")
    st.caption("**Defensive** sectors sell everyday essentials and tend to move less. **Cyclical** sectors "
               f"move more with the economy. Every sector keeps at least {MIN_SECTOR_WEIGHT:.0%} and none gets "
               "more than 25% of the shares part. "
               "Tickers are US sector ETFs, used here only as examples. Hover over the charts to see values.")

# ----------------------------------------------------------------------------
# Why this mix? (rule-based reasons, always consistent with the numbers)
# ----------------------------------------------------------------------------
st.divider()
st.header(":material/lightbulb: Why this mix?")
why = why_this_mix(level, returns)
for line in why["short_summary"]:
    st.markdown(f"- {line}")
why_table = why["table"][["Sector", "Share of portfolio", "In short", "Yearly volatility", "Expected return used"]]
st.dataframe(
    why_table, hide_index=True, width="stretch",
    column_config={
        "Sector": "Sector group",
        "Share of portfolio": st.column_config.NumberColumn("Share", format="percent"),
        "In short": st.column_config.TextColumn(
            "Why it got this share", width="medium",
            help="The short version. Open 'Detailed reasons' below for each group's full explanation."),
        "Yearly volatility": st.column_config.NumberColumn("Risk (a year)", format="percent",
                                                           help="How much it moved up and down in the past."),
        "Expected return used": st.column_config.NumberColumn("Expected return", format="percent",
                                                              help="Smoothed past average used by the optimiser."),
    },
)
with st.expander(":material/menu_book: Detailed reasons"):
    for r in why["table"].to_dict("records"):
        st.markdown(f"**{r['Sector']}** · {r['Share of portfolio']:.1%}  \n{r['Why']}")
st.caption("Worked out in Python from the optimiser's own numbers, so the reasons always match the weights.")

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
    port_ret = portfolio_monthly_returns(portfolio, returns)
    target_months = (profile["target_year"] - date.today().year) * 12
    sim = simulate_values(port_ret, start, monthly, return_scale=scale)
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

# ----------------------------------------------------------------------------
# Past back-test
# ----------------------------------------------------------------------------
st.divider()
st.header("How this mix behaved in the past")
st.altair_chart(charts.alt_backtest(value), width="stretch", theme=None)
s1, s2, s3, s4 = st.columns(4)
s1.metric("Average yearly return", f"{stats['Average yearly return']:.1%}")
s2.metric("Yearly ups and downs (volatility)", f"{stats['Yearly volatility']:.1%}")
s3.metric("Worst single month", f"{stats['Worst month']:.1%}")
s4.metric("Biggest fall from a peak", f"{stats['Biggest fall from a peak']:.1%}")
st.caption(
    f"Monthly data from {returns.index[0]:%b %Y} to {returns.index[-1]:%b %Y}; source: {source}. "
    "Rebalanced monthly, cash assumed to earn 0%, no fees or taxes. The weights were chosen using this same "
    "data, so the past results look better than a real investor would have seen. "
    "**Past performance does not predict future returns.**"
)

# ----------------------------------------------------------------------------
# Save this portfolio to a file for the Portfolio manager (we store nothing)
# ----------------------------------------------------------------------------
st.divider()
st.header(":material/save: Keep this portfolio")
st.caption("Download your example portfolio and load it on the **Portfolio manager** page later to see how it "
           "has drifted. The file stays with you; DAMM Hub doesn't store it. It lists **sample stock-market funds "
           "(ETFs)**, one or two per sector group (e.g. XLK and XLC for Technology & Communication). They only "
           "stand in for each sector so price moves can be tracked: they are examples, not recommendations.")
try:
    quotes, quote_source = cached_quotes(get_finnhub_key())
    start_prices = dict(zip(quotes["Ticker"], quotes["Price ($)"]))
    price_note = f"today's prices ({quote_source})"
except NewsUnavailable:
    prices_df, _ = cached_prices()
    start_prices = prices_df.iloc[-1].to_dict()
    price_note = f"the latest month-end prices ({prices_df.index[-1]:%b %Y})"
invest_amount = max(float(profile.get("start_amount") or 0), 1.0)
record = make_record(portfolio, level, invest_amount, start_prices)
e1, e2, e3 = st.columns([1, 1, 2])
e1.download_button(":material/download: Download (JSON)", record_to_json(record), file_name="damm_hub_portfolio.json",
                   mime="application/json", width="stretch")
e2.download_button(":material/download: Download (CSV)", record_to_csv(record), file_name="damm_hub_portfolio.csv",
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

facts = build_portfolio_facts(profile, ss.answers, result, settings["name"], portfolio, stats, plan_facts)
facts["why_this_mix"] = reasons_for_ai(why)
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
                         fallback_explanation(result, settings["name"], portfolio)
            elif error:
                answer = f"Sorry, I can't answer right now: {error}"
            st.markdown(answer)
    ss.portfolio_chat.append({"role": "assistant", "content": answer})

if not gemini_available():
    st.caption("✖ No Gemini key found: only the built-in explanation is available.")

disclaimer()
