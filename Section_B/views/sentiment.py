"""Market sentiment: Finnhub news + today's sector moves, scored by the AI and summarised with Pandas."""

import pandas as pd
import streamlit as st

from utils import charts
from utils.config import get_finnhub_key
from utils.llm import gemini_available, score_headlines
from utils.news import NewsUnavailable, label, sentiment_by_sector, word_count_sentiment
from utils.portfolio import DataUnavailable, build_portfolio
from utils.ui import cached_news, cached_quotes, cached_returns, disclaimer

st.title("📰 Market sentiment")
st.markdown(
    "What's the mood in the news today? We take the latest market headlines from **Finnhub**, "
    "ask the AI to rate each one from −1 (negative) to +1 (positive) and tag its sector, then "
    "average them with Pandas."
)
st.caption("News mood is a snapshot of today, **not a forecast**. See topic 10 on the Learn page.")

@st.cache_data(ttl=15 * 60, show_spinner="AI is reading the headlines…")
def cached_scores(headlines: tuple[str, ...]):
    """One batched AI call for all headlines, cached so re-runs don't cost money."""
    return score_headlines(list(headlines))


key = get_finnhub_key()
if st.button("🔄 Refresh news and prices"):
    cached_news.clear()
    cached_quotes.clear()
    cached_scores.clear()
    st.rerun()


# ----------------------------------------------------------------------------
# Today's sector moves
# ----------------------------------------------------------------------------
st.header("Today's move by sector")
try:
    quotes, quote_source = cached_quotes(key)
    show = quotes.sort_values("Change today (%)", ascending=False)[
        ["Sector", "Ticker", "Style", "Price ($)", "Change today (%)"]]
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
    scored["sector"] = [lookup.get(i, {}).get("sector", "General") for i in range(len(scored))]
    method = "rated by Gemini AI"
else:
    scored["sentiment"] = scored["headline"].map(word_count_sentiment)
    scored["sector"] = "General"
    method = "simple positive/negative word count (AI unavailable, so sectors aren't tagged)"
    st.info(f"AI scoring unavailable ({ai_error}). Using a basic word count instead.")
scored["label"] = scored["sentiment"].map(label)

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
k1.metric("Headlines read", len(scored))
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

st.pyplot(charts.sentiment_bars(by_sector, highlight=my_sectors), width="stretch")
if my_sectors:
    st.caption("★ = a sector in your example portfolio.")
st.caption(f"Source: {news_source}. Sentiment {method}.")

with st.expander("See all headlines"):
    table = scored[["datetime", "sector", "label", "sentiment", "headline", "source", "url"]].copy()
    table["datetime"] = pd.to_datetime(table["datetime"]).dt.strftime("%d %b %H:%M")
    st.dataframe(
        table, hide_index=True, width="stretch",
        column_config={
            "datetime": "Time (UTC)", "sector": "Sector", "label": "Mood",
            "sentiment": st.column_config.NumberColumn("Score", format="%+.2f"),
            "headline": st.column_config.TextColumn("Headline", width="large"),
            "url": st.column_config.LinkColumn("Link", display_text="open"),
        },
    )

disclaimer()
