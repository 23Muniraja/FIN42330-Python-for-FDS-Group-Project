"""Market sentiment: Finnhub news + today's sector moves, scored by the AI and summarised with Pandas."""

import pandas as pd
import streamlit as st

from utils import charts, preload
from utils.config import ETF_TO_GROUP, GROUPS, get_finnhub_key, to_group_name
from utils.llm import gemini_available
from utils.news import (NewsUnavailable, daily_mood, keep_us_relevant, label, load_history, save_to_history,
                        select_display_headlines,
                        sentiment_by_sector, trend_message, word_count_sentiment)
from utils.portfolio import DataUnavailable, build_portfolio
from utils.ui import cached_news, cached_quotes, cached_returns, disclaimer

st.title(":material/newspaper: Market mood")
st.markdown(
    "What's the mood in the news today? We take the latest market headlines from **Finnhub**, "
    "ask the AI to rate each one from −1 (negative) to +1 (positive), tag its sector and say whether it matters "
    "for **US stocks**, then average the US-relevant ones with Pandas."
)
st.caption("**Market: United States.** Sectors and prices are the 11 US sector ETFs, in US dollars. The news feed is "
           "global, so headlines that only matter elsewhere are left out. News mood is a snapshot of today, "
           "**not a forecast**. See topic 10 on the Learn page.")

@st.cache_data(ttl=15 * 60, show_spinner="AI is reading the headlines…")
def cached_scores(headlines: tuple[str, ...]):
    """One batched AI call for all headlines, cached so re-runs don't cost money."""
    return preload.scores(headlines)


key = get_finnhub_key()
if st.button(":material/refresh: Refresh news and prices"):
    cached_news.clear()
    cached_quotes.clear()
    cached_scores.clear()
    preload.clear()
    st.rerun()


# ----------------------------------------------------------------------------
# Today's sector moves
# ----------------------------------------------------------------------------
st.header("Today's move by sector")
try:
    quotes, quote_source = cached_quotes(key)
    quotes["Group"] = quotes["Ticker"].map(lambda t: GROUPS[ETF_TO_GROUP[t]]["sector"])
    show = quotes.sort_values("Change today (%)", ascending=False)[
        ["Group", "Sector", "Ticker", "Style", "Price ($)", "Change today (%)"]]
    st.dataframe(show.style.format({"Price ($)": "{:.2f}", "Change today (%)": "{:+.2f}%"}),
                 hide_index=True, width="stretch")
    st.caption(f"Source: {quote_source}.")
except NewsUnavailable as err:
    st.warning(f"Sector prices aren't available right now. {err}")

# ----------------------------------------------------------------------------
# News sentiment
# ----------------------------------------------------------------------------
st.header("News mood by sector")
try:
    news, news_source = cached_news(key)
except NewsUnavailable as err:
    st.warning(f"News isn't available right now. {err}")
    disclaimer()
    st.stop()

scores, ai_error = (None, "no Gemini key in .env")
if gemini_available():
    scores, ai_error = cached_scores(tuple(news["headline"]))

scored = news.copy()
if scores:
    lookup = {s["id"]: s for s in scores}
    scored["sentiment"] = [lookup.get(i, {}).get("sentiment", 0.0) for i in range(len(scored))]
    scored["us"] = [lookup.get(i, {}).get("us", True) for i in range(len(scored))]
    scored["sector"] = [lookup.get(i, {}).get("sector", "General") for i in range(len(scored))]
    method = "rated by Gemini AI"
else:
    scored["sentiment"] = scored["headline"].map(word_count_sentiment)
    scored["sector"] = "General"
    method = "simple positive/negative word count (AI unavailable, so sectors aren't tagged)"
    st.info(f"AI scoring unavailable ({ai_error}). Using a basic word count instead.")
scored["label"] = scored["sentiment"].map(label)
scored, not_us = keep_us_relevant(scored)             # only headlines that matter for US stocks
save_to_history(scored, "AI" if scores else "word count")  # keeps the 5-day trend growing
# The AI tags one of the 11 sectors; show them as DAMM Hub's 9 sector groups (e.g. Materials -> Industrials & Materials)
scored["sector"] = scored["sector"].map(to_group_name)

by_sector = sentiment_by_sector(scored)

# Which sectors are in the user's example portfolio? (marked with a star)
my_sectors, my_weights = set(), {}
if st.session_state.result:
    try:
        returns, _ = cached_returns()
        mine = build_portfolio(st.session_state.result["level"], returns)
        my_weights = dict(zip(mine["Sector"], mine["Weight"]))
        my_sectors = set(my_weights) - {"Cash"}
    except DataUnavailable:
        pass

k1, k2, k3 = st.columns(3)
k1.metric("Headlines used", len(scored), help=f"{not_us} other headlines were left out because they don't matter for "
          "US stocks." if not_us else "All headlines were used.")
k2.metric("Overall mood", f"{scored['sentiment'].mean():+.2f}", label(scored["sentiment"].mean()),
          delta_color="off")
covered = by_sector[by_sector["sector"].isin(my_sectors)]
if not covered.empty:
    w = covered["sector"].map(my_weights)
    mood = (covered["avg_sentiment"] * w).sum() / w.sum()
    k3.metric("Mood for your portfolio's sectors", f"{mood:+.2f}", label(mood), delta_color="off",
              help="Average sentiment of your sectors that appear in today's news, weighted by your portfolio weights.")
else:
    k3.metric("Mood for your portfolio's sectors", "–",
              help="Finish the questionnaire, or none of your sectors are in today's headlines.")

st.altair_chart(charts.alt_sentiment(by_sector, highlight=my_sectors), width="stretch", theme=None)

# How much news is behind today's mood? (the most recent headlines Finnhub returns)
times = pd.to_datetime(scored["datetime"], utc=True)
span_hours = (times.max() - times.min()).total_seconds() / 3600
st.caption(
    f"Based on **{len(scored)} recent market headlines** from Finnhub"
    f"{f' ({not_us} non-US ones left out)' if not_us else ''}, published between "
    f"{times.min():%d %b %H:%M} and {times.max():%d %b %H:%M} UTC (about {span_hours:.0f} hours of news). "
    f"Source: {news_source}. Sentiment {method}. Hover over a bar to see its numbers."
)

shown = select_display_headlines(scored)            # the list only; the mood, chart and trend use all headlines
with st.expander(f"See the headlines ({len(shown)} of {len(scored)})"):
    st.caption(f"Showing {len(shown)} of {len(scored)} headlines: the most recent and major sources.")
    table = shown[["datetime", "sector", "label", "sentiment", "headline", "source", "url"]].copy()
    table["datetime"] = pd.to_datetime(table["datetime"]).dt.strftime("%d %b %H:%M")
    st.dataframe(
        table, hide_index=True, width="stretch",
        column_config={
            "datetime": "Time (UTC)", "sector": "Sector", "label": "Mood", "source": "Source",
            "sentiment": st.column_config.NumberColumn("Score", format="%+.2f"),
            "headline": st.column_config.TextColumn("Headline", width="large"),
            "url": st.column_config.LinkColumn("Link", display_text="open"),
        },
    )

# ----------------------------------------------------------------------------
# 5-day mood trend (built from headlines saved each time the page is refreshed)
# ----------------------------------------------------------------------------
st.divider()
st.header(":material/trending_up: 5-day mood trend")
st.caption("Every time news is fetched, the scored headlines are saved. Here they're grouped by the day they were "
           "published and averaged, with a 3-day rolling average. Refresh on different days to grow the trend.")
history = load_history()
if not history.empty:
    history["sector"] = history["sector"].map(to_group_name)  # older rows use the 11 sector names
choices = ["All news"] + (["My portfolio's sectors"] if my_sectors else [])
scope = st.segmented_control("Show", choices, default="All news", key="trend_scope") or "All news"
daily = daily_mood(history, days=5, sectors=my_sectors if scope != "All news" else None)
if daily.empty:
    st.info("No saved headlines for this view yet.")
else:
    headline, detail = trend_message(daily)
    icon = {"Mood is improving": "▲", "Mood is worsening": "▼", "Mood is steady": "–"}.get(headline, "·")
    t1, t2 = st.columns([1, 3])
    t1.metric("Trend", f"{icon} {headline.replace('Mood is ', '').capitalize()}")
    t2.markdown(f"**{headline}.** {detail}")
    st.altair_chart(charts.alt_mood_trend(daily, f"Daily news mood – {scope.lower()} (last {len(daily)} days with news)"),
                    width="stretch", theme=None)
    st.caption(f"Solid line = daily average mood; dashed line = 3-day rolling average. "
               f"{int(daily['headlines'].sum())} saved headlines in this window. Days with few headlines are less "
               "reliable. Earlier days scored without AI use a simpler word count, so they aren't fully comparable.")

disclaimer()
