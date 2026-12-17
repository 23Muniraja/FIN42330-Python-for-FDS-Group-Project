"""
Matplotlib charts used across the website.

All charts share one clean style: thin bars, light grid, labels in grey text,
and a colour-blind-safe palette (blue = defensive, orange = cyclical, aqua = cash).
"""

import matplotlib

matplotlib.use("Agg")  # draw off-screen; Streamlit shows the finished figure
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

from utils.config import COLOURS

STYLE_ORDER = ["Defensive", "Cyclical", "Cash"]


def _style_axes(ax, grid_axis="y"):
    """Recessive axes: no box, hairline grid, grey labels."""
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(COLOURS["axis"])
    ax.tick_params(colors=COLOURS["text_secondary"], labelsize=9, length=0)
    ax.grid(axis=grid_axis, color=COLOURS["grid"], linewidth=0.8)
    ax.set_axisbelow(True)


def allocation_bar(portfolio: pd.DataFrame):
    """Horizontal bars of each holding's weight, coloured by style, labelled with %."""
    df = portfolio.sort_values("Weight")
    fig, ax = plt.subplots(figsize=(7, 0.42 * len(df) + 1))
    colours = [COLOURS[s] for s in df["Style"]]
    bars = ax.barh(df["Sector"], df["Weight"], color=colours, height=0.6,
                   edgecolor="white", linewidth=2)
    for bar, w in zip(bars, df["Weight"]):
        ax.text(bar.get_width() + 0.004, bar.get_y() + bar.get_height() / 2, f"{w:.0%}",
                va="center", fontsize=9, color=COLOURS["text"])
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(1.0, decimals=0))
    ax.set_xlim(0, df["Weight"].max() * 1.18)
    _style_axes(ax, grid_axis="x")
    handles = [plt.Rectangle((0, 0), 1, 1, color=COLOURS[s]) for s in STYLE_ORDER
               if s in set(df["Style"])]
    ax.legend(handles, [s for s in STYLE_ORDER if s in set(df["Style"])], frameon=False,
              loc="lower right", fontsize=9)
    ax.set_title("Example portfolio: share of each part", loc="left", fontsize=11,
                 color=COLOURS["text"])
    fig.tight_layout()
    return fig


def style_split(portfolio: pd.DataFrame):
    """One stacked bar: defensive / cyclical / cash split of the whole portfolio."""
    totals = portfolio.groupby("Style")["Weight"].sum().reindex(STYLE_ORDER).fillna(0)
    fig, ax = plt.subplots(figsize=(7, 1.3))
    left = 0.0
    for style, value in totals.items():
        if value <= 0:
            continue
        ax.barh([0], [value], left=left, color=COLOURS[style], height=0.5,
                edgecolor="white", linewidth=2)
        if value >= 0.08:
            ax.text(left + value / 2, 0, f"{style} {value:.0%}", ha="center", va="center",
                    fontsize=9, color="white", fontweight="bold")
        left += value
    ax.set_xlim(0, 1)
    ax.axis("off")
    fig.tight_layout()
    return fig


def score_bars(capacity: float, willingness: float):
    """Two bars on a 1-5 scale: how much risk you can afford vs are comfortable with."""
    fig, ax = plt.subplots(figsize=(7, 1.6))
    labels = ["Comfort with risk\n(willingness)", "Ability to take risk\n(capacity)"]
    values = [willingness, capacity]
    ax.barh(labels, values, color=COLOURS["Defensive"], height=0.5)
    for i, v in enumerate(values):
        ax.text(v + 0.05, i, f"{v:.1f} / 5", va="center", fontsize=9, color=COLOURS["text"])
    ax.set_xlim(0, 5.6)
    ax.set_xticks([1, 2, 3, 4, 5])
    _style_axes(ax, grid_axis="x")
    fig.tight_layout()
    return fig


def backtest_line(value: pd.Series):
    """Growth of €1,000 in the example portfolio (past data)."""
    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.plot(value.index, value.values, color=COLOURS["Defensive"], linewidth=2)
    ax.axhline(value.iloc[0], color=COLOURS["axis"], linewidth=1, linestyle="--")
    ax.annotate(f"€{value.iloc[-1]:,.0f}", (value.index[-1], value.iloc[-1]),
                xytext=(4, 0), textcoords="offset points", fontsize=9, color=COLOURS["text"],
                va="center")
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("€{x:,.0f}"))
    _style_axes(ax)
    ax.set_title("What €1,000 in this mix would have become (past data, not a forecast)",
                 loc="left", fontsize=11, color=COLOURS["text"])
    fig.tight_layout()
    return fig


def sentiment_bars(by_sector: pd.DataFrame, highlight: set[str] | None = None):
    """Average news sentiment per sector: blue = positive, red = negative."""
    df = by_sector.sort_values("avg_sentiment")
    fig, ax = plt.subplots(figsize=(7, 0.42 * len(df) + 1))
    colours = [COLOURS["positive"] if v > 0.05 else COLOURS["negative"] if v < -0.05
               else COLOURS["neutral"] for v in df["avg_sentiment"]]
    labels = [f"{s}  ★" if highlight and s in highlight else s for s in df["sector"]]
    ax.barh(labels, df["avg_sentiment"], color=colours, height=0.6)
    for i, (v, n) in enumerate(zip(df["avg_sentiment"], df["headlines"])):
        ax.text(v + (0.03 if v >= 0 else -0.03), i, f"{v:+.2f} ({n})",
                va="center", ha="left" if v >= 0 else "right", fontsize=8,
                color=COLOURS["text_secondary"])
    ax.axvline(0, color=COLOURS["axis"], linewidth=1)
    ax.set_xlim(-1.15, 1.15)
    _style_axes(ax, grid_axis="x")
    ax.set_title("Average news mood by sector (−1 negative … +1 positive; headline count)",
                 loc="left", fontsize=10, color=COLOURS["text"])
    fig.tight_layout()
    return fig


def diversification_chart(curve: pd.DataFrame):
    """Line: average yearly volatility vs number of sectors held."""
    fig, ax = plt.subplots(figsize=(7, 3))
    ax.plot(curve["Number of sectors"], curve["Average yearly volatility"],
            color=COLOURS["Defensive"], linewidth=2, marker="o", markersize=6)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(1.0, decimals=0))
    ax.set_xticks(curve["Number of sectors"])
    ax.set_xlabel("Number of sectors held (equal amounts)", fontsize=9,
                  color=COLOURS["text_secondary"])
    _style_axes(ax)
    ax.set_title("Risk falls as you spread money across more sectors",
                 loc="left", fontsize=11, color=COLOURS["text"])
    fig.tight_layout()
    return fig


def risk_return_scatter(table: pd.DataFrame):
    """Each sector's past average return vs volatility, coloured defensive/cyclical."""
    fig, ax = plt.subplots(figsize=(7, 4))
    for style in ("Defensive", "Cyclical"):
        sub = table[table["Style"] == style]
        ax.scatter(sub["Yearly volatility"], sub["Average yearly return"], s=60,
                   color=COLOURS[style], label=style, edgecolor="white", linewidth=2, zorder=3)
        for ticker, row in sub.iterrows():
            ax.annotate(row["Sector"], (row["Yearly volatility"], row["Average yearly return"]),
                        xytext=(5, 4), textcoords="offset points", fontsize=8,
                        color=COLOURS["text_secondary"])
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_locator(mtick.MultipleLocator(0.05))
        axis.set_major_formatter(mtick.PercentFormatter(1.0, decimals=0))
    ax.set_xlabel("Risk: yearly volatility", fontsize=9, color=COLOURS["text_secondary"])
    ax.set_ylabel("Past average yearly return", fontsize=9, color=COLOURS["text_secondary"])
    _style_axes(ax, grid_axis="both")
    ax.legend(frameon=False, fontsize=9)
    ax.set_title("Sectors: past risk vs return", loc="left", fontsize=11, color=COLOURS["text"])
    fig.tight_layout()
    return fig
