"""
Peer reviews and the developers' update log.

Storage (v1.6): every review is saved as ONE small JSON file in the `reviews/` folder, named
<date-time>_<nickname>.json. The folder is part of the GitHub repository, so testers can share reviews:
    1. `git pull` to get everyone else's reviews,
    2. run the site and leave a review,
    3. `git add reviews && git commit -m "Review from <name>" && git push`.
One file per review means two people pushing at the same time never edit the same file, so there are
no merge conflicts. Reviews from before v1.6 (data/reviews.json) are still read.
Reviews contain only what the reviewer types and are never sent to the AI.
"""

import json
import re
from datetime import datetime

from utils.config import BASE_DIR, REVIEWS_FILE

REVIEWS_DIR = BASE_DIR / "reviews"

# Developer updates shown on the Reviews & updates page (newest first)
UPDATES = [
    {
        "date": "18 Dec 2026", "version": "2.1",
        "title": "A smaller stock sample, look-back buttons and an About page",
        "notes": [
            "The stock lists and example portfolios now use a sample of 18 stocks (2 for each sector group), so pages load faster.",
            "How this mix behaved in the past has buttons for 1, 3, 5 and 10 years, with the numbers in a highlighted box.",
            "The Market Sentiment page now starts with today's move by sector, and Markets has clearer names.",
            "New About us page with the creators, their LinkedIn profiles and what each part of the site does.",
            "The side bar now starts closed.",
            "The website is now called Pennywise.",
        ],
    },
    {
        "date": "18 Dec 2026", "version": "2.0",
        "title": "Version 2: stocks, three portfolios and a Markets page",
        "notes": [
            "Example portfolios now hold individual stocks: the top 5 of each sector group by our score, and you can change any weight or replace a stock.",
            "My portfolio shows three portfolios: the risk-level mix, the highest Sharpe ratio and the highest Treynor ratio.",
            "The risk questions now change with your answers (2 to 7 questions).",
            "New Markets page: top 10 stocks per sector and the lists of the S&P 500, S&P SmallCap 600 and sector indices.",
            "Company news can be loaded for the stocks in your mix. All of this uses past data and is not advice.",
        ],
    },
    {
        "date": "18 Dec 2026", "version": "1.14",
        "title": "A simpler goal step",
        "notes": [
            "There are now five goals. Only House or rent deposit, Further education and Retirement ask for a target amount and year.",
            "Every goal asks the same: how much you could start with, and whether you would like a regular investment plan (monthly or yearly).",
            "My portfolio skips the target planner, with a short note, when your goal has no target.",
        ],
    },
    {
        "date": "18 Dec 2026", "version": "1.13",
        "title": "A friendlier Learn page",
        "notes": [
            "Learn now shows the 11 topics as photo cards. Open one to read it, try a live example and check yourself with 3 questions.",
            "Your progress (topics read, quiz scores) is only kept in your browser tab, and there are no points or streaks.",
        ],
    },
    {
        "date": "18 Dec 2026", "version": "1.12",
        "title": "Steadier AI and a shorter update list",
        "notes": [
            "When Google's AI is busy, Pennywise now tries again a couple of times before giving up.",
            "This list shows the 5 latest updates; older ones are in \"Show all updates\".",
        ],
    },
    {
        "date": "18 Dec 2026", "version": "1.11",
        "title": "Shorter lists",
        "notes": [
            "Market Sentiment now lists 10 headlines (major sources and the most recent); the sentiment still uses all of them.",
            "Reviews shows the 5 newest first; older reviews are in a \"Show all reviews\" box.",
        ],
    },
    {
        "date": "18 Dec 2026", "version": "1.10",
        "title": "One look everywhere, US market, better tour",
        "notes": [
            "The new blue-and-navy look from the Home page now covers every page, in light and dark mode.",
            "The site says clearly that it follows the US market, and Market Sentiment keeps only headlines that matter for US stocks.",
            "The tour highlights each top-bar button together with its matching Home card.",
        ],
    },
    {
        "date": "18 Dec 2026", "version": "1.9",
        "title": "Pages open faster",
        "notes": [
            "The site now gets the market news, sector prices and AI headline scores ready in the background while you look around.",
            "Market Sentiment, My portfolio, Portfolio manager and Learn open much faster as a result.",
        ],
    },
    {
        "date": "18 Dec 2026", "version": "1.8",
        "title": "A friendlier Home page with photos",
        "notes": [
            "The Home page now has three photo cards: build your profile, check the market sentiment, ask the AI.",
            "Cards for your profile, the market sentiment and the AI chat, in light and dark mode.",
            "Only the Home page changed; everything else works as before.",
        ],
    },
    {
        "date": "17 Dec 2026", "version": "1.7",
        "title": "Calmer colours and simpler icons",
        "notes": [
            "New calm colour palette in light and dark mode, with clearer text and borders.",
            "Charts use colour-blind-safe blue, orange and aqua, and every bar or sentiment row also has a label or a ▲ / ▼ mark.",
            "Emoji replaced by simple icons that follow the theme colour.",
            "A clear teal outline shows where you are when you use the keyboard.",
        ],
    },
    {
        "date": "17 Dec 2026", "version": "1.6",
        "title": "Dark mode, a pointing tour, shared reviews",
        "notes": [
            "Dark mode: switch with the button in the top bar; every page, chart and card follows.",
            "The guided tour now points at each part of the page instead of showing cards.",
            "Piggy bank appears from the first question, centred on the right.",
            "Shorter \"Why this mix?\" with a details section.",
            "Reviews are saved one file each in the reviews/ folder, so testers can share them through GitHub.",
        ],
    },
    {
        "date": "17 Dec 2026", "version": "1.5",
        "title": "9 sector groups, profile editor, easier reading",
        "notes": [
            "Sectors combined into 9 groups (e.g. Technology & Communication) so the mix is easier to read.",
            "Change your profile any time from \"My profile\" at the top of every page.",
            "Piggy bank stays on the right while you answer the questions.",
            "A ↓ button takes you to the bottom of long pages.",
            "Clearer comparison chart, final value on the past-performance chart, full reasons in Why this mix?",
            "New chat icons; the chat box no longer makes the page jump.",
        ],
    },
    {
        "date": "17 Dec 2026", "version": "1.4",
        "title": "Guided tour",
        "notes": [
            "A 30-second tour of every section when you first open Pennywise, with a Skip button.",
            "Take it again any time with \"Take the tour\" in the sidebar.",
        ],
    },
    {
        "date": "17 Dec 2026", "version": "1.3",
        "title": "Bolder Adventurous level, logo spacing",
        "notes": [
            "Level 5 (Adventurous) now uses risk aversion λ = 1 instead of 2, so it leans clearly more "
            "towards cyclical sectors than level 4.",
            "More space between the Pennywise name and the BETA badge.",
            "Navigation in two rows, so every section is always visible.",
            "Fixed: the piggy bank and the home page ticks now show up.",
        ],
    },
    {
        "date": "17 Dec 2026", "version": "1.2",
        "title": "Calm Clarity design, Why this mix?, Portfolio manager",
        "notes": [
            "New look (design option C): light background, teal buttons, centred home page with a checklist card.",
            "Every sector now keeps at least 2% of the shares part, so all 11 sectors are always held.",
            "\"Why this mix?\": a reason for every sector's share, worked out from the optimiser's own numbers.",
            "Compare your portfolio with the levels either side of yours.",
            "Portfolio manager: download your portfolio (JSON or CSV), load it later, see drift and rebalancing.",
            "Market Sentiment: a 5-day sentiment trend with a 3-day rolling average.",
        ],
    },
    {
        "date": "17 Dec 2026", "version": "1.1",
        "title": "Pennywise redesign (Level 1 changes)",
        "notes": [
            "New name: Pennywise, for Investing and Learning.",
            "Top navigation bar with a tab for every section.",
            "Profile rebuilt as step-by-step cards with a piggy bank that fills as you answer.",
            "\"i\" explanations for every question and its options.",
            "Starting amount and monthly amount are now exact euro values.",
            "Interactive charts: hover to see values.",
            "New target planner: how long it might take to reach your goal.",
            "Chats now have a fixed question box at the bottom and a scrollable conversation.",
            "This Reviews & updates page.",
        ],
    },
    {
        "date": "16 Dec 2026", "version": "1.0",
        "title": "First version",
        "notes": [
            "Profile, 10-question risk questionnaire and scoring.",
            "Example portfolio: cash share + 11 sectors (mean-variance, max 25% per sector).",
            "Gemini explanation, Finnhub news sentiment and a Learn page with sources.",
        ],
    },
]


def load_reviews() -> list[dict]:
    """All reviews, oldest first: one file each in reviews/, plus any older ones in data/reviews.json."""
    reviews = []
    if REVIEWS_FILE.exists():                      # reviews saved before v1.6
        try:
            reviews += json.loads(REVIEWS_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    if REVIEWS_DIR.exists():
        for path in sorted(REVIEWS_DIR.glob("*.json")):
            try:
                item = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(item, dict) and "stars" in item:
                    reviews.append(item)
            except (json.JSONDecodeError, OSError):
                continue                           # one damaged file shouldn't hide the others
    return sorted(reviews, key=lambda r: r.get("saved_at", r.get("time", "")))


RECENT_UPDATES = 5   # developer updates shown by default; older ones go in an expander
RECENT_REVIEWS = 5   # reviews shown by default on the Reviews page; the rest go in an expander


def split_updates(updates: list[dict] = None, n: int = RECENT_UPDATES) -> tuple[list[dict], list[dict]]:
    """(the n latest updates, all the older ones). UPDATES is kept newest first, so this is a slice."""
    updates = UPDATES if updates is None else updates
    return updates[:n], updates[n:]


def review_time(review: dict) -> datetime:
    """When a review was written. New files have "saved_at" (the same moment as the date-time in the file
    name); reviews from before v1.6 only have "time" ("16 Dec 2026 10:00"). Unreadable -> the oldest possible."""
    try:
        return datetime.fromisoformat(review["saved_at"])
    except (KeyError, TypeError, ValueError):
        pass
    try:
        return datetime.strptime(review["time"], "%d %b %Y %H:%M")
    except (KeyError, TypeError, ValueError):
        return datetime.min


def newest_first(reviews: list[dict]) -> list[dict]:
    return sorted(reviews, key=review_time, reverse=True)


def split_recent(reviews: list[dict], n: int = RECENT_REVIEWS) -> tuple[list[dict], list[dict]]:
    """(the n newest reviews, all the older ones), each newest first."""
    ordered = newest_first(reviews)
    return ordered[:n], ordered[n:]


def save_review(nickname: str, role: str, page: str, stars: int, liked: str, improve: str) -> bool:
    """Save one review as its own file in reviews/. Returns False (instead of crashing) if it can't be written."""
    now = datetime.now()
    name = (nickname or "Anonymous").strip()[:40] or "Anonymous"
    review = {
        "saved_at": now.isoformat(timespec="seconds"),
        "time": now.strftime("%d %b %Y %H:%M"),
        "nickname": name, "role": role, "page": page, "stars": int(stars),
        "liked": liked.strip()[:600], "improve": improve.strip()[:600],
    }
    slug = re.sub(r"[^A-Za-z0-9]+", "-", name).strip("-").lower() or "anonymous"
    try:
        REVIEWS_DIR.mkdir(exist_ok=True)
        path = REVIEWS_DIR / f"{now:%Y%m%d-%H%M%S}_{slug}.json"
        n = 1
        while path.exists():                       # two reviews in the same second: add a number
            n += 1
            path = REVIEWS_DIR / f"{now:%Y%m%d-%H%M%S}_{slug}-{n}.json"
        path.write_text(json.dumps(review, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        return False
    return True
