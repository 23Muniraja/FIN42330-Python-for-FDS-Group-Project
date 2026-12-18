"""
Charts used across Pennywise.

* Interactive charts (hover to see values) use Altair, which ships with Streamlit:
  portfolio split, risk scores, back-test, target planner and news sentiment.
* Static infographics on the Learn page use Matplotlib.

All charts share one clean style and a colour-blind-safe palette
(blue = defensive, orange = cyclical, aqua = cash).
"""

import matplotlib

matplotlib.use("Agg")  # draw off-screen; Streamlit shows the finished figure
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import altair as alt
import numpy as np
import pandas as pd

from utils.config import COLOURS, DARK_COLOURS, SURFACE

STYLE_ORDER = ["Defensive", "Cyclical", "Cash"]


def is_dark() -> bool:
    """True when the visitor is using the dark theme (read from the browser on each run)."""
    try:
        import streamlit as st
        return st.context.theme.type == "dark"
    except Exception:
        return False


def surface() -> str:
    """Card colour for the thin gaps between bar segments (so they never show as white lines in dark mode)."""
    return SURFACE["dark"] if is_dark() else SURFACE["light"]


def C() -> dict:
    """The chart palette for the current theme (light or dark), so charts never clash with the page."""
    return DARK_COLOURS if is_dark() else COLOURS


def _style_axes(ax, grid_axis="y"):
    """Recessive axes: no box, hairline grid, grey labels; transparent so it suits light and dark pages."""
    ax.set_facecolor("none")
    ax.figure.patch.set_alpha(0)
    ax.xaxis.label.set_color(C()["text_secondary"])
    ax.yaxis.label.set_color(C()["text_secondary"])
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(C()["axis"])
    ax.tick_params(colors=C()["text_secondary"], labelsize=9, length=0)
    ax.grid(axis=grid_axis, color=C()["grid"], linewidth=0.8)
    ax.set_axisbelow(True)


def diversification_chart(curve: pd.DataFrame):
    """Line: average yearly volatility vs number of sectors held."""
    fig, ax = plt.subplots(figsize=(7, 3))
    ax.plot(curve["Number of sectors"], curve["Average yearly volatility"],
            color=C()["Defensive"], linewidth=2, marker="o", markersize=6)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(1.0, decimals=0))
    ax.set_xticks(curve["Number of sectors"])
    ax.set_xlabel("Number of sectors held (equal amounts)", fontsize=9,
                  color=C()["text_secondary"])
    _style_axes(ax)
    ax.set_title("Risk falls as you spread money across more sectors",
                 loc="left", fontsize=11, color=C()["text"])
    fig.tight_layout()
    return fig


def risk_return_scatter(table: pd.DataFrame):
    """Each sector's past average return vs volatility, coloured defensive/cyclical."""
    fig, ax = plt.subplots(figsize=(7, 4))
    for style in ("Defensive", "Cyclical"):
        sub = table[table["Style"] == style]
        ax.scatter(sub["Yearly volatility"], sub["Average yearly return"], s=60,
                   color=C()[style], label=style, edgecolor=surface(), linewidth=2, zorder=3)
        for ticker, row in sub.iterrows():
            ax.annotate(row["Sector"], (row["Yearly volatility"], row["Average yearly return"]),
                        xytext=(5, 4), textcoords="offset points", fontsize=8,
                        color=C()["text_secondary"])
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_locator(mtick.MultipleLocator(0.05))
        axis.set_major_formatter(mtick.PercentFormatter(1.0, decimals=0))
    ax.set_xlabel("Risk: yearly volatility", fontsize=9, color=C()["text_secondary"])
    ax.set_ylabel("Past average yearly return", fontsize=9, color=C()["text_secondary"])
    _style_axes(ax, grid_axis="both")
    ax.legend(frameon=False, fontsize=9, labelcolor=C()["text_secondary"])
    ax.set_title("Sectors: past risk vs return", loc="left", fontsize=11, color=C()["text"])
    fig.tight_layout()
    return fig


# ============================================================================
# Interactive charts (Altair): hover over any bar or line to see the values
# ============================================================================
def _alt_style(chart):
    return (chart.configure_view(strokeWidth=0)
                 .configure_axis(labelColor=C()["text_secondary"], titleColor=C()["text_secondary"],
                                 gridColor=C()["grid"], domainColor=C()["axis"], tickColor=C()["axis"],
                                 labelFontSize=12, titleFontSize=12)
                 .configure_legend(labelColor=C()["text_secondary"], titleColor=C()["text_secondary"],
                                   labelFontSize=12, orient="bottom")
                 .configure_title(color=C()["text"], fontSize=14, anchor="start"))


def style_scale():
    return alt.Scale(domain=STYLE_ORDER, range=[C()[s] for s in STYLE_ORDER])


def label_colour():
    """Text colour inside each style's bar segment, chosen so the label keeps 4.5:1 contrast
    (white on Deep Water Blue, near-black on the lighter orange/aqua; near-black on all dark-mode hues)."""
    light = {"Defensive": "#ffffff", "Cyclical": "#0f1a1d", "Cash": "#0f1a1d"}
    colours = ["#0f1a1d"] * len(STYLE_ORDER) if is_dark() else [light[s] for s in STYLE_ORDER]
    return alt.Color("Style:N", scale=alt.Scale(domain=STYLE_ORDER, range=colours), legend=None)


def alt_style_split(portfolio: pd.DataFrame):
    """One stacked bar: defensive / cyclical / cash share of the whole portfolio."""
    totals = (portfolio.groupby("Style")["Weight"].sum().reindex(STYLE_ORDER).dropna()
                       .reset_index())
    totals["order"] = totals["Style"].map({s: i for i, s in enumerate(STYLE_ORDER)})
    bar = alt.Chart(totals).mark_bar(height=38, stroke=surface(), strokeWidth=2).encode(
        x=alt.X("Weight:Q", stack="zero", axis=None, scale=alt.Scale(domain=[0, 1])),
        color=alt.Color("Style:N", scale=style_scale(), legend=None),
        order="order:Q",
        tooltip=[alt.Tooltip("Style:N"), alt.Tooltip("Weight:Q", title="Share", format=".0%")],
    )
    text = alt.Chart(totals[totals["Weight"] >= 0.08]).mark_text(fontWeight="bold").encode(
        x=alt.X("mid:Q"), text="label:N", color=label_colour()
    ).transform_window(cum="sum(Weight)", sort=[alt.SortField("order")]
    ).transform_calculate(mid="datum.cum - datum.Weight / 2",
                          label="datum.Style + ' ' + format(datum.Weight, '.0%')")
    return _alt_style((bar + text).properties(height=50))


def alt_allocation(portfolio: pd.DataFrame):
    """Horizontal bars of each holding's weight, coloured by style."""
    df = portfolio.copy()
    base = alt.Chart(df).encode(
        y=alt.Y("Sector:N", sort=list(df.sort_values("Weight", ascending=False)["Sector"]), title=None),
        x=alt.X("Weight:Q", title=None, axis=alt.Axis(format="%")),
        tooltip=[alt.Tooltip("Sector:N"), alt.Tooltip("Ticker:N"), alt.Tooltip("Style:N"),
                 alt.Tooltip("Weight:Q", title="Share of portfolio", format=".1%")],
    )
    bars = base.mark_bar(cornerRadiusEnd=4, height=18).encode(
        color=alt.Color("Style:N", scale=style_scale(), title=None))
    labels = base.mark_text(align="left", dx=4, color=C()["text"]).encode(
        text=alt.Text("Weight:Q", format=".0%"))
    return _alt_style((bars + labels).properties(height=34 * len(df) + 30,
                                                 title="Example portfolio: share of each part"))


def alt_scores(capacity: float, willingness: float):
    """Ability vs comfort with risk on a 1-5 scale."""
    df = pd.DataFrame({"Score": ["Ability to take risk (capacity)", "Comfort with risk (willingness)"],
                       "Value": [capacity, willingness]})
    base = alt.Chart(df).encode(
        y=alt.Y("Score:N", title=None, sort=list(df["Score"]), axis=alt.Axis(labelLimit=260)),
        x=alt.X("Value:Q", title=None, scale=alt.Scale(domain=[0, 5]), axis=alt.Axis(values=[1, 2, 3, 4, 5])),
        tooltip=[alt.Tooltip("Score:N"), alt.Tooltip("Value:Q", title="Score out of 5", format=".1f")],
    )
    bars = base.mark_bar(cornerRadiusEnd=4, height=22, color=C()["Defensive"])
    labels = base.mark_text(align="left", dx=4, color=C()["text"]).encode(
        text=alt.Text("Value:Q", format=".1f"))
    return _alt_style((bars + labels).properties(height=110))


def _hover_line(df: pd.DataFrame, x: str, series: list[str], colours: list[str], y_title: str,
                y_format: str, band: tuple[str, str] | None = None, dashed: tuple[str, ...] = (),
                hline: float | None = None, hline_label: str = "", y_zero: bool = True):
    """Line chart with a vertical hover rule and a tooltip showing every series at that date.
    `y_zero=False` lets the money axis start near the data (for a short window the line would be flat from €0)."""
    long = df.melt(id_vars=[x], value_vars=series, var_name="Series", value_name="Value")
    scale = alt.Scale(domain=series, range=colours)
    base = alt.Chart(long).encode(x=alt.X(f"{x}:T", title=None, axis=alt.Axis(format="%b %Y", tickCount=7, labelOverlap=True)))
    lines = base.mark_line(strokeWidth=2).encode(
        y=alt.Y("Value:Q", title=y_title, scale=alt.Scale(zero=y_zero),
                axis=alt.Axis(labelExpr="'€' + format(datum.value, ',.0f')")),  # d3 formats can't hold €
        color=alt.Color("Series:N", scale=scale, title=None),
        strokeDash=alt.condition(alt.FieldOneOfPredicate("Series", list(dashed)),
                                 alt.value([5, 4]), alt.value([1, 0])),
    )
    layers = []
    if band:
        layers.append(alt.Chart(df).mark_area(opacity=0.25, color=C()["band"]).encode(
            x=f"{x}:T", y=f"{band[0]}:Q", y2=f"{band[1]}:Q"))
    layers.append(lines)
    if hline is not None:
        layers.append(alt.Chart(pd.DataFrame({"y": [hline], "label": [hline_label]})).mark_rule(
            color=C()["negative"], strokeDash=[6, 4], strokeWidth=1.5).encode(y="y:Q"))
        layers.append(alt.Chart(pd.DataFrame({"y": [hline], "label": [hline_label]})).mark_text(
            align="left", dy=-7, x=4, color=C()["negative"]).encode(y="y:Q", text="label:N"))
    hover = alt.selection_point(fields=[x], nearest=True, on="pointerover", empty=False)
    tooltip = [alt.Tooltip(f"{x}:T", title="Date", format="%b %Y")] + \
              [alt.Tooltip(f"{s}:Q", title=f"{s} (€)", format=",.0f") for s in series]
    layers.append(alt.Chart(df).mark_rule(color=C()["axis"]).encode(
        x=f"{x}:T", opacity=alt.condition(hover, alt.value(1), alt.value(0)), tooltip=tooltip
    ).add_params(hover))
    return alt.layer(*layers)


def alt_backtest(value: pd.Series, period: str = ""):
    """Growth of €1,000 in the example portfolio (past data). `period` (for example "the last 3 years") goes in the title."""
    df = pd.DataFrame({"Date": value.index, "Example portfolio": value.values,
                       "Starting €1,000": value.iloc[0]})
    chart = _hover_line(df, "Date", ["Example portfolio", "Starting €1,000"],
                        [C()["Defensive"], C()["axis"]], None, "€,.0f",
                        dashed=("Starting €1,000",), y_zero=False)
    # Final value written at the end of the line (v1.5)
    last = pd.DataFrame({"Date": [value.index[-1]], "Value": [value.iloc[-1]],
                         "label": [f"€{value.iloc[-1]:,.0f}"]})
    end_point = alt.Chart(last).mark_point(size=70, filled=True, color=C()["Defensive"]).encode(
        x="Date:T", y=alt.Y("Value:Q", scale=alt.Scale(zero=False)))
    end_label = alt.Chart(last).mark_text(align="right", dx=-8, dy=-14, fontWeight="bold", fontSize=13,
                                          color=C()["text"]).encode(x="Date:T", y=alt.Y("Value:Q", scale=alt.Scale(zero=False)),
                                                   text="label:N")
    chart = alt.layer(chart, end_point, end_label)
    return _alt_style(chart.properties(
        height=300, title=f"What €1,000 in this mix would have become{' ' + period if period else ''} "
                          "(past data, not a forecast)"))


def alt_projection(fan: pd.DataFrame, target: float):
    """Target planner fan chart: typical path, 1-in-10 weak/strong range, money paid in, target line."""
    series = ["Strong markets (1 in 10)", "Typical", "Weak markets (1 in 10)", "Money you put in"]
    colours = [C()["band"], C()["Defensive"], C()["band"], C()["text_secondary"]]
    chart = _hover_line(fan, "Date", series, colours, None, "€,.0f",
                        band=("Weak markets (1 in 10)", "Strong markets (1 in 10)"),
                        dashed=("Money you put in",), hline=target, hline_label=f"Target €{target:,.0f}")
    return _alt_style(chart.properties(height=340, title="Possible paths to your target (simulation, not a forecast)"))


def alt_sentiment(by_sector: pd.DataFrame, highlight: set[str] | None = None):
    """Average news sentiment per sector: blue ▲ = positive, orange ▼ = negative, grey – = neutral."""
    df = by_sector.copy()
    df["Sentiment"] = np.where(df["avg_sentiment"] > 0.05, "Positive",
                          np.where(df["avg_sentiment"] < -0.05, "Negative", "Neutral"))
    glyph = {"Positive": "▲", "Neutral": "–", "Negative": "▼"}  # never colour alone
    df["Label"] = [f"{glyph[m]} {s} ★" if highlight and s in highlight else f"{glyph[m]} {s}"
                   for m, s in zip(df["Sentiment"], df["sector"])]
    sentiment_scale = alt.Scale(domain=["Positive", "Neutral", "Negative"],
                           range=[C()["positive"], C()["neutral"], C()["negative"]])
    base = alt.Chart(df).encode(
        y=alt.Y("Label:N", sort=alt.EncodingSortField("avg_sentiment", order="descending"), title=None),
        x=alt.X("avg_sentiment:Q", title="Average sentiment (−1 negative … +1 positive)",
                scale=alt.Scale(domain=[-1, 1])),
        tooltip=[alt.Tooltip("sector:N", title="Sector"),
                 alt.Tooltip("avg_sentiment:Q", title="Average sentiment", format="+.2f"),
                 alt.Tooltip("headlines:Q", title="Headlines"),
                 alt.Tooltip("positive:Q", title="Positive"), alt.Tooltip("negative:Q", title="Negative")],
    )
    bars = base.mark_bar(height=16, cornerRadius=3).encode(color=alt.Color("Sentiment:N", scale=sentiment_scale, title=None))
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=C()["axis"]).encode(x="x:Q")
    return _alt_style((bars + zero).properties(height=30 * len(df) + 40,
                                               title="News sentiment by sector (★ = in your portfolio)"))


def alt_compare_levels(levels: list[dict]):
    """Defensive / cyclical / cash split for the user's level and the levels either side (v1.2)."""
    rows = []
    for item in levels:
        label = f"Level {item['level']} – {item['name']}" + ("  (you)" if item["is_user"] else "")
        totals = item["portfolio"].groupby("Style")["Weight"].sum()
        start = 0.0
        for i, style in enumerate(STYLE_ORDER):
            share = float(totals.get(style, 0))
            rows.append({"Level": label, "Style": style, "Share": share, "start": start,
                         "end": start + share, "mid": start + share / 2})
            start += share
    df = pd.DataFrame(rows)
    order = list(dict.fromkeys(df["Level"]))
    # Bars drawn from explicit start/end values (no stacking), in a layer with their % labels:
    # Streamlit squashed the plain stacked version into a single row.
    base = alt.Chart(df).encode(y=alt.Y("Level:N", title=None, sort=order, axis=alt.Axis(labelLimit=260)))
    bars = base.mark_bar(height=26, stroke=surface(), strokeWidth=2).encode(
        x=alt.X("start:Q", title=None, axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
        x2="end:Q",
        color=alt.Color("Style:N", scale=style_scale(), title=None),
        tooltip=[alt.Tooltip("Level:N"), alt.Tooltip("Style:N"), alt.Tooltip("Share:Q", format=".0%")],
    )
    labels = base.transform_filter("datum.Share >= 0.08").mark_text(fontWeight="bold").encode(
        x="mid:Q", text=alt.Text("Share:Q", format=".0%"), color=label_colour())
    return _alt_style((bars + labels).properties(height=52 * len(levels) + 20,
                                                 title="How the mix changes with the risk level"))


def alt_sentiment_trend(daily: pd.DataFrame, title: str):
    """Daily average news sentiment with its 3-day rolling average (v1.2)."""
    base = alt.Chart(daily).encode(x=alt.X("date:T", title=None, axis=alt.Axis(format="%a %d %b", tickCount="day")))
    tooltip = [alt.Tooltip("date:T", title="Day", format="%a %d %b"),
               alt.Tooltip("sentiment:Q", title="Average sentiment", format="+.2f"),
               alt.Tooltip("rolling:Q", title="3-day rolling average", format="+.2f"),
               alt.Tooltip("headlines:Q", title="Headlines")]
    zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=C()["axis"]).encode(y="y:Q")
    rolling = base.mark_line(strokeDash=[5, 4], strokeWidth=2, color=C()["text_secondary"]).encode(
        y=alt.Y("rolling:Q"))
    line = base.mark_line(strokeWidth=2, color=C()["Defensive"]).encode(
        y=alt.Y("sentiment:Q", title="Sentiment (−1 … +1)", scale=alt.Scale(domain=[-1, 1])))
    points = base.mark_point(size=80, filled=True, color=C()["Defensive"]).encode(y="sentiment:Q", tooltip=tooltip)
    return _alt_style((zero + rolling + line + points).properties(height=260, title=title))


def alt_drift(df: pd.DataFrame):
    """Target vs current weight for each holding of a loaded portfolio (v1.2)."""
    long = pd.concat([
        df.assign(Which="Target", Weight=df["Target weight"]),
        df.assign(Which="Now", Weight=df["Current weight"]),
    ])[["Sector", "Which", "Weight", "Drift (points)"]]
    order = list(df.sort_values("Target weight", ascending=False)["Sector"])
    bars = alt.Chart(long).mark_bar(height=11, cornerRadiusEnd=3).encode(
        y=alt.Y("Sector:N", sort=order, title=None),
        yOffset=alt.YOffset("Which:N", sort=["Target", "Now"]),
        x=alt.X("Weight:Q", title=None, axis=alt.Axis(format="%")),
        color=alt.Color("Which:N", scale=alt.Scale(domain=["Target", "Now"],
                                                   range=[C()["axis"], C()["Defensive"]]), title=None),
        tooltip=[alt.Tooltip("Sector:N"), alt.Tooltip("Which:N"), alt.Tooltip("Weight:Q", format=".1%"),
                 alt.Tooltip("Drift (points):Q", title="Drift (percentage points)", format="+.1f")],
    )
    return _alt_style(bars.properties(height=34 * len(df) + 40, title="Target mix vs today's mix"))
