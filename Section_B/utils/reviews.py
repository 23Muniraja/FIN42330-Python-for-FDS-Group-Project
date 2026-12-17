"""
Peer reviews (saved in data/reviews.json) and the developers' update log.

Reviews are the only thing the website saves to disk, and only what the reviewer
types in (a nickname is optional). They are never sent to the AI.
"""

import json
from datetime import datetime

from utils.config import REVIEWS_FILE

# Developer updates shown on the Reviews & updates page (newest first)
UPDATES = [
    {
        "date": "17 Dec 2026", "version": "1.5",
        "title": "9 sector groups, profile editor, easier reading",
        "notes": [
            "Sectors combined into 9 groups (e.g. Technology & Communication) so the mix is easier to read.",
            "Change your profile any time from 👤 at the top of every page.",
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
            "A 30-second tour of every section when you first open DAMM Hub, with a Skip button.",
            "Take it again any time with \"🧭 Take the tour\" in the sidebar.",
        ],
    },
    {
        "date": "17 Dec 2026", "version": "1.3",
        "title": "Bolder Adventurous level, logo spacing",
        "notes": [
            "Level 5 (Adventurous) now uses risk aversion λ = 1 instead of 2, so it leans clearly more "
            "towards cyclical sectors than level 4.",
            "More space between the DAMM Hub name and the BETA badge.",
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
            "Market mood: a 5-day mood trend with a 3-day rolling average.",
        ],
    },
    {
        "date": "17 Dec 2026", "version": "1.1",
        "title": "DAMM Hub redesign (Level 1 changes)",
        "notes": [
            "New name: DAMM Hub, for Investing and Learning.",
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
    if not REVIEWS_FILE.exists():
        return []
    try:
        return json.loads(REVIEWS_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []  # a damaged file shouldn't crash the page


def save_review(nickname: str, role: str, page: str, stars: int, liked: str, improve: str) -> bool:
    """Append a review. Returns False (instead of crashing) if the file can't be written."""
    reviews = load_reviews()
    reviews.append({
        "time": datetime.now().strftime("%d %b %Y %H:%M"),
        "nickname": (nickname or "Anonymous").strip()[:40],
        "role": role, "page": page, "stars": int(stars),
        "liked": liked.strip()[:600], "improve": improve.strip()[:600],
    })
    try:
        tmp = REVIEWS_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(reviews, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(REVIEWS_FILE)  # write-then-rename, so a crash can't half-write the file
    except OSError:
        return False
    return True
