"""
Automated checks of Pennywise: data, scoring, portfolio maths, target planner, portfolio files,
what is sent to the AI (privacy) and how its answers are checked, and news storage.

Run from the Section_B folder (needs data/sector_prices_monthly.csv, made by refresh_data.py):
    pip install pytest
    python -m pytest tests -q
No API keys are needed: AI calls are replaced by fakes, so nothing is sent anywhere.
"""
import json, sys
from datetime import date, datetime
from pathlib import Path
from unittest import mock
import numpy as np, pandas as pd, pytest
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the app folder
from utils.config import GROUPS, RISK_LEVELS, SECTORS, MIN_SECTOR_WEIGHT, MAX_SECTOR_WEIGHT, to_group_name
from utils.questionnaire import (ALL_QUESTIONS, answered_path, expected_total, horizon_from_target_year, is_answered,
                                 question_path, score_answers)
from utils.portfolio import group_returns, monthly_returns, build_portfolio, backtest, performance_stats, estimate_inputs, optimise_weights
from utils import llm, manager, news, projection
from utils.explain import why_this_mix

PRICES = pd.read_csv(Path(__file__).resolve().parent.parent / "data" / "sector_prices_monthly.csv", index_col=0, parse_dates=True)
ETF_R = monthly_returns(PRICES)
R = group_returns(ETF_R)            # the 9 sector groups the portfolio is built on

def fill(profile, pick):
    """Answer the questions on the path one at a time, the way the page does, until the path is complete."""
    a = {}
    while True:
        path, done = answered_path(profile, a, this_year=2026)
        if done:
            return a
        q = path[-1]
        a[q["id"]] = pick(q)
LOW = lambda q: 1 if q["type"] == "slider" else q["options"][0][0]
HIGH = lambda q: 5 if q["type"] == "slider" else q["options"][-1][0]
LOWEST = fill(None, LOW)             # general-savings style goal: the horizon is asked
HIGHEST = fill(None, HIGH)
def target_profile(year):            # a goal with a target year: the horizon comes from the year, it is not asked
    return {"goal": "Retirement", "target_amount": 10000.0, "target_year": year, "start_amount": 1000.0}

# ---------------- Data collection ----------------
def test_price_data_complete():
    assert list(PRICES.columns) == list(SECTORS)
    assert PRICES.isna().sum().sum() == 0 and len(PRICES) >= 90
    assert (ETF_R.abs() < 0.5).all().all()       # no impossible monthly moves

def test_groups_cover_every_etf_once():
    etfs = [e for g in GROUPS.values() for e in g["etfs"]]
    assert sorted(etfs) == sorted(SECTORS) and len(GROUPS) == 9
    assert to_group_name("Materials") == "Industrials & Materials" and to_group_name("General") == "General"
    tech = R["TECH"]; assert abs(tech - ETF_R[["XLK", "XLC"]].mean(axis=1)).max() < 1e-12

# ---------------- Questionnaire flow and scoring (v2) ----------------
def ids(profile, a): return [q["id"] for q in question_path(profile, a, this_year=2026)]

def test_extremes_give_levels_1_and_5():
    assert score_answers(LOWEST, this_year=2026)["level"] == 1 and score_answers(HIGHEST, this_year=2026)["level"] == 5
    for year in (2027, 2029, 2040):                                    # goals with a target year
        assert score_answers(fill(target_profile(year), LOW), target_profile(year), 2026)["level"] == 1
    assert score_answers(fill(target_profile(2040), HIGH), target_profile(2040), 2026)["level"] == 5

def test_every_path_gives_a_level():
    """Walk every combination of answers (the three long-path rating questions use only their lowest and highest)."""
    def walk(profile, a):
        path, done = answered_path(profile, a, this_year=2026)
        if done:
            r = score_answers(a, profile, 2026)
            assert 1 <= r["level"] <= 5 and 1 <= r["capacity"] <= 5 and 1 <= r["willingness"] <= 5
            return 1
        q = path[-1]
        if q["id"] in ("comfort", "portfolios", "return_goal"):
            choices = [1, 5] if q["type"] == "slider" else [q["options"][0][0], q["options"][-1][0]]
        else:
            choices = [1, 3, 5] if q["type"] == "slider" else [lab for lab, _ in q["options"]]
        return sum(walk(profile, {**a, q["id"]: c}) for c in choices)
    counts = [walk(None, {})] + [walk(target_profile(y), {}) for y in (2027, 2028, 2030, 2040)]
    assert all(c > 0 for c in counts) and counts[0] > counts[1]

def test_branching_follows_the_brief():
    g = None                                                              # horizon is asked
    assert ids(g, {}) == ["horizon"]
    short = {"horizon": "Within 1 year"}                                  # under 1 year: no experience question, short loss question
    assert ids(g, short) == ["horizon", "loss"] and question_path(g, short)[-1]["variant"] == "short"
    medium = {"horizon": "1–3 years"}                                     # 1-3 years: only the loss question (plain wording)
    assert question_path(g, medium)[-1]["variant"] == "plain" and ids(g, medium) == ["horizon", "loss"]
    long_ = {"horizon": "5–10 years"}                                     # 3+ years: experience comes next
    assert ids(g, long_) == ["horizon", "experience"]
    novice = {**long_, "experience": "None. I'm new to investing"}
    assert question_path(g, novice)[-1]["variant"] == "plain"             # no experience: plain wording with examples
    some = {**long_, "experience": "A little, for example an app or a fund"}
    assert question_path(g, some)[-1]["variant"] == "detailed"            # some / experienced: detailed wording
    calm = {**some, "loss": "Leave it as it is and keep to my plan"}      # not low tolerance: no income question
    assert ids(g, calm) == ["horizon", "experience", "loss", "comfort"]
    nervous = {**some, "loss": "Move everything to cash"}                 # low tolerance: income and savings is asked
    assert ids(g, nervous) == ["horizon", "experience", "loss", "income_savings"]
    low_short = {**short, "loss": "Take some of it out"}
    assert ids(g, low_short) == ["horizon", "loss", "income_savings"]
    assert "comfort" not in ids(g, {**medium, "loss": "Leave it and wait for prices to recover"})   # long path only

def test_goal_with_a_target_year_does_not_ask_the_horizon():
    assert ids(target_profile(2040), {})[0] == "experience" and ids(target_profile(2027), {})[0] == "loss"
    assert ids({"goal": "Not sure yet"}, {})[0] == "horizon" and ids({"goal": "Building general savings"}, {})[0] == "horizon"
    assert horizon_from_target_year(2027, 2026)[0] == "short" and horizon_from_target_year(2028, 2026)[0] == "medium"
    assert horizon_from_target_year(2029, 2026)[0] == "medium" and horizon_from_target_year(2030, 2026)[0] == "long"

def test_horizon_cap_applies():
    a = fill(None, lambda q: "1–3 years" if q["id"] == "horizon" else HIGH(q))   # boldest answers, but only 1-3 years
    r = score_answers(a, None, 2026)
    assert r["level"] == 2 and r["horizon_cap"] == 2 and r["willingness"] == 5 and r["capacity"] == 2
    assert any("comfortable with risk" in x for x in r["reasons"])                # the caution is explained
    # a case where the cap itself lowers the level: 3-5 years, a strong income and savings answer
    b = {"horizon": "3–5 years", "experience": "A little, for example an app or a fund",
         "loss": "Move part of it to cash to lower the risk",
         "income_savings": "My income is steady, and I have saved more than 6 months of living costs",
         "comfort": 5, "portfolios": "D: best year +25%, worst year −32%",
         "return_goal": "As much growth as possible, and big losses along the way are OK"}
    r = score_answers(b, None, 2026)
    assert r["uncapped_level"] == 4 and r["horizon_cap"] == 3 and r["level"] == 3 and any("soon" in x for x in r["reasons"])
    p = target_profile(2027)                                                       # a target next year: cap 1 even with the boldest answers
    r = score_answers(fill(p, HIGH), p, 2026); assert r["level"] == 1 and r["horizon_cap"] == 1

def test_level_is_the_lower_of_capacity_and_willingness():
    a = {"horizon": "More than 10 years", "experience": "A little, for example an app or a fund",
         "loss": "Move everything to cash",
         "income_savings": "My income is steady, and I have saved more than 6 months of living costs",
         "comfort": 5, "portfolios": "D: best year +25%, worst year −32%",
         "return_goal": "As much growth as possible, and big losses along the way are OK"}
    r = score_answers(a, None, 2026)
    assert r["capacity"] == 5 and r["willingness"] == 4 and r["level"] == 4          # willingness (1+5+5+5)/4 is the lower one
    assert r["capacity"] > r["willingness"]

def test_skipped_questions_do_not_count_and_stale_answers_are_ignored():
    base = dict(HIGHEST)
    r1 = score_answers(base, None, 2026)
    extra = {**base, "income_savings": "I have no regular income and little or no savings set aside"}   # not asked on this path
    assert score_answers(extra, None, 2026) == r1 and "income_savings" not in r1["path"]
    short = {**base, "horizon": "Within 1 year"}                             # now short: experience/comfort/etc. are skipped
    assert "experience" not in score_answers(fill(None, lambda q: short.get(q["id"]) if is_answered(q, short) else HIGH(q)), None, 2026)["path"]
    stale = {**base, "experience": "None. I'm new to investing"}             # wording changed to plain: the old "detailed" answer no longer fits
    path, done = answered_path(None, stale, this_year=2026)
    assert not done and path[-1]["id"] == "loss" and path[-1]["variant"] == "plain"

def test_missing_answer_rejected_and_piggy_total():
    a = dict(HIGHEST); a.pop("comfort")
    with pytest.raises(ValueError): score_answers(a, None, 2026)
    with pytest.raises(ValueError): score_answers({}, None, 2026)
    assert expected_total(None, {}, 2026) == 7                               # the longest path while nothing is known
    assert expected_total(None, HIGHEST, 2026) == len(question_path(None, HIGHEST, this_year=2026)) == 6
    assert expected_total(None, LOWEST, 2026) == 3                           # horizon, loss, income and savings
    assert all(q["id"] for q in ALL_QUESTIONS)

# ---------------- Portfolio processing ----------------
@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_weights_valid(level):
    p = build_portfolio(level, R)
    assert abs(p.Weight.sum() - 1) < 1e-6 and len(p[p.Ticker != "CASH"]) == len(GROUPS)
    eq = 1 - RISK_LEVELS[level]["cash"]
    shares = p[p.Ticker != "CASH"].Weight / eq
    assert shares.min() >= MIN_SECTOR_WEIGHT - 1e-4 and shares.max() <= MAX_SECTOR_WEIGHT + 1e-4
def test_risk_rises_with_level():
    cyc = [build_portfolio(l, R).query("Style=='Cyclical'").Weight.sum() for l in range(1, 6)]
    vol = [performance_stats(backtest(build_portfolio(l, R), R))["Yearly volatility"] for l in range(1, 6)]
    assert all(b > a for a, b in zip(cyc, cyc[1:])) and all(b > a for a, b in zip(vol, vol[1:]))
def test_why_matches_weights():
    w = why_this_mix(3, R)["table"]; p = build_portfolio(3, R).set_index("Ticker").Weight
    for row in w.itertuples():
        assert abs(row._4 - p[row.Ticker]) < 1e-9
        share = row._4 / (1 - RISK_LEVELS[3]["cash"])
        if row.Role == "At the minimum": assert share <= MIN_SECTOR_WEIGHT + 0.004
        if row.Role == "At the maximum": assert share >= MAX_SECTOR_WEIGHT - 0.004

# ---------------- Target planner ----------------
def test_projection_zero_returns_exact():
    flat = pd.Series(np.zeros(60))
    v = projection.simulate_values(flat, 1000, 100, months=120, n_paths=50)
    hits = projection.months_to_target(v, 2000)
    assert set(hits) == {10.0}                    # 1000 + 10 x 100 = 2000 after 10 months
def test_projection_cautious_slower():
    pr = projection.portfolio_monthly_returns(build_portfolio(3, R), R)
    a = projection.summarise(projection.simulate_values(pr, 1000, 100, return_scale=0.5), 20000, 1000, 100, 60)
    b = projection.summarise(projection.simulate_values(pr, 1000, 100, return_scale=1.0), 20000, 1000, 100, 60)
    assert a["typical"] >= b["typical"] and a["fast"] <= a["typical"] <= a["slow"]

# ---------------- Portfolio files (storage stays with the user) ----------------
def test_file_round_trip_and_no_personal_data():
    rec = manager.make_record(build_portfolio(3, R), 3, 2000, PRICES.iloc[-1].to_dict())
    for name, data in [("p.json", manager.record_to_json(rec)), ("p.csv", manager.record_to_csv(rec))]:
        back = manager.parse_upload(name, data.encode())
        df = manager.drift_table(back, PRICES.iloc[-1].to_dict())
        assert len(back["holdings"]) == 12              # 11 real ETFs (groups split equally) + cash
        assert abs(df["Value now"].sum() - 2000) < 0.01 and df["Drift (points)"].abs().max() < 0.001  # file rounds units to 6 decimals
        assert "MJ" not in data and "gender" not in data.lower() and '"name"' not in data
def test_rebalance_trades_balance():
    rec = manager.make_record(build_portfolio(3, R), 3, 2000, PRICES.iloc[-13].to_dict())
    df = manager.drift_table(rec, PRICES.iloc[-1].to_dict())
    t = df["Value now"].sum() * df["Target weight"] - df["Value now"]
    assert abs(t.sum()) < 1e-6                    # money sold = money bought
    plan = manager.top_up_plan(df, 150); assert abs(plan["Add (€)"].sum() - 150) < 0.01
@pytest.mark.parametrize("bad", [b"hello", b'{"holdings":[{"ticker":"ZZZNOTASTOCK","target_weight":1,"price_at_start":1,"units":1}]}',
                                 b'{"holdings":[{"ticker":"XLK","target_weight":0.5,"price_at_start":1,"units":1}]}'])
def test_bad_files_rejected(bad):
    with pytest.raises(ValueError): manager.parse_upload("x.json", bad)

# ---------------- AI: what is sent (privacy) and how answers are checked ----------------
PROFILE = {"name": "Zaphod", "age": 24, "gender": "Non-binary", "occupation": "Student", "goal": "Retirement",
           "target_amount": 15000.0, "target_year": 2032, "start_amount": 2000.0, "monthly": 150.0}
def test_name_and_gender_never_sent():
    p = build_portfolio(3, R); r = score_answers(HIGHEST)
    facts = llm.build_portfolio_facts(PROFILE, HIGHEST, r, "Balanced", p, performance_stats(backtest(p, R)))
    sent = {}
    def fake(system, contents, **kw):
        sent["system"], sent["contents"] = system, contents; return "ok", None
    with mock.patch.object(llm, "ask_gemini", side_effect=fake):
        llm.portfolio_chat_reply(facts, [{"role": "user", "content": "Explain my example portfolio"}])
    blob = json.dumps(sent)
    assert "Zaphod" not in blob and "Non-binary" not in blob and "gender" not in blob
def test_sentiment_sends_only_headlines_and_cleans_answer():
    sent = {}
    def fake(system, contents, **kw):
        sent["c"] = contents
        return json.dumps({"x": [{"id": 0, "sentiment": 4, "sector": "Crypto"}, {"id": 1, "sentiment": -0.5, "sector": "Energy"}]}), None
    with mock.patch.object(llm, "ask_gemini", side_effect=fake):
        out, err = llm.score_headlines(["Stocks rally", "Oil falls"])
    assert err is None and json.loads(sent["c"]) == [{"id": 0, "headline": "Stocks rally"}, {"id": 1, "headline": "Oil falls"}]
    assert out[0]["sentiment"] == 1.0 and out[0]["sector"] == "General"   # clipped and cleaned
def test_bad_ai_json_falls_back():
    with mock.patch.object(llm, "ask_gemini", return_value=("not json", None)):
        out, err = llm.score_headlines(["a"])
    assert out is None and "word count" in err
def test_missing_key_never_crashes(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    text, err = llm.ask_gemini("sys", "hi"); assert text is None and "GEMINI_API_KEY" in err
def test_gemini_call_shape(monkeypatch):
    """Checks the real google-genai call is built correctly (model, system message, JSON mode)."""
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    captured = {}
    class FakeModels:
        def generate_content(self, model, contents, config):
            captured.update(model=model, contents=contents, config=config)
            return mock.Mock(text='[{"id":0,"sentiment":0.3,"sector":"Technology"}]')
    with mock.patch("google.genai.Client", return_value=mock.Mock(models=FakeModels())):
        out, err = llm.score_headlines(["Chip stocks climb"])
    assert err is None and out[0]["sector"] == "Technology"
    assert captured["model"] == llm.GEMINI_MODEL and captured["config"].response_mime_type == "application/json"
    assert "label financial news" in captured["config"].system_instruction

# ---------------- News storage and trend ----------------
def test_history_dedupe_and_trend(tmp_path, monkeypatch):
    monkeypatch.setattr(news, "SENTIMENT_HISTORY", tmp_path / "h.csv")
    df = pd.DataFrame({"datetime": pd.to_datetime(["2026-12-14 10:00", "2026-12-15 10:00", "2026-12-16 10:00"], utc=True),
                       "headline": ["a", "b", "c"], "sector": "General", "sentiment": [-0.4, 0.0, 0.4]})
    assert news.save_to_history(df, "AI") == 3 and news.save_to_history(df, "AI") == 0
    d = news.daily_sentiment(news.load_history()); assert len(d) == 3
    assert news.trend_message(d)[0] == "Sentiment is improving"
    saved = pd.read_csv(tmp_path / "h.csv"); assert list(saved.columns) == ["datetime", "headline", "sector", "sentiment", "method"]


# ---------------- Reviews: one file per review (shared through GitHub) ----------------
def test_reviews_one_file_each(tmp_path, monkeypatch):
    from utils import reviews
    monkeypatch.setattr(reviews, "REVIEWS_DIR", tmp_path / "reviews")
    monkeypatch.setattr(reviews, "REVIEWS_FILE", tmp_path / "old.json")
    (tmp_path / "old.json").write_text(json.dumps([{"time": "16 Dec 2026 10:00", "nickname": "Old", "stars": 3,
                                                    "role": "Tester", "page": "Home", "liked": "", "improve": ""}]))
    assert reviews.save_review("Ana Ó", "Classmate", "Home", 5, "Nice", "")
    assert reviews.save_review("Ana Ó", "Classmate", "Home", 4, "Again", "")      # same second: no overwrite
    files = list((tmp_path / "reviews").glob("*.json"))
    assert len(files) == 2 and all("_ana" in f.name for f in files)
    loaded = reviews.load_reviews()
    assert len(loaded) == 3 and {r["nickname"] for r in loaded} == {"Old", "Ana Ó"}
    (tmp_path / "reviews" / "broken.json").write_text("{not json")
    assert len(reviews.load_reviews()) == 3                                       # damaged file skipped

def test_why_short_reasons():
    w = why_this_mix(3, R)
    assert len(w["short_summary"]) == 2 and w["table"]["In short"].str.len().max() < 60


# ---------------- Look and feel (v1.7) ----------------
def _lum(hex_colour):
    h = hex_colour.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

def _contrast(a, b):
    hi, lo = sorted([_lum(a), _lum(b)], reverse=True)
    return (hi + 0.05) / (lo + 0.05)

def test_palette_contrast_light_and_dark():
    """WCAG 2.2 AA: text 4.5:1, chart marks / borders / focus ring 3:1, in both modes (DESIGN.md)."""
    from utils.config import COLOURS, DARK_COLOURS, SURFACE
    for palette, card, page in ((COLOURS, SURFACE["light"], "#ffffff"), (DARK_COLOURS, SURFACE["dark"], "#0f1a1d")):
        for key in ("text", "text_secondary", "brand", "brand_dark", "warning"):
            assert _contrast(palette[key], card) >= 4.5 and _contrast(palette[key], page) >= 4.5, key
        for key in ("Defensive", "Cyclical", "Cash", "positive", "negative", "neutral", "axis", "brand"):
            assert _contrast(palette[key], card) >= 3.0, key
        assert _contrast(palette["on_brand"], palette["brand"]) >= 4.5        # text on a teal button

def test_bar_label_colours_are_readable():
    """Each bar-segment label keeps 4.5:1 against its own segment colour (utils/charts.label_colour)."""
    from utils.config import COLOURS, DARK_COLOURS
    light = {"Defensive": "#ffffff", "Cyclical": "#0f1a1d", "Cash": "#0f1a1d"}
    for style, text in light.items():
        assert _contrast(text, COLOURS[style]) >= 4.5, style
        assert _contrast("#0f1a1d", DARK_COLOURS[style]) >= 4.5, style

def test_gain_and_loss_are_not_red_and_green():
    from utils.config import COLOURS, DARK_COLOURS
    for palette in (COLOURS, DARK_COLOURS):
        assert palette["positive"] != palette["negative"]
        assert palette["negative"].lower() not in ("#ec4647", "#f06566")       # the old reds

def test_no_emoji_left_in_the_app_code():
    """Icons are Streamlit Material icons now (:material/name:). Text marks like ✓ ★ ▲ ▼ are allowed."""
    import re
    root = Path(__file__).resolve().parent.parent
    emoji = re.compile("[\U0001F300-\U0001FAFF\uFE0F\u2705\u2B50]")
    files = [root / "app.py", *root.glob("views/*.py"), *root.glob("utils/*.py")]
    found = [f"{f.name}:{n}" for f in files for n, line in enumerate(f.read_text().splitlines(), 1) if emoji.search(line)]
    assert not found, found


def test_home_photo_cards_contrast_both_modes():
    """v1.8 Home colours: text 4.5:1 on the card, button text 4.5:1 on the action colour, link/button 3:1."""
    from utils.config import COLOURS, DARK_COLOURS, SURFACE
    for palette, card in ((COLOURS, SURFACE["light"]), (DARK_COLOURS, SURFACE["dark"])):
        for key in ("ink", "muted", "eyebrow", "action"):
            assert _contrast(palette[key], card) >= 4.5, key
        assert _contrast(palette["on_action"], palette["action"]) >= 4.5

def test_home_cards_have_photos_alt_text_and_pages():
    from utils.education import HOME_CARDS
    from utils.photos import IMAGES_DIR, photo_data_uri
    root = Path(__file__).resolve().parent.parent
    assert [c["key"] for c in HOME_CARDS] == ["profile", "sentiment", "ask"]
    for c in HOME_CARDS:
        assert (IMAGES_DIR / c["image"]).exists(), c["image"]
        assert len(c["alt"]) > 20 and (root / c["page"]).exists()
        uri = photo_data_uri(c["image"])
        assert uri.startswith("data:image/jpeg;base64,") and len(uri) < 400_000     # shrunk, not 1.7 MB
        assert (IMAGES_DIR / c["image"]).stat().st_size < 2_000_000

def test_missing_photo_does_not_crash():
    from utils.photos import photo_data_uri
    assert photo_data_uri("no_such_file.png") is None


def test_preload_slot_runs_a_job_once_and_retries_failures():
    import threading, time
    from utils import preload
    calls = []
    def slow(arg):
        calls.append(arg); time.sleep(0.2); return arg * 2
    slot = preload._Slot(slow, ttl=60)
    results = []
    threads = [threading.Thread(target=lambda: results.append(slot.get(2))) for _ in range(3)]
    [t.start() for t in threads]; [t.join() for t in threads]
    assert results == [4, 4, 4] and calls == [2]              # three askers, one job
    assert slot.get(2) == 4 and calls == [2]                  # still fresh
    slot.clear(); slot.get(2); assert calls == [2, 2]         # cleared -> runs again
    attempts = []
    def flaky(arg):
        attempts.append(1)
        if len(attempts) == 1:
            raise ValueError("network down")
        return "ok"
    bad = preload._Slot(flaky, ttl=60)
    try:
        bad.get("x"); assert False
    except ValueError:
        pass
    assert bad.get("x") == "ok"                               # the failed job was forgotten

def test_preload_warm_never_raises_and_does_not_double_start(monkeypatch):
    import time
    from utils import preload
    def boom(arg): raise RuntimeError("offline")
    monkeypatch.setattr(preload, "_quotes", preload._Slot(boom, 60))
    monkeypatch.setattr(preload, "_prices", preload._Slot(boom, 60))
    monkeypatch.setattr(preload, "_news", preload._Slot(boom, 60))
    monkeypatch.setattr(preload, "_warm_thread", None)
    assert preload.warm("k") is True
    preload._warm_thread.join(5)
    assert not preload._warm_thread.is_alive()                # failed quietly


def test_us_news_filter_keeps_only_us_relevant_headlines():
    import pandas as pd
    from utils.news import keep_us_relevant
    df = pd.DataFrame({"headline": list("abcdefgh"), "us": [True] * 6 + [False] * 2})
    kept, dropped = keep_us_relevant(df)
    assert list(kept["headline"]) == list("abcdef") and dropped == 2
    few = pd.DataFrame({"headline": list("abcd"), "us": [True, False, False, False]})   # too few left: keep all
    assert len(keep_us_relevant(few)[0]) == 4 and keep_us_relevant(few)[1] == 0
    assert keep_us_relevant(pd.DataFrame({"headline": ["a"]}))[1] == 0                  # no "us" column (word count)

def test_ai_us_flag_is_read_and_defaults_to_true():
    with mock.patch.object(llm, "ask_gemini", return_value=(json.dumps([
            {"id": 0, "sentiment": 0.2, "sector": "Energy", "us_relevant": False},
            {"id": 1, "sentiment": 0.1, "sector": "Energy"}]), None)):
        out, err = llm.score_headlines(["Sri Lanka port deal", "Oil rises"])
    assert out[0]["us"] is False and out[1]["us"] is True

def test_market_note_says_us():
    from utils.config import MARKET_NOTE
    assert "US stock market" in MARKET_NOTE and "US dollars" in MARKET_NOTE

def test_sidebar_and_card_colours_pass_contrast():
    """Streamlit's sidebar uses secondaryBackgroundColor (#f1f5f9 light, #18272b dark); text must stay 4.5:1 there."""
    from utils.config import COLOURS, DARK_COLOURS
    for palette, side in ((COLOURS, "#f1f5f9"), (DARK_COLOURS, "#18272b")):
        for key in ("text", "text_secondary", "brand"):
            assert _contrast(palette[key], side) >= 4.5, key


def test_preload_does_not_keep_a_failed_ai_answer():
    from utils import preload
    answers = [(None, "ServerError"), ([{"id": 0}], None)]
    slot = preload._Slot(lambda arg: answers.pop(0), ttl=60, usable=lambda r: r[0] is not None)
    assert slot.get("h")[0] is None
    assert slot.get("h")[0] == [{"id": 0}]          # asked again, because the first answer was a failure
    assert slot.get("h")[0] == [{"id": 0}] and not answers   # the good answer is kept


# ---------------------------------------------------------------------------------------------
# v1.11: 10 of 40 headlines on Market Sentiment, 5 newest reviews on the Reviews page
# ---------------------------------------------------------------------------------------------
def _headlines(n=40, majors=()):
    import pandas as pd
    times = pd.date_range("2026-12-18 12:00", periods=n, freq="-30min", tz="UTC")      # item 0 is the newest
    return pd.DataFrame({"datetime": times, "headline": [f"Headline {i}" for i in range(n)],
                         "source": ["Minor Blog" if i not in majors else "Reuters" for i in range(n)],
                         "sentiment": 0.0, "sector": "General", "label": "Neutral", "url": ""})

def test_forty_headlines_are_all_scored_but_ten_are_shown():
    from utils.news import select_display_headlines
    heads = [f"Headline {i}" for i in range(40)]
    fake = json.dumps([{"id": i, "sentiment": 0.1, "sector": "Energy", "us_relevant": True} for i in range(40)])
    with mock.patch.object(llm, "ask_gemini", return_value=(fake, None)):
        scores, err = llm.score_headlines(heads)
    assert err is None and len(scores) == 40                      # the AI call still covers all 40
    assert len(select_display_headlines(_headlines(40))) == 10    # only 10 are listed

def test_major_sources_come_first_newest_first_and_the_rest_are_most_recent():
    from utils.config import MAJOR_SOURCES
    from utils.news import select_display_headlines
    assert MAJOR_SOURCES == ["Reuters", "CNBC", "Bloomberg", "Financial Times", "Wall Street Journal", "Associated Press"]
    shown = select_display_headlines(_headlines(40, majors={30, 35, 20}))
    assert list(shown["headline"][:3]) == ["Headline 20", "Headline 30", "Headline 35"]   # majors, newest first
    assert list(shown["headline"][3:]) == [f"Headline {i}" for i in range(7)]              # then the most recent others
    assert len(shown) == 10
    df = _headlines(5); df.loc[0, "source"] = "The Wall Street Journal"; df.loc[1, "source"] = "bloomberg news"
    assert set(select_display_headlines(df, n=2)["headline"]) == {"Headline 0", "Headline 1"}   # name match is loose

def test_no_duplicate_headlines_and_fewer_than_ten_shows_all():
    from utils.news import select_display_headlines
    df = _headlines(14, majors={3})
    df.loc[5, "headline"] = df.loc[3, "headline"]                 # the same headline twice
    shown = select_display_headlines(df)
    assert shown["headline"].is_unique and len(shown) == 10
    assert len(select_display_headlines(_headlines(6))) == 6 and len(select_display_headlines(_headlines(0))) == 0

def test_us_filter_still_runs_before_the_selection():
    from utils.news import keep_us_relevant, select_display_headlines
    df = _headlines(40); df["us"] = [i % 4 != 0 for i in range(40)]      # 10 non-US headlines
    kept, dropped = keep_us_relevant(df)
    shown = select_display_headlines(kept)
    assert dropped == 10 and len(kept) == 30 and len(shown) == 10
    assert shown["headline"].isin(kept["headline"]).all()               # nothing the filter dropped is shown

def _review(nick, saved_at=None, time=None):
    r = {"nickname": nick, "role": "Tester", "page": "Home", "stars": 4, "liked": "ok", "improve": ""}
    if saved_at: r["saved_at"] = saved_at
    r["time"] = time or (saved_at and datetime.fromisoformat(saved_at).strftime("%d %b %Y %H:%M")) or ""
    return r

def test_reviews_sorted_newest_first_and_only_five_by_default():
    from utils.reviews import newest_first, split_recent
    items = [_review(f"R{i}", f"2026-12-1{i}T10:00:00") for i in range(8)]       # R7 newest
    items.append(_review("Old", time="31 Oct 2026 09:00"))                       # old data/reviews.json style
    assert [r["nickname"] for r in newest_first(items)][:3] == ["R7", "R6", "R5"]
    assert newest_first(items)[-1]["nickname"] == "Old"
    recent, older = split_recent(items)
    assert [r["nickname"] for r in recent] == ["R7", "R6", "R5", "R4", "R3"] and len(older) == 4
    assert split_recent(items[:3]) == (newest_first(items[:3]), [])               # 3 reviews: nothing in the expander

def test_old_reviews_json_is_still_read_and_sorted(tmp_path, monkeypatch):
    from utils import reviews
    monkeypatch.setattr(reviews, "REVIEWS_DIR", tmp_path / "reviews")
    monkeypatch.setattr(reviews, "REVIEWS_FILE", tmp_path / "old.json")
    (tmp_path / "old.json").write_text(json.dumps([_review("Dec16", time="16 Dec 2026 10:00"),
                                                   _review("Nov30", time="30 Nov 2026 10:00")]))
    reviews.save_review("New", "Classmate", "Home", 5, "Nice", "")
    loaded = reviews.load_reviews()
    assert [r["nickname"] for r in reviews.newest_first(loaded)] == ["New", "Dec16", "Nov30"]   # Nov after Dec was the old string-sort bug
    (tmp_path / "reviews" / "broken.json").write_text("{not json")
    assert len(reviews.load_reviews()) == 3                                                       # damaged file skipped as before

def test_reviews_page_shows_five_and_the_rest_in_a_closed_expander():
    from streamlit.testing.v1 import AppTest
    items = [_review(f"Person{i}", f"2026-12-{10 + i:02d}T10:00:00") for i in range(8)]     # Person7 newest
    with mock.patch("utils.reviews.load_reviews", return_value=items):
        at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "views" / "reviews.py"),
                               default_timeout=30).run()
    assert not at.exception
    box = next(e for e in at.expander if e.label.startswith("Show all reviews"))
    assert box.label == "Show all reviews (8)" and not box.proto.expanded
    inside = " ".join(m.value for m in box.markdown)
    outside = " ".join(m.value for m in at.markdown)
    assert all(f"Person{i}" in inside for i in (0, 1, 2)) and not any(f"Person{i}" in inside for i in (3, 4, 5, 6, 7))
    assert all(f"Person{i}" in outside for i in (3, 4, 5, 6, 7))


def test_gemini_busy_errors_are_retried_but_key_errors_are_not(monkeypatch):
    """Google's 503 'high demand' passes within seconds, so we retry; a bad key must fail at once."""
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(llm, "RETRY_WAITS", (0, 0))
    calls = []
    def make(errors):
        class FakeModels:
            def generate_content(self, model, contents, config):
                calls.append(1)
                if errors and len(calls) <= errors[0]:
                    raise RuntimeError(errors[1])
                return mock.Mock(text="fine")
        return mock.Mock(models=FakeModels())
    busy = "503 UNAVAILABLE. This model is currently experiencing high demand."
    with mock.patch("google.genai.Client", return_value=make((2, busy))):
        assert llm.ask_gemini("s", "hi") == ("fine", None) and len(calls) == 3        # two busy answers, then success
    calls.clear()
    with mock.patch("google.genai.Client", return_value=make((9, busy))):
        text, err = llm.ask_gemini("s", "hi")
    assert text is None and "busy" in err and len(calls) == 3                          # gives up after 3 tries, friendly message
    calls.clear()
    with mock.patch("google.genai.Client", return_value=make((9, "403 PERMISSION_DENIED API key not valid"))):
        text, err = llm.ask_gemini("s", "hi")
    assert text is None and "rejected the API key" in err and len(calls) == 1          # no retry for a bad key

def test_developer_updates_latest_five_and_the_rest():
    from utils.reviews import UPDATES, split_updates
    latest, earlier = split_updates()
    assert latest == UPDATES[:5] and earlier == UPDATES[5:] and len(latest) + len(earlier) == len(UPDATES)
    assert split_updates(UPDATES[:3]) == (UPDATES[:3], [])                                     # 3 updates: no expander

def test_updates_page_shows_five_and_the_rest_in_a_closed_expander():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "views" / "reviews.py"), default_timeout=30).run()
    assert not at.exception
    from utils.reviews import UPDATES
    box = next(e for e in at.expander if e.label.startswith("Show all updates"))
    assert box.label == f"Show all updates ({len(UPDATES)})" and not box.proto.expanded
    inside = " ".join(m.value for m in box.markdown); outside = " ".join(m.value for m in at.markdown)
    assert f"v{UPDATES[-1]['version']} " in inside and f"v{UPDATES[0]['version']} " in outside
    assert f"v{UPDATES[0]['version']} " not in inside


# ---------------------------------------------------------------------------------------------
# v1.13: Learn page photo cards, examples and quizzes
# ---------------------------------------------------------------------------------------------
def test_learn_topics_have_photo_alt_hook_source_and_a_three_question_quiz():
    from utils.education import LEARN_BANNER, QUIZ_IMAGE, TOPICS
    from utils.photos import IMAGES_DIR
    assert len(TOPICS) == 11 and len({t["slug"] for t in TOPICS}) == 11
    for t in TOPICS:
        assert (IMAGES_DIR / t["image"]).exists(), t["image"]                      # the generated photo is in assets/images/learn/
        assert (IMAGES_DIR / t["image"]).stat().st_size < 2_000_000
        assert len(t["alt"]) > 25 and 10 < len(t["hook"]) < 100 and t["source_line"].startswith("Source")
        assert len(t["quiz"]) == 3
        for q in t["quiz"]:
            assert 3 <= len(q["options"]) <= 4 and len(set(q["options"])) == len(q["options"]) and len(q["why"]) > 15
    for extra in (LEARN_BANNER, QUIZ_IMAGE):
        assert (IMAGES_DIR / extra["image"]).exists() and len(extra["alt"]) > 25

def test_quiz_options_are_shuffled_the_same_way_every_time_and_marking_works():
    from utils.education import TOPICS
    from utils.learn_activities import quiz_options, score_quiz
    t = TOPICS[3]
    q = t["quiz"][0]
    shown = quiz_options(t["slug"], 0, q)
    assert sorted(shown) == sorted(q["options"]) and shown == quiz_options(t["slug"], 0, q)   # same options, stable order
    first_positions = {quiz_options(x["slug"], n, qq).index(qq["options"][0]) for x in TOPICS for n, qq in enumerate(x["quiz"])}
    assert len(first_positions) > 1                                                           # the right answer is not always first
    right = [q["options"][0] for q in t["quiz"]]
    assert score_quiz(t["quiz"], right)["score"] == 3
    assert score_quiz(t["quiz"], [right[0], "wrong", None])["score"] == 1

def test_learn_example_maths():
    from utils.learn_activities import (cash_after_inflation, diversification_point, drift_example, score_flags,
                                        sector_facts)
    curve = pd.DataFrame({"Number of sectors": [1, 2, 3], "Average yearly volatility": [0.20, 0.15, 0.12]})
    p = diversification_point(curve, 3)
    assert p["risk"] == 0.12 and abs(p["fall"] - 0.4) < 1e-9 and diversification_point(curve, 99)["n"] == 3
    c = cash_after_inflation(10_000, 0.01, 0.03, 10)
    assert c["real"] < c["nominal"] and abs(c["nominal"] - 10_000 * 1.01 ** 10) < 1e-6 and c["lost"] > 0
    assert abs(cash_after_inflation(10_000, 0.03, 0.03, 5)["real"] - 10_000) < 1e-6            # interest = inflation: no change
    d = drift_example(10_000, 0.6, 0.20, 0.0)
    assert abs(d["shares"] - 7_200) < 1e-9 and abs(d["shares_pct_now"] - 7_200 / 11_200) < 1e-9
    assert abs(d["shares"] - d["move_to_cash"] - 0.6 * d["total"]) < 1e-6 and d["move_to_cash"] > 0   # moving it restores 60%
    assert drift_example(10_000, 0.6, -0.2, 0.0)["move_to_cash"] < 0                           # shares fell: move cash to shares
    r = score_flags([0, 1, 3], [0, 1, 2])
    assert r["found"] == [0, 1] and r["missed"] == [2] and r["extra"] == [3] and not r["perfect"]
    assert score_flags([], [])["perfect"]
    table = pd.DataFrame({"Sector": ["A", "B"], "Style": ["Defensive", "Cyclical"],
                          "Yearly volatility": [0.1, 0.2], "Average yearly return": [0.05, 0.08]})
    assert sector_facts(table, "B")["most_volatile"] and not sector_facts(table, "A")["most_volatile"]

def test_scam_practice_offers_are_consistent():
    from utils.education import SCAM_FLAGS, SCAM_OFFERS
    assert len(SCAM_OFFERS) == 3 and any(o["flags"] == [] for o in SCAM_OFFERS)                # one honest offer in the set
    assert all(set(o["flags"]) <= set(range(len(SCAM_FLAGS))) and len(o["why"]) > 20 for o in SCAM_OFFERS)

def test_learn_page_open_a_topic_take_the_quiz_and_see_progress():
    from streamlit.testing.v1 import AppTest
    from utils.education import TOPICS
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=90).run()
    at.switch_page("views/learn.py").run()
    assert not at.exception and len([b for b in at.button if (b.key or "").startswith("learn_go_")]) == 11
    next(b for b in at.button if b.key == "learn_go_time-horizon").click().run()               # open a topic
    assert at.session_state.learn_topic == "time-horizon" and "time-horizon" in at.session_state.learn_read
    assert len(at.radio) == 3
    topic = next(t for t in TOPICS if t["slug"] == "time-horizon")
    for radio, q in zip(at.radio, topic["quiz"]):
        radio.set_value(q["options"][0])                                                       # the correct answer
    next(b for b in at.button if b.label == "Check my answers").click().run()
    assert at.session_state.learn_scores["time-horizon"]["score"] == 3 and not at.exception
    next(b for b in at.button if b.key == "learn_back").click().run()                          # back to the grid
    assert at.session_state.learn_topic is None
    assert any("Quiz 3/3" in h.proto.body for h in at.get("html"))                                  # the card shows the result


# ---------------------------------------------------------------------------------------------
# v1.14: five goals, target only for house / education / retirement, SIP format
# ---------------------------------------------------------------------------------------------
from utils import profile_options as po

def test_the_five_goals_and_which_have_a_target():
    assert po.GOALS == ["Building general savings", "House or rent deposit", "Further education", "Retirement", "Not sure yet"]
    assert "Travel or a big purchase" not in po.GOALS
    for goal in po.GOALS:
        f = po.goal_fields(goal, 500, False, target=9000, year=2035)
        has = goal in ("House or rent deposit", "Further education", "Retirement")
        assert ("target_amount" in f and "target_year" in f) == has, goal      # target fields only where chosen
        assert f["goal"] == goal and f["start_amount"] == 500.0 and f["sip"] == "No"
    assert not po.goal_has_target("Building general savings") and not po.goal_has_target("Not sure yet")

def test_sip_no_skips_frequency_and_amount_and_yes_stores_them():
    no = po.goal_fields("Retirement", 0, False, "Annual", 300, 20000, 2040)       # frequency/amount given but SIP is No
    assert no["sip"] == "No" and "sip_frequency" not in no and "sip_amount" not in no
    assert po.monthly_equivalent(no) == 0
    yes = po.goal_fields("Retirement", 0, True, "Annual", 1200, 20000, 2040)
    assert yes["sip"] == "Yes" and yes["sip_frequency"] == "Annual" and yes["sip_amount"] == 1200.0
    assert po.monthly_equivalent(yes) == 100                                       # an annual amount is spread over 12 months
    assert po.monthly_equivalent(po.goal_fields("Not sure yet", 0, True, "Monthly", 75)) == 75

def test_target_rule_only_applies_where_a_target_exists():
    assert po.goal_error("Retirement", 5000, 4000) is not None
    assert po.goal_error("Retirement", 1000, 4000) is None
    assert po.goal_error("Building general savings", 5000, None) is None           # no target: nothing to compare
    assert po.goal_error("Not sure yet", 5000, 100) is None

def test_old_profile_with_monthly_still_loads():
    old = {"name": "A", "goal": "Retirement", "target_amount": 15000.0, "target_year": 2032,
           "start_amount": 2000.0, "monthly": 150.0}
    assert po.profile_has_target(old) and po.sip_settings(old) == {"sip": True, "frequency": "Monthly", "amount": 150.0}
    assert po.monthly_equivalent(old) == 150 and po.top_up_default(old) == 150
    assert po.sip_settings({"goal": "Retirement", "monthly": 0})["sip"] is False
    assert po.current_goal({"goal": "Travel or a big purchase"}) == "Not sure yet"  # the removed goal still maps somewhere
    facts = llm.build_portfolio_facts(old, HIGHEST, score_answers(HIGHEST), "Balanced", build_portfolio(3, R),
                                      performance_stats(backtest(build_portfolio(3, R), R)))
    assert facts["target_amount"] == "€15,000" and facts["regular_plan"] == "€150 monthly"

def test_changing_goal_drops_the_old_target_and_sip():
    p = po.merge_goal({"name": "A", "age": 30}, po.goal_fields("Retirement", 100, True, "Monthly", 50, 9000, 2040))
    assert p["target_amount"] == 9000.0 and p["name"] == "A"
    q = po.merge_goal(p, po.goal_fields("Building general savings", 100, False))
    assert "target_amount" not in q and "sip_amount" not in q and q["name"] == "A" and not po.profile_has_target(q)
    facts = llm.build_portfolio_facts(q, HIGHEST, score_answers(HIGHEST), "Balanced", build_portfolio(3, R),
                                      performance_stats(backtest(build_portfolio(3, R), R)))
    assert "target_amount" not in facts and "no target" in facts["target"]

def _profile_app_at_goal_step(goal=None):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=90).run()
    at.switch_page("views/profile.py").run()
    at.text_input(key="p_name").set_value("Sam"); next(b for b in at.button if b.label == "Next →").click().run()
    if goal:
        at.selectbox(key="p_goal").set_value(goal).run()
    return at

def test_profile_card_questions_for_every_goal():
    for goal in po.GOALS:
        at = _profile_app_at_goal_step(goal)
        assert not at.exception, goal
        keys = {w.key for w in at.number_input} | {w.key for w in at.radio}
        assert {"p_start", "p_sip"} <= keys, goal                                   # same questions for every goal
        assert (("p_target" in keys) and ("p_year" in keys)) == po.goal_has_target(goal), goal
        assert at.radio(key="p_sip").value == "Yes"                                 # a new profile starts with SIP Yes
        assert "p_freq" in keys and "p_sipamt" in keys                              # SIP Yes asks how often and how much
        at.radio(key="p_sip").set_value("No").run()
        keys = {w.key for w in at.number_input} | {w.key for w in at.radio}
        assert "p_freq" not in keys and "p_sipamt" not in keys                      # SIP No skips frequency and amount

def test_profile_card_saves_sip_and_rejects_low_target_only_where_a_target_exists():
    at = _profile_app_at_goal_step("Retirement")
    at.number_input(key="p_target").set_value(500); at.number_input(key="p_start").set_value(1000).run()
    next(b for b in at.button if b.label.startswith("Next: the questions")).click().run()
    assert at.session_state.step == 1 and "bigger" in at.error[0].value                # blocked: target <= start
    at.number_input(key="p_target").set_value(8000); at.radio(key="p_freq").set_value("Annual")
    at.number_input(key="p_sipamt").set_value(1200).run()
    next(b for b in at.button if b.label.startswith("Next: the questions")).click().run()
    p = at.session_state.profile
    assert at.session_state.step == 2 and p["sip_frequency"] == "Annual" and p["sip_amount"] == 1200.0 and p["target_amount"] == 8000.0
    at = _profile_app_at_goal_step("Not sure yet")
    at.number_input(key="p_start").set_value(5000).run()                               # high start, but no target: allowed
    next(b for b in at.button if b.label.startswith("Next: the questions")).click().run()
    p = at.session_state.profile
    assert at.session_state.step == 2 and "target_amount" not in p and p["goal"] == "Not sure yet"

def test_planner_is_skipped_with_a_note_when_there_is_no_target():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120)
    at.session_state["profile"] = {"name": "Sam", "age": 30, "gender": "Prefer not to say", "occupation": "Student",
                                   **po.goal_fields("Building general savings", 1000, True, "Monthly", 100)}
    at.session_state["result"] = score_answers(HIGHEST)
    at.run(); at.switch_page("views/portfolio.py").run()
    assert not at.exception
    assert any("no target amount" in i.value for i in at.info)
    assert not [n for n in at.number_input if n.key == "plan_target"]
    at.session_state["profile"] = {**at.session_state["profile"], **po.goal_fields("Retirement", 1000, True, "Monthly", 100, 20000, date.today().year + 10)}
    at.run()
    assert not at.exception and [n for n in at.number_input if n.key == "plan_target"]   # a target goal runs the planner

def test_my_profile_editor_shows_the_profile_after_the_profile_card_saves():
    at = _profile_app_at_goal_step("Retirement")                                   # editor was drawn earlier with another goal
    next(b for b in at.button if b.label.startswith("Next: the questions")).click().run()
    assert at.session_state.profile["goal"] == "Retirement"
    assert at.selectbox(key=f"pe{at.session_state.profile_rev}_goal").value == "Retirement"                       # not the stale first value
    assert at.number_input(key=f"pe{at.session_state.profile_rev}_target").value == 10000


# ---------------------------------------------------------------------------------------------
# v2 M1: stock data layer (all offline: downloads are replaced by small hand-made data)
# ---------------------------------------------------------------------------------------------
from utils import stockdata as sd
from utils.portfolio import DataUnavailable

def _months(n, start="2020-01-01"):
    return pd.date_range(start, periods=n, freq="MS")

def test_beta_matches_a_hand_built_example():
    idx = _months(70)
    market = pd.Series(np.sin(np.arange(70)) * 0.04, index=idx)
    stock = 1.5 * market + 0.01                                    # exactly 1.5 times the market, plus a constant
    assert abs(sd.beta(stock, market) - 1.5) < 1e-9
    assert abs(sd.beta(-0.5 * market, market) + 0.5) < 1e-9        # a stock moving the other way has negative beta
    # only the LAST 60 months count: change the first 10 months completely and nothing moves
    changed = stock.copy(); changed.iloc[:10] = 9.9
    assert abs(sd.beta(changed, market) - 1.5) < 1e-9
    # a tiny hand calculation: market [1,-1,1,-1] %, stock [2,-2,2,-2] % -> beta 2
    small_m = pd.Series([0.01, -0.01, 0.01, -0.01], index=_months(4)); small_s = small_m * 2
    assert abs(sd.beta(small_s, small_m, min_months=4) - 2.0) < 1e-9

def test_beta_is_not_available_with_too_little_history_or_a_flat_market():
    idx = _months(20)
    m = pd.Series(np.linspace(-0.02, 0.02, 20), index=idx)
    assert sd.beta(m * 2, m) is None                               # 20 months < 24
    assert sd.beta(m * 2, m * 0) is None                           # market never moved
    assert sd.beta(pd.Series(dtype=float), pd.Series(dtype=float)) is None
    r = pd.DataFrame({"^GSPC": np.sin(np.arange(40)) * 0.03}, index=_months(40)); r["AAA"] = r["^GSPC"] * 2
    assert abs(sd.betas(r)["AAA"] - 2) < 1e-9 and "^GSPC" not in sd.betas(r)

def test_sofr_is_converted_to_a_monthly_rate_and_lined_up_with_returns():
    assert abs(sd.annual_to_monthly(4.0) - (1.04 ** (1 / 12) - 1)) < 1e-12 and abs(sd.annual_to_monthly(0)) < 1e-12
    days = pd.to_datetime(["2026-01-05", "2026-01-06", "2026-02-02"])
    daily = pd.Series([4.0, 6.0, 3.0], index=days)                 # January average 5%, February 3%
    m = sd.sofr_monthly(daily)
    assert list(m.index) == [pd.Timestamp("2026-01-01"), pd.Timestamp("2026-02-01")]
    assert abs(m.iloc[0] - (1.05 ** (1 / 12) - 1)) < 1e-12 and abs(m.iloc[1] - (1.03 ** (1 / 12) - 1)) < 1e-12
    aligned = sd.align_rf(pd.DatetimeIndex(["2026-02-01", "2026-03-01"]), m)
    assert abs(aligned.iloc[0] - m.iloc[1]) < 1e-15 and abs(aligned.iloc[1] - m.iloc[1]) < 1e-15   # a month with no SOFR yet uses the last one

def test_sofr_uses_the_saved_copy_when_the_download_fails(tmp_path):
    cache = tmp_path / "sofr.csv"
    good = pd.Series([4.1, 4.2], index=pd.to_datetime(["2026-12-01", "2026-12-02"]), name="SOFR")
    series, note = sd.load_sofr(cache=cache, fetcher=lambda: good, sleep=lambda s: None)
    assert "live" in note and cache.exists()
    def broken(): raise ConnectionError("offline")
    series, note = sd.load_sofr(cache=cache, fetcher=broken, sleep=lambda s: None)
    assert list(series.round(2)) == [4.1, 4.2] and "saved SOFR" in note and "failed" in note       # says so
    with pytest.raises(DataUnavailable):
        sd.load_sofr(cache=tmp_path / "none.csv", fetcher=broken, sleep=lambda s: None)

def test_retries_back_off_then_give_up():
    waits, calls = [], []
    def flaky():
        calls.append(1)
        if len(calls) < 3: raise RuntimeError("busy")
        return "ok"
    assert sd.with_retries(flaky, waits=(2, 5, 10), sleep=waits.append) == "ok" and waits == [2, 5]
    waits.clear()
    with pytest.raises(RuntimeError):
        sd.with_retries(lambda: (_ for _ in ()).throw(RuntimeError("down")), waits=(1, 2), sleep=waits.append)
    assert waits == [1, 2]

def test_missing_pe_shows_not_available_and_is_never_guessed(tmp_path):
    assert sd.format_metric(None, "pe") == "not available" and sd.format_metric(float("nan"), "pe") == "not available"
    assert sd.format_metric(23.456, "pe") == "23.5" and sd.format_metric(0.1234, "pct") == "12.3%"
    class FakeTicker:                                              # Yahoo has no P/E for this company, and a negative one for another
        def __init__(self, t): self.info = {"debtToEquity": 80.0, "returnOnEquity": 0.2} if t == "LOSS" else {"trailingPE": -5}
    with mock.patch("yfinance.Ticker", FakeTicker):
        a, b = sd.fetch_fundamentals("LOSS"), sd.fetch_fundamentals("NEG")
    assert a["pe"] is None and a["debt_to_equity"] == 80.0 and b["pe"] is None     # a negative P/E is not shown either
    table, note = sd.load_fundamentals(["LOSS"], cache=tmp_path / "f.csv", fetcher=lambda t: a, pause=0, sleep=lambda s: None)
    assert pd.isna(table.loc["LOSS", "pe"]) and sd.format_metric(table.loc["LOSS", "pe"], "pe") == "not available"

def test_fundamentals_and_prices_use_the_saved_copy_offline(tmp_path):
    day = date(2026, 12, 1)
    calls = []
    def fetch(t): calls.append(t); return {"pe": 20.0, "debt_to_equity": 50.0, "roe": 0.1}
    cache = tmp_path / "f.csv"
    sd.load_fundamentals(["AAA"], cache=cache, fetcher=fetch, today=day, pause=0, sleep=lambda s: None)
    sd.load_fundamentals(["AAA"], cache=cache, fetcher=fetch, today=date(2026, 12, 4), pause=0, sleep=lambda s: None)
    assert calls == ["AAA"]                                         # fresh enough: not fetched again
    def offline(t): raise ConnectionError("offline")
    table, note = sd.load_fundamentals(["AAA", "BBB"], cache=cache, fetcher=offline, today=date(2026, 12, 20), pause=0, sleep=lambda s: None)
    assert table.loc["AAA", "pe"] == 20.0 and pd.isna(table.loc["BBB", "pe"]) and "saved values used" in note
    # prices
    idx = _months(30)
    frame = pd.DataFrame({"^GSPC": np.arange(30) + 100.0, "AAA": np.arange(30) + 50.0}, index=idx)
    pc = tmp_path / "p.csv"
    px, note = sd.load_stock_prices(["AAA"], cache=pc, downloader=lambda t: frame, sleep=lambda s: None)
    assert "live" in note and list(px.columns) == ["^GSPC", "AAA"]
    def no_net(t): raise ConnectionError("offline")
    px, note = sd.load_stock_prices(["AAA"], cache=pc, downloader=no_net, sleep=lambda s: None)
    assert len(px) == 30 and "saved copy" in note and "failed" in note
    with pytest.raises(DataUnavailable):
        sd.load_stock_prices(["ZZZ"], cache=pc, downloader=no_net, sleep=lambda s: None)       # nothing saved for this stock
    with pytest.raises(DataUnavailable):
        sd.load_stock_prices(["AAA"], cache=tmp_path / "none.csv", downloader=no_net, sleep=lambda s: None)


# ---------------------------------------------------------------------------------------------
# v2 M2: banned words and the dynamic flow on the page
# ---------------------------------------------------------------------------------------------
import re
BANNED_WORDS = re.compile(r"\b(buy|buys|buying|sell|sells|selling|recommend\w*|should|guarantee\w*)\b", re.I)

NEGATED_DISCLAIMER = re.compile(r"\b(not|no|never|isn't|aren't|nor)\s+(a\s+|an\s+)?recommend\w*", re.I)

def banned_hits(texts):
    """
    Every banned word found in the strings (educational framing: no buy, sell, recommend, should wording).
    The only thing allowed is a disclaimer that denies it ("not a recommendation", "are not recommendations").
    """
    return [(t[:60], m.group(0)) for t in texts for m in BANNED_WORDS.finditer(NEGATED_DISCLAIMER.sub("", t))]

def test_banned_word_scan_finds_words_and_the_questions_are_clean():
    assert banned_hits(["You should buy this", "We recommend it", "Sell now"])        # the scan itself works
    assert not banned_hits(["These are not recommendations", "this is not a recommendation"])    # only a denial is allowed
    assert banned_hits(["A strong recommendation"])
    assert not banned_hits(["Leave it and wait", "Keep to my plan"])
    from utils.questionnaire import EXPLANATIONS, INTRO_TEXT
    texts = [INTRO_TEXT]
    for q in ALL_QUESTIONS:
        texts += [q["text"], q.get("help", ""), *[label for label, _ in q["options"]]]
    for e in EXPLANATIONS.values():
        texts += [e["why"], *e["options"].keys(), *e["options"].values()]
    for path_answers in (LOWEST, HIGHEST):
        texts += score_answers(path_answers, None, 2026)["reasons"]
    r = score_answers(fill(None, lambda q: "1–3 years" if q["id"] == "horizon" else HIGH(q)), None, 2026)
    texts += r["reasons"]
    assert banned_hits(texts) == []

def test_profile_page_shows_only_the_questions_on_the_path():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=90).run()
    at.switch_page("views/profile.py").run()
    at.text_input(key="p_name").set_value("Sam"); next(b for b in at.button if b.label == "Next →").click().run()
    next(b for b in at.button if b.label.startswith("Next: the questions")).click().run()          # a goal with no target: the horizon is asked
    assert at.session_state.step == 2 and any(b.key == "opt_horizon_0" for b in at.button)
    next(b for b in at.button if b.key == "opt_horizon_0").click().run()                            # "Within 1 year"
    assert any(b.key and b.key.startswith("opt_loss_") for b in at.button) and not any((b.key or "").startswith("opt_experience") for b in at.button)
    next(b for b in at.button if b.key == "opt_loss_0").click().run()                               # would take it all out: income and savings next
    assert any((b.key or "").startswith("opt_income_savings_") for b in at.button)
    next(b for b in at.button if b.key == "opt_income_savings_0").click().run()
    assert any("Unlock my example portfolio" in b.label for b in at.button) and not at.exception
    next(b for b in at.button if "Unlock my example portfolio" in b.label).click().run()
    assert at.session_state.result["level"] == 1 and at.session_state.result["path"] == ["horizon", "loss", "income_savings"]


# ---------------------------------------------------------------------------------------------
# v2 M3: stock portfolio, three portfolios, weight editing (offline: a made-up stock universe)
# ---------------------------------------------------------------------------------------------
import ast
from utils import explain, stockportfolio as spf, stockscore as sscore
from utils.portfolio import PORTFOLIO_KINDS, group_betas, optimise_ratio, portfolio_ratio, ratio_stats, sector_weights

def fake_bundle(per_group=7, seed=0):
    """100 months of made-up returns for per_group stocks in each of the 9 groups (betas from 0.4 upwards)."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2018-07-01", periods=100, freq="MS")
    market = pd.Series(rng.normal(0.008, 0.04, 100), index=idx)
    rets, rows = {"^GSPC": market}, []
    for gid in GROUPS:
        for i in range(per_group):
            t = f"{gid}{i}"
            rets[t] = (0.4 + 0.25 * i) * market + rng.normal(0.002, 0.02, 100)
            rows.append({"ticker": t, "name": f"{gid} Company {i}", "group_id": gid})
    returns = pd.DataFrame(rets)
    prices = 100 * (1 + returns).cumprod()
    companies = pd.DataFrame(rows)
    tick = list(companies["ticker"])
    funda = pd.DataFrame({"pe": rng.uniform(8, 40, len(tick)), "debt_to_equity": rng.uniform(10, 200, len(tick)),
                          "roe": rng.uniform(0.02, 0.4, len(tick))}, index=tick)
    funda.loc["TECH0", ["pe", "roe"]] = np.nan                      # a stock with a missing P/E and ROE
    rf = pd.Series(0.003, index=idx)
    return sscore.build_bundle(companies, prices, rf, funda, R)

FAKE = fake_bundle()

@pytest.fixture(autouse=True)
def offline_stock_bundle():
    """The portfolio page asks for the stock bundle: give it the made-up one (no downloads in tests)."""
    import streamlit as st
    st.cache_resource.clear()
    with mock.patch("utils.preload.stocks", return_value=FAKE):
        yield
    st.cache_resource.clear()

def test_stock_score_uses_equal_weights_and_skips_missing_metrics():
    sc = FAKE["scored"]
    t = sc.loc["TECH0"]                                               # P/E, ROE (then D/E fallback) and sentiment: P/E missing
    assert "P/E" in t["missing"] and "Return on equity" not in t["missing"] and "News sentiment" not in t["missing"]   # news is not part of the score
    ranks = [t[f"rank_{m}"] for m in sscore.METRICS if pd.notna(t[f"rank_{m}"])]
    assert abs(t["score"] - np.mean(ranks)) < 1e-9 and t["n_metrics"] == len(ranks)             # plain average of the ranks that exist
    assert len(ranks) == 5 and len(sscore.METRICS) == 6              # 6 numbers - P/E
    assert sc["score"].between(0, 100).all() and sc["rank_in_group"].min() == 1

def test_beta_preference_follows_the_sector_style():
    sc = FAKE["scored"]
    hlth, tech = sc[sc["group_id"] == "HLTH"], sc[sc["group_id"] == "TECH"]
    assert GROUPS["HLTH"]["style"] == "Defensive" and GROUPS["TECH"]["style"] == "Cyclical"
    assert hlth["rank_beta"].corr(-hlth["beta"]) > 0.99               # Defensive: lower beta ranks better
    assert tech["rank_beta"].corr(tech["beta"]) > 0.99                # Cyclical: higher beta ranks better

def test_a_stock_with_under_three_years_of_prices_is_not_ranked_or_picked():
    b = fake_bundle()
    prices = b["prices"].copy(); prices.loc[prices.index[:-20], "HLTH3"] = np.nan                 # only 20 months of data
    rebuilt = sscore.build_bundle(pd.DataFrame({"ticker": [c for c in prices.columns if c != "^GSPC"],
                                                "name": "x", "group_id": [c[:-1] if c[:-1] in GROUPS else c[:4] for c in prices.columns if c != "^GSPC"]}),
                                  prices, b["rf_monthly"], pd.DataFrame(columns=["pe", "debt_to_equity", "roe"]), R)
    assert not rebuilt["scored"].loc["HLTH3", "eligible"] and "HLTH3" not in rebuilt["picks"]["HLTH"]
    assert all(len(v) == 2 for v in FAKE["picks"].values())            # DEFAULT: the 18-stock sample, 2 per sector group
    for gid, picks in FAKE["picks"].items():                          # best score first
        s = FAKE["scored"].loc[picks, "score"].tolist(); assert s == sorted(s, reverse=True)

def test_sharpe_and_treynor_with_sofr_on_a_hand_built_example():
    mu, sigma = np.array([0.01, 0.02]), np.diag([0.0004, 0.0016])
    w, rf = np.array([0.5, 0.5]), 0.002
    expected_sharpe = (0.015 - rf) * 12 / (np.sqrt(0.5 ** 2 * 0.0004 + 0.5 ** 2 * 0.0016) * np.sqrt(12))
    assert abs(portfolio_ratio(w, mu, sigma, 0.0, rf, "sharpe") - expected_sharpe) < 1e-9
    assert abs(portfolio_ratio(w, mu, sigma, 0.0, rf, "treynor", np.array([1.0, 2.0])) - (0.015 - rf) * 12 / 1.5) < 1e-9
    k = 0.8                                                           # 20% cash earning 0%: the shares part counts for 80%
    assert abs(portfolio_ratio(w, mu, sigma, 0.2, rf, "treynor", np.array([1.0, 2.0])) - (k * 0.015 - rf) * 12 / (k * 1.5)) < 1e-9
    m = pd.Series(np.sin(np.arange(60)) * 0.03, index=_months(60)); p = 2 * m + 0.002; r = pd.Series(0.001, index=m.index)
    s = ratio_stats(p, m, r)
    assert abs(s["Beta"] - 2.0) < 1e-9
    assert abs(s["Treynor ratio"] - ((p.mean() - 0.001) * 12) / 2.0) < 1e-9
    assert abs(s["Sharpe ratio"] - ((p.mean() - 0.001) * 12) / (p.std() * np.sqrt(12))) < 1e-9
    assert ratio_stats(p.head(5), m.head(5), r.head(5))["Sharpe ratio"] is None                  # too few months

@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_max_sharpe_and_max_treynor_respect_the_constraints(level):
    rf, betas = 0.003, group_betas(R, R.mean(axis=1))                    # the average of the sectors stands in for the market
    mu, sigma = estimate_inputs(R)
    for kind in ("sharpe", "treynor"):
        w = sector_weights(level, R, kind, rf, betas)
        assert abs(w.sum() - 1) < 1e-9 and w.min() >= MIN_SECTOR_WEIGHT - 1e-9 and w.max() <= MAX_SECTOR_WEIGHT + 1e-9
        p = build_portfolio(level, R, kind, rf, betas)
        assert abs(p["Weight"].sum() - 1) < 1e-9
        assert abs(p.loc[p["Ticker"] == "CASH", "Weight"].sum() - RISK_LEVELS[level]["cash"]) < 1e-9   # same cash share as the risk-level mix
        mine = portfolio_ratio(w, mu, sigma, RISK_LEVELS[level]["cash"], rf, kind, betas)
        base = portfolio_ratio(sector_weights(level, R, "risk"), mu, sigma, RISK_LEVELS[level]["cash"], rf, kind, betas)
        assert mine >= base - 1e-6                                     # it is at least as good as the risk-level mix on its own measure
    with pytest.raises(ValueError): optimise_ratio(mu, sigma, 0.1, rf, "treynor")                 # needs betas
    with pytest.raises(ValueError): optimise_ratio(mu, sigma, 0.1, rf, "nonsense")

def test_the_three_portfolios_are_built_separately_with_five_stocks_per_sector():
    mixes = spf.build_mixes(3, R, FAKE)
    assert list(mixes) == list(PORTFOLIO_KINDS) == ["risk", "sharpe", "treynor"]
    sector_weights_by_kind = {k: tuple(m["view"].set_index("Ticker")["Weight"].round(4).sort_index()) for k, m in mixes.items()}
    assert len(set(sector_weights_by_kind.values())) == 3             # three different mixes
    for kind, m in mixes.items():
        st_ = m["stocks"]
        assert abs(st_["Weight"].sum() - 1) < 1e-9
        assert (st_[st_["Ticker"] != "CASH"].groupby("Group").size() <= 5).all()
        view = m["view"].set_index("Ticker")["Weight"]
        for gid, part in st_[st_["Ticker"] != "CASH"].groupby("Group"):   # a sector's stocks add up to its sector weight
            assert abs(part["Weight"].sum() - view[gid]) < 1e-9 and part["Weight"].nunique() == 1   # shared equally
    assert list(spf.build_mixes(3, R, None)) == ["risk"]              # no stock data: sector-level portfolio only

def test_changing_a_weight_keeps_the_total_at_100_percent():
    port = spf.build_mixes(3, R, FAKE)["risk"]["stocks"]
    first = port[port["Ticker"] != "CASH"].iloc[0]
    edited = spf.apply_weight_edits(port, {first["Ticker"]: 0.10})
    assert abs(edited["Weight"].sum() - 1) < 1e-9 and abs(edited.set_index("Ticker").loc[first["Ticker"], "Weight"] - 0.10) < 1e-12
    assert abs(edited.loc[edited["Ticker"] == "CASH", "Weight"].sum() - port.loc[port["Ticker"] == "CASH", "Weight"].sum()) < 1e-12
    others = port.set_index("Ticker")["Weight"].drop([first["Ticker"], "CASH"]); new_others = edited.set_index("Ticker")["Weight"].drop([first["Ticker"], "CASH"])
    assert ((new_others / others) - (new_others / others).iloc[0]).abs().max() < 1e-9           # the others moved in proportion
    two = spf.apply_weight_edits(port, {first["Ticker"]: 0.10, port["Ticker"].iloc[-1]: 0.05})
    assert abs(two["Weight"].sum() - 1) < 1e-9
    assert abs(spf.apply_weight_edits(port, {})["Weight"].sum() - 1) < 1e-12
    with pytest.raises(ValueError): spf.apply_weight_edits(port, {first["Ticker"]: -0.1})
    with pytest.raises(ValueError): spf.apply_weight_edits(port, {first["Ticker"]: 1.5})          # more than is available
    mixes = spf.build_mixes(3, R, FAKE, {"risk": {first["Ticker"]: 1.5}})
    assert mixes["risk"]["error"] and abs(mixes["risk"]["stocks"]["Weight"].sum() - 1) < 1e-9       # a bad edit is reported and ignored

def test_regular_amount_is_split_by_the_weights():
    port = spf.build_mixes(4, R, FAKE)["sharpe"]["stocks"]
    split = spf.contribution_split(120.0, port)
    assert abs(split["Amount (€)"].sum() - 120) < 1e-9
    assert (split["Amount (€)"] / 120 - split["Weight"]).abs().max() < 1e-12

def test_stock_portfolio_returns_and_backtest():
    port = spf.build_mixes(3, R, FAKE)["risk"]["stocks"]
    pr = spf.portfolio_returns(port, FAKE["returns"], R)
    w = port[port["Ticker"] != "CASH"].set_index("Ticker")["Weight"]
    both = FAKE["returns"][list(w.index)].dropna()
    assert abs(pr.iloc[5] - (both.iloc[5] * w).sum()) < 1e-12 and len(pr) == len(both)
    value = spf.backtest_value(pr)
    assert abs(value.iloc[0] - 1000) < 1e-9 and abs(value.iloc[-1] - 1000 * (1 + pr).prod()) < 1e-6

def test_stock_file_round_trips_and_drift_works_per_stock():
    port = spf.build_mixes(3, R, FAKE)["treynor"]["stocks"]
    prices = {t: 50.0 + i for i, t in enumerate(port["Ticker"]) if t != "CASH"}
    rec = manager.make_record(port, 3, 5000, prices, kind="treynor")
    known = {t: ("Health Care", "Defensive") for t in prices}
    with mock.patch.object(manager, "known_stocks", return_value=known):
        back_json = manager.parse_upload("p.json", manager.record_to_json(rec).encode())
        back_csv = manager.parse_upload("p.csv", manager.record_to_csv(rec).encode())
    for back in (back_json, back_csv):
        assert back["portfolio_kind"] == "treynor" and back["risk_level"] == 3
        w = {h["ticker"]: h["target_weight"] for h in back["holdings"]}
        assert abs(sum(w.values()) - 1) < 0.001 and set(w) == set(port["Ticker"])
        assert all(abs(w[t] - float(x)) < 1e-6 for t, x in zip(port["Ticker"], port["Weight"]))
        units = {h["ticker"]: h["units"] for h in back["holdings"]}
        assert abs(units[port["Ticker"].iloc[0]] * (1.0 if port["Ticker"].iloc[0] == "CASH" else prices[port["Ticker"].iloc[0]]) - 5000 * float(port["Weight"].iloc[0])) < 0.01
    df = manager.drift_table(back_json, {t: p * 1.1 for t, p in prices.items()})
    assert len(df) == len(port) and abs(df["Current weight"].sum() - 1) < 1e-9 and abs(df["Target weight"].sum() - 1) < 1e-9
    with pytest.raises(ValueError): manager.make_record(port, 3, 5000, {})                           # a stock without a price can't be saved

def test_old_etf_file_still_loads_and_groups_etfs():
    rec = manager.make_record(build_portfolio(3, R), 3, 1000, {e: 100.0 for e in SECTORS})
    back = manager.parse_upload("x.json", manager.record_to_json(rec).encode())
    assert {h["ticker"] for h in back["holdings"]} <= set(SECTORS) | {"CASH"}
    assert len(manager.drift_table(back, {e: 100.0 for e in SECTORS})) == 10                         # 9 sector groups + cash

def _strings_of(path):
    """Every sentence-like string in a source file (docstrings excluded): what a user could read on screen."""
    tree = ast.parse(Path(path).read_text())
    docstrings = {id(n.body[0].value) for n in ast.walk(tree)
                  if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body
                  and isinstance(n.body[0], ast.Expr) and isinstance(getattr(n.body[0], "value", None), ast.Constant)}
    return [n.value for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docstrings and " " in n.value]

def test_no_buy_sell_recommend_or_should_wording_in_the_new_stock_text():
    texts = []
    for kind in PORTFOLIO_KINDS:
        why = explain.why_this_mix(3, R, kind, 0.003, group_betas(R, R.mean(axis=1)))
        texts += why["summary"] + why["short_summary"] + list(why["table"]["Why"]) + list(why["table"]["In short"])
    port = spf.build_mixes(3, R, FAKE)["risk"]["stocks"]
    texts += list(explain.stock_reasons(port, FAKE["scored"])["Why"])
    base = Path(__file__).resolve().parent.parent
    for f in ("views/portfolio.py", "utils/stockportfolio.py", "utils/stockscore.py", "utils/universe.py", "utils/stockdata.py",
              "utils/explain.py", "views/markets.py", "utils/markets.py", "utils/stocknews.py"):
        texts += _strings_of(base / f)
    from utils.config import STOCK_WARNINGS as warnings_text            # the new warning texts (the site-wide legal disclaimer is older)
    texts += list(warnings_text)
    hits = banned_hits(texts)
    assert hits == [], hits

def test_portfolio_page_shows_three_portfolios_and_the_stock_tables():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120)
    at.session_state["profile"] = {"name": "Sam", "age": 30, "gender": "Prefer not to say", "occupation": "Student",
                                   **po.goal_fields("Retirement", 1000, True, "Monthly", 100, 20000, date.today().year + 10)}
    at.session_state["result"] = score_answers(HIGHEST)
    at.run(); at.switch_page("views/portfolio.py").run()
    assert not at.exception
    assert [t.label for t in at.tabs] == ["Risk-level mix", "Highest Sharpe ratio", "Highest Treynor ratio"]
    assert any(m.label == "Sharpe ratio (SOFR)" for m in at.metric) and any(m.label == "Treynor ratio (SOFR)" for m in at.metric)
    at.session_state["chosen_portfolio"] = "treynor"; at.run()
    assert not at.exception and at.session_state["chosen_portfolio"] == "treynor"


def test_cash_is_a_reserved_ticker():
    """Pathward Financial really trades as CASH: it must never be mistaken for the cash holding."""
    scored = FAKE["scored"].copy()
    scored.loc["CASH"] = scored[scored["group_id"] == "FIN"].iloc[0]          # a company called CASH with the best score
    scored.loc["CASH", ["score", "eligible"]] = [1e6, True]
    assert "CASH" in scored.index and scored.loc["CASH", "score"] == scored["score"].max()
    assert "CASH" not in sscore.top_picks(scored)["FIN"] and len(sscore.top_picks(scored)["FIN"]) == 2
    with mock.patch("utils.universe.load_constituents", return_value=(pd.DataFrame({"ticker": ["CASH", "AAA"], "group_id": ["FIN", "FIN"]}), None)):
        assert "CASH" not in manager.known_stocks() and "AAA" in manager.known_stocks()

def test_manager_page_demo_holds_stocks_and_shows_drift():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120)
    at.session_state["profile"] = {"name": "Sam", "age": 30, "gender": "Prefer not to say", "occupation": "Student",
                                   **po.goal_fields("Retirement", 1000, True, "Monthly", 100, 20000, date.today().year + 10)}
    at.session_state["result"] = score_answers(HIGHEST)
    at.run(); at.switch_page("views/manager.py").run()
    next(b for b in at.button if b.label == "Create demo portfolio").click().run()
    assert not at.exception
    rec = at.session_state["loaded_record"]
    tickers = {h["ticker"] for h in rec["holdings"]}
    assert tickers & set(FAKE["picks"]["HLTH"]) and not (tickers & set(SECTORS))                # stocks, not sector ETFs
    assert abs(sum(h["target_weight"] for h in rec["holdings"]) - 1) < 1e-3
    assert any("Level" in h.value for h in at.header) and any("Drift" in str(m.label) or "drift" in str(m.label) for m in at.metric)

def test_changing_a_stock_weight_on_the_portfolio_page():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120)
    at.session_state["profile"] = {"name": "Sam", "age": 30, "gender": "Prefer not to say", "occupation": "Student",
                                   **po.goal_fields("Retirement", 1000, True, "Monthly", 100, 20000, date.today().year + 10)}
    at.session_state["result"] = score_answers(HIGHEST)
    at.run(); at.switch_page("views/portfolio.py").run()
    assert not at.exception
    pick = next(s for s in at.selectbox if s.key == "pick_risk_0")
    ticker = pick.options[0] if isinstance(pick.options[0], str) else pick.value
    pick.set_value(pick.value).run()
    new = next(n for n in at.number_input if n.key and n.key.startswith("new_risk_"))
    new.set_value(12.0).run()
    next(b for b in at.button if b.key == "apply_risk").click().run()
    assert not at.exception
    edits = at.session_state["stock_edits"]["risk"]; assert list(edits.values()) == [0.12]
    mixes = spf.build_mixes(score_answers(HIGHEST)["level"], R, FAKE, at.session_state["stock_edits"])
    stocks = mixes["risk"]["stocks"]
    assert abs(stocks["Weight"].sum() - 1) < 1e-9 and abs(stocks.set_index("Ticker").loc[list(edits)[0], "Weight"] - 0.12) < 1e-9
    assert any(b.key == "reset_risk" for b in at.button)                                         # a way back to the calculated weights
    next(b for b in at.button if b.key == "reset_risk").click().run()
    assert at.session_state["stock_edits"]["risk"] == {}


# ---------------------------------------------------------------------------------------------
# v2 M4: Markets page (top 10 per sector, constituent lists)
# ---------------------------------------------------------------------------------------------
from utils import markets as mk, universe as uni
BIG = fake_bundle(per_group=12, seed=3)

def test_top_10_by_score_is_sorted_and_has_10_rows():
    for gid in GROUPS:
        top = mk.top_by_score(BIG["scored"], gid)
        assert len(top) == 10 and list(top["Rank"]) == list(range(1, 11))
        assert top["Score"].is_monotonic_decreasing and set(BIG["scored"].loc[top["Ticker"], "group_id"]) == {gid}
    first = mk.top_by_score(BIG["scored"], "HLTH").iloc[0]
    assert first["Ticker"] == BIG["scored"][BIG["scored"]["group_id"] == "HLTH"]["score"].idxmax()
    assert len(mk.top_by_score(FAKE["scored"], "HLTH")) == 7                      # fewer than 10 in the list: it shows what exists

def test_top_10_by_return_is_sorted_and_the_period_is_shown():
    prices = BIG["prices"]
    for gid in ("TECH", "UTIL"):
        for months in (12, 36):
            top = mk.top_by_return(BIG["scored"], prices, gid, months)
            assert len(top) == 10 and top["Return"].is_monotonic_decreasing
            t = top.iloc[0]["Ticker"]
            assert abs(top.iloc[0]["Return"] - (prices[t].iloc[-1] / prices[t].iloc[-1 - months] - 1)) < 1e-12
    assert mk.period_label(prices, 12) == f"{prices.index[-13]:%b %Y} – {prices.index[-1]:%b %Y}"
    assert mk.period_label(prices, 36).startswith(f"{prices.index[-37]:%b %Y}")
    short = prices.tail(10)
    assert mk.period_returns(short, 12).isna().all()                              # not enough months: no return is made up

def test_constituent_lists_have_the_expected_size_and_a_dated_source():
    companies, sources = uni.load_constituents()
    sizes = companies.groupby("index").size().to_dict()
    assert 500 <= sizes["S&P 500"] <= 510 and 595 <= sizes["S&P 600"] <= 610       # the S&P 500 and the S&P SmallCap 600
    assert set(companies["index"]) == {"S&P 500", "S&P 600"}                        # no Russell 2000
    for _, row in sources.iterrows():
        assert row["companies"] == sizes[row["index"]] and row["licence"] == "CC BY-SA 4.0" and "wikipedia.org" in row["url"]
        date.fromisoformat(row["retrieved"])                                       # a real date
        assert row["retrieved"] in uni.source_note(sources) and "Wikipedia" in uni.source_note(sources)
    assert companies.duplicated(["index", "ticker"]).sum() == 0 and companies["ticker"].is_unique       # no company twice, none in both lists
    sc = mk.sector_counts(companies, "S&P 500")
    assert len(sc) == 11 and sc["Companies"].sum() == sizes["S&P 500"]             # the 11 sector indices add up to the S&P 500
    assert len(mk.constituent_table(companies, "S&P 500", "Utilities")) == int(sc.set_index("Sector").loc["Utilities", "Companies"])
    groups = uni.group_universe(companies)
    assert set(groups) == set(GROUPS) and all(len(v) >= 20 for v in groups.values())

def test_wikipedia_table_is_parsed_and_a_changed_layout_is_reported():
    rows = "".join(f"<tr><td>T{i}</td><td>Company {i}</td><td>{'Utilities' if i % 2 else 'Energy'}</td><td>Sub</td></tr>" for i in range(150))
    html = f"<table><tr><th>Symbol</th><th>Security</th><th>GICS Sector</th><th>GICS Sub-Industry</th></tr>{rows}</table>"
    df = uni.parse_wikipedia_list(html, "S&P 500")
    assert len(df) == 150 and set(df["group_id"]) == {"UTIL", "ENRG"} and uni.yahoo_ticker("BRK.B") == "BRK-B"
    with pytest.raises(ValueError): uni.parse_wikipedia_list("<table><tr><th>A</th></tr><tr><td>1</td></tr></table>", "S&P 500")

def test_markets_page_shows_the_lists_with_source_licence_and_date():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120).run()
    at.switch_page("views/markets.py").run()
    assert not at.exception
    page = " ".join(c.value for c in at.caption) + " ".join(m.value for m in at.markdown)
    companies, sources = uni.load_constituents()
    assert sources.iloc[0]["retrieved"] in page and "CC BY-SA 4.0" in page and "Wikipedia" in page
    assert [t.label for t in at.tabs][-3:] == ["S&P 500 (large cap)", "S&P SmallCap 600 (small cap)", "Sector indices"]
    assert [t.label for t in at.tabs][:2] == ["By stock score", "By return"]

def test_a_missing_number_on_the_markets_screen_reads_not_available():
    top = mk.top_by_score(BIG["scored"], "TECH")
    top.loc[0, "P/E"] = np.nan; top.loc[1, "Treynor ratio"] = np.nan
    shown = mk.screen_text(top)
    assert shown.loc[0, "P/E"] == "not available" and shown.loc[1, "Treynor ratio"] == "not available"
    assert shown.loc[2, "P/E"] != "not available" and shown.loc[2, "Score"] == f"{top.loc[2, 'Score']:.0f}"
    assert "None" not in shown.astype(str).to_numpy()


# ---------------------------------------------------------------------------------------------
# v2 M5: ranked screen and replacing a stock
# ---------------------------------------------------------------------------------------------
def test_ranked_screen_shows_every_number_with_its_rank_and_names_what_is_missing():
    sc = FAKE["scored"]
    screen = sscore.screen_table(sc, "TECH", held={"TECH1"})
    assert len(screen) == 7 and list(screen["Rank"]) == list(range(1, 8))                    # best score first
    best = screen.iloc[0]
    assert best["Ticker"] == sc[sc["group_id"] == "TECH"]["score"].idxmax()
    for col in ("Treynor ratio", "Beta", "P/E", "1-year return vs sector", "3-year return vs sector", "Return on equity"):
        assert "(rank " in best[col] or best[col] == "not available", (col, best[col])      # every number has its rank
    assert (screen["News sentiment"] == "not available").all()                              # no news scores yet
    row = screen[screen["Ticker"] == "TECH0"].iloc[0]                                         # TECH0 has no P/E and no ROE
    assert row["P/E"] == "not available"
    assert screen.loc[screen["Ticker"] == "TECH1", "In your mix"].iloc[0] == "yes" and (screen["In your mix"] == "yes").sum() == 1

def test_replacing_a_stock_keeps_the_weights_at_100_percent_and_the_same_sector():
    mix = spf.build_mixes(3, R, FAKE)["risk"]["stocks"]
    group_of = dict(zip(FAKE["scored"].index, FAKE["scored"]["group_id"]))
    held = set(mix["Ticker"]); old = mix[mix["Group"] == "HLTH"]["Ticker"].iloc[0]
    new = next(t for t in FAKE["scored"].index[FAKE["scored"]["group_id"] == "HLTH"] if t not in held)
    out = spf.replace_stock(mix, old, new, FAKE["names"], group_of)
    assert old not in set(out["Ticker"]) and new in set(out["Ticker"])
    assert abs(out["Weight"].sum() - 1) < 1e-9 and abs(out.set_index("Ticker").loc[new, "Weight"] - mix.set_index("Ticker").loc[old, "Weight"]) < 1e-12
    assert out.set_index("Ticker").loc[new, "Name"] == FAKE["names"][new] and len(out) == len(mix)
    other = next(t for t in FAKE["scored"].index[FAKE["scored"]["group_id"] == "UTIL"] if t not in held)
    for bad_old, bad_new in ((old, other), (old, old), ("CASH", new), ("NOPE", new), (old, "CASH")):
        with pytest.raises(ValueError): spf.replace_stock(mix, bad_old, bad_new, FAKE["names"], group_of)
    bad = mix.copy(); bad.loc[0, "Weight"] += 0.2
    with pytest.raises(ValueError): spf.check_weights(bad)
    spf.check_weights(mix)

def test_build_mixes_applies_replacements_then_weight_changes_and_recovers_from_a_bad_one():
    base = spf.build_mixes(3, R, FAKE)["risk"]["stocks"]
    held = set(base["Ticker"]); old = base[base["Group"] == "TECH"]["Ticker"].iloc[0]
    new = next(t for t in FAKE["scored"].index[FAKE["scored"]["group_id"] == "TECH"] if t not in held)
    m = spf.build_mixes(3, R, FAKE, {"risk": {base[base["Group"] == "UTIL"]["Ticker"].iloc[0]: 0.08}}, {"risk": {old: new}})["risk"]
    assert m["error"] is None and new in set(m["stocks"]["Ticker"]) and old not in set(m["stocks"]["Ticker"])
    assert abs(m["stocks"]["Weight"].sum() - 1) < 1e-9
    bad = spf.build_mixes(3, R, FAKE, None, {"risk": {old: "UTIL0"}})["risk"]                  # a replacement from another sector
    assert bad["error"] and set(bad["stocks"]["Ticker"]) == held                                # the calculated mix is shown instead
    why = explain.stock_reasons(m["stocks"], FAKE["scored"], {old: new})
    row = why[why["Ticker"] == new].iloc[0]
    assert "You chose this stock" in row["Why"] and FAKE["scored"].loc[old, "name"] in row["Why"]   # the explanation is updated
    assert not banned_hits(list(why["Why"]))

def test_replacing_a_stock_on_the_portfolio_page():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120)
    at.session_state["profile"] = {"name": "Sam", "age": 30, "gender": "Prefer not to say", "occupation": "Student",
                                   **po.goal_fields("Retirement", 1000, True, "Monthly", 100, 20000, date.today().year + 10)}
    at.session_state["result"] = score_answers(HIGHEST)
    at.run(); at.switch_page("views/portfolio.py").run()
    assert not at.exception
    group = next(s for s in at.selectbox if s.key == "screen_group_risk"); gid = group.value
    old = next(s for s in at.selectbox if s.key and s.key.startswith("swap_old_risk_")); old_ticker = old.value
    new = next(s for s in at.selectbox if s.key and s.key.startswith("swap_new_risk_")); new_ticker = new.value
    assert new_ticker not in set(old.options) and new_ticker != old_ticker
    next(b for b in at.button if b.key == "swap_btn_risk").click().run()
    assert not at.exception and at.session_state["stock_swaps"]["risk"] == {old_ticker: new_ticker}
    held = [t for tab in at.tabs[:1] for t in []]
    stocks = spf.build_mixes(score_answers(HIGHEST)["level"], R, FAKE, at.session_state["stock_edits"], at.session_state["stock_swaps"])["risk"]["stocks"]
    assert new_ticker in set(stocks["Ticker"]) and old_ticker not in set(stocks["Ticker"]) and abs(stocks["Weight"].sum() - 1) < 1e-9
    assert any("Back to the calculated mix" in b.label for b in at.button)
    next(b for b in at.button if b.key == "reset_risk").click().run()
    assert at.session_state["stock_swaps"]["risk"] == {} and not at.exception


# ---------------------------------------------------------------------------------------------
# v2 M6: per-stock news and warnings
# ---------------------------------------------------------------------------------------------
from utils import news as sector_news, stocknews as snews
from utils.config import STOCK_WARNINGS

def _fake_company_news(symbol, key, today=None):
    base = pd.Timestamp("2026-12-15", tz="UTC")
    return pd.DataFrame({"ticker": symbol, "datetime": [base - pd.Timedelta(hours=i) for i in range(3)],
                         "headline": [f"{symbol} gains on strong results {i}" for i in range(3)], "source": "Test"})

def _fake_scorer(headlines):
    return [{"id": i, "sentiment": 0.5, "sector": "General", "us": True} for i in range(len(headlines))], None

def test_company_news_request_uses_the_last_week_and_keeps_the_newest_few():
    seen = {}
    def fake_get(endpoint, key, **params):
        seen.update(endpoint=endpoint, **params)
        return [{"datetime": 1_797_613_412 - 60 * i, "headline": f"Headline {i % 8}", "source": "S"} for i in range(30)]   # duplicates too
    df = snews.fetch_company_news("AAPL", "k", today=date(2026, 12, 18), get=fake_get)
    assert seen["endpoint"] == "company-news" and seen["symbol"] == "AAPL" and seen["from"] == "2026-12-11" and seen["to"] == "2026-12-18"
    assert len(df) == snews.HEADLINES_PER_STOCK and df["headline"].is_unique and df["datetime"].is_monotonic_decreasing
    assert snews.fetch_company_news("ZZZ", "k", get=lambda *a, **k: []).empty

def test_news_requests_are_spaced_out_and_a_failing_stock_is_skipped():
    pauses = []
    def fetch(t, key):
        if t == "BAD": raise ConnectionError("down")
        return _fake_company_news(t, key)
    news_df, failed = snews.collect_news(["A", "BAD", "B"], "k", fetch=fetch, pause=1.1, sleep=pauses.append)
    assert failed == ["BAD"] and set(news_df["ticker"]) == {"A", "B"}
    assert pauses.count(1.1) == 2                                    # a pause between requests: under Finnhub's 60 a minute

def test_headlines_are_scored_in_batches_of_40_with_a_word_count_back_up():
    calls = []
    def scorer(batch):
        calls.append(len(batch))
        return _fake_scorer(batch)
    heads = [f"Headline number {i}" for i in range(95)]
    scores, method = snews.score_headlines_in_batches(heads, scorer)
    assert calls == [40, 40, 15] and len(scores) == 95 and method == "Gemini"
    flaky = iter([_fake_scorer(heads[:40]), (None, "busy"), _fake_scorer(heads[:15])])
    scores, method = snews.score_headlines_in_batches(heads, lambda b: next(flaky))
    assert method == "mixed" and len(scores) == 95 and all(-1 <= x <= 1 for x in scores)
    scores, method = snews.score_headlines_in_batches(["Shares surge on strong profit", "Stock falls after weak results"], lambda b: (None, "no key"))
    assert method == "word count" and scores[0] > 0 > scores[1]

def test_stock_scores_are_saved_apart_from_the_sector_history(tmp_path):
    sector_file = tmp_path / "sector_history.csv"
    sector_file.write_text("datetime,headline,sector,sentiment,method\n2026-12-14T10:00:00+00:00,Sector news,Energy,0.3,Gemini\n")
    before = sector_file.read_bytes()
    stock_file = tmp_path / "stock_sentiment.csv"
    with mock.patch.object(sector_news, "SENTIMENT_HISTORY", sector_file):
        result = snews.refresh(["AAA", "BBB"], "k", _fake_scorer, path=stock_file, fetch=_fake_company_news, pause=0, sleep=lambda s: None)
        assert result["added"] == 6 and result["failed"] == [] and result["method"] == "Gemini"
        assert sector_file.read_bytes() == before                    # the sector 5-day trend data is unchanged
        assert len(sector_news.load_history()) == 1
        again = snews.refresh(["AAA", "BBB"], "k", _fake_scorer, path=stock_file, fetch=_fake_company_news, pause=0, sleep=lambda s: None)
        assert again["added"] == 0                                   # nothing is saved twice
    saved = snews.load_stock_scores(stock_file)
    assert len(saved) == 6 and set(saved["ticker"]) == {"AAA", "BBB"} and set(saved.columns) >= {"ticker", "headline", "sentiment", "method"}
    stock_file.write_text("not,a,valid\nfile")
    assert snews.load_stock_scores(stock_file).empty                 # a damaged file never breaks the page

def test_stock_news_summary_covers_five_days_and_missing_news_reads_not_available():
    now = datetime(2026, 12, 18, 12, tzinfo=__import__("datetime").timezone.utc)
    hist = pd.DataFrame({"ticker": ["A", "A", "A", "B", "C"],
                         "datetime": pd.to_datetime(["2026-12-17", "2026-12-16", "2026-12-01", "2026-12-10", "2026-12-18"], utc=True),
                         "headline": list("abcde"), "source": "x", "sentiment": [0.6, 0.2, -1.0, 0.9, -0.4], "method": "Gemini"})
    s = snews.summarise(hist, now=now)
    assert abs(s.loc["A", "sentiment"] - 0.4) < 1e-12 and s.loc["A", "headlines"] == 2     # the 1 Dec headline is too old
    assert "B" not in s.index and abs(s.loc["C", "sentiment"] + 0.4) < 1e-12
    assert snews.sentiment_text(0.4).startswith("▲") and snews.sentiment_text(-0.4).startswith("▼") and snews.sentiment_text(0.0).startswith("■")
    assert snews.sentiment_text(None) == "not available" and snews.sentiment_text(float("nan")) == "not available"
    assert snews.summarise(pd.DataFrame(columns=snews.COLUMNS)).empty
    shown = sscore.screen_table(FAKE["scored"], "TECH", news=s.rename(index={"A": "TECH2"}))
    assert shown.loc[shown["Ticker"] == "TECH2", "News sentiment"].iloc[0].startswith("▲")
    assert (shown.loc[shown["Ticker"] != "TECH2", "News sentiment"] == "not available").all()
    reasons = explain.stock_reasons(spf.build_mixes(3, R, FAKE)["risk"]["stocks"], FAKE["scored"], None, s.rename(index={"A": FAKE["picks"]["TECH"][0]}))
    assert any("News over the last 5 days (not part of the score)" in w for w in reasons["Why"])

def test_stronger_warnings_are_shown_on_the_stock_pages():
    from streamlit.testing.v1 import AppTest
    assert len(STOCK_WARNINGS) == 3 and "in-sample" in STOCK_WARNINGS[0] and "does not predict" in STOCK_WARNINGS[1] and "not recommendations" in STOCK_WARNINGS[2]
    root = str(Path(__file__).resolve().parent.parent / "app.py")
    at = AppTest.from_file(root, default_timeout=120)
    at.session_state["profile"] = {"name": "Sam", "age": 30, "gender": "Prefer not to say", "occupation": "Student",
                                   **po.goal_fields("Retirement", 1000, True, "Monthly", 100, 20000, date.today().year + 10)}
    at.session_state["result"] = score_answers(HIGHEST)
    at.run(); at.switch_page("views/portfolio.py").run()
    assert not at.exception
    assert all(any(w in x.value for x in at.warning) for w in STOCK_WARNINGS)
    at.switch_page("views/markets.py").run()
    assert not at.exception and all(any(w in x.value for x in at.warning) for w in STOCK_WARNINGS)

def test_load_news_button_saves_scores_and_reports(tmp_path):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120)
    at.session_state["profile"] = {"name": "Sam", "age": 30, "gender": "Prefer not to say", "occupation": "Student",
                                   **po.goal_fields("Retirement", 1000, True, "Monthly", 100, 20000, date.today().year + 10)}
    at.session_state["result"] = score_answers(HIGHEST)
    out = {"added": 12, "failed": ["XYZ"], "method": "Gemini", "headlines": 15}
    with mock.patch("utils.config.get_finnhub_key", return_value="test-key"), \
         mock.patch("utils.stocknews.refresh", return_value=out) as fake_refresh:
        at.run(); at.switch_page("views/portfolio.py").run()
        next(b for b in at.button if b.key == "news_risk").click().run()
    assert not at.exception and fake_refresh.call_count == 1
    tickers = fake_refresh.call_args.args[0]
    assert "CASH" not in tickers and len(tickers) == 18             # only the stocks in the mix (the 18-stock sample), one request each
    assert "Scored 15 headlines (Gemini); 12 new. No answer for: XYZ." in " ".join(c.value for c in at.caption)


# ---------------------------------------------------------------------------------------------
# v2.1: 18-stock sample, look-back buttons, Markets and Market Sentiment wording, About us, no sidebar by default
# ---------------------------------------------------------------------------------------------
from utils.config import SAMPLE_STOCKS, SAMPLE_SIZE
from utils.education import CREATORS, ABOUT_FEATURES, CREATOR_PROGRAMME

def _page_text(at):
    parts = [e.value for group in (at.title, at.header, at.subheader, at.markdown, at.caption, at.info, at.warning) for e in group]
    parts += [m.label for m in at.metric] + [s.label for s in at.selectbox]
    return " ".join(str(p) for p in parts)

def test_the_stock_sample_is_18_stocks_two_per_sector_group():
    assert SAMPLE_SIZE == 18 and set(SAMPLE_STOCKS) == set(GROUPS) and all(len(v) == 2 for v in SAMPLE_STOCKS.values())
    tickers = [t for v in SAMPLE_STOCKS.values() for t in v]
    assert len(tickers) == len(set(tickers)) == 18 and "CASH" not in tickers
    companies, _ = uni.load_constituents()
    sample = sscore.sample_companies(companies[companies["index"] == "S&P 500"])
    assert len(sample) == 18 and sample.groupby("group_id").size().eq(2).all()                  # every group has its two
    assert all(set(sample.loc[sample["group_id"] == g, "ticker"]) == set(v) for g, v in SAMPLE_STOCKS.items())
    # the sample stock really is in that sector group in the saved S&P 500 list
    listed = companies[companies["index"] == "S&P 500"].set_index("ticker")["group_id"]
    assert all(listed[t] == g for g, v in SAMPLE_STOCKS.items() for t in v)
    assert sscore.PICKS_PER_GROUP == 2 and len(sscore.sample_companies(companies, {"TECH": ["AAPL", "NOPE"]})) == 1   # a missing ticker is skipped

def test_a_portfolio_built_from_the_sample_holds_at_most_18_stocks():
    mix = spf.build_mixes(3, R, FAKE)["risk"]["stocks"]
    assert (mix["Ticker"] != "CASH").sum() <= 18 and abs(mix["Weight"].sum() - 1) < 1e-9

def test_lookback_windows_use_the_last_months_and_say_when_history_is_short():
    rng = np.random.default_rng(5)
    idx = pd.date_range("2018-08-01", periods=100, freq="MS")
    port = pd.Series(rng.normal(0.008, 0.03, 100), index=idx)
    market = pd.Series(rng.normal(0.007, 0.04, 100), index=idx)
    rf = pd.Series(0.002, index=idx)
    assert list(spf.BACKTEST_HORIZONS) == ["1 year", "3 years", "5 years", "10 years"] and list(spf.BACKTEST_HORIZONS.values()) == [12, 36, 60, 120]
    for label, months in spf.BACKTEST_HORIZONS.items():
        w = spf.lookback(port, months, market, rf)
        used = min(months, 100)
        assert w["months"] == used and w["short"] == (months > 100) and len(w["value"]) == used + 1
        assert w["value"].iloc[0] == 1000 and abs(w["value"].iloc[-1] - 1000 * (1 + port.tail(used)).prod()) < 1e-6
        assert abs(w["stats"]["Total return"] - ((1 + port.tail(used)).prod() - 1)) < 1e-12
        assert w["last"] == idx[-1] and w["first"] == port.tail(used).index[0] and set(w["ratios"]) == {"Sharpe ratio", "Treynor ratio", "Beta"}
    assert spf.lookback(port, 12)["ratios"] == {}                                                # no market series: no ratios

def _portfolio_at():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120)
    at.session_state["profile"] = {"name": "Sam", "age": 30, "gender": "Prefer not to say", "occupation": "Student",
                                   **po.goal_fields("Retirement", 1000, True, "Monthly", 100, 20000, date.today().year + 10)}
    at.session_state["result"] = score_answers(HIGHEST)
    at.run(); at.switch_page("views/portfolio.py").run()
    return at

def test_portfolio_page_has_look_back_buttons_and_the_numbers_follow_the_choice():
    at = _portfolio_at()
    assert not at.exception
    ctrl = next(c for c in at.segmented_control if c.key == "backtest_horizon")
    assert list(ctrl.options) == ["1 year", "3 years", "5 years", "10 years"] and ctrl.value == "1 year"   # 1 year first
    total = lambda: next(m for m in at.metric if m.label.startswith("Total return"))
    one_year = total()
    assert one_year.label == "Total return, last 1 year" and "€1,000 became" in one_year.delta
    for label in ("Average yearly return", "Yearly ups and downs (volatility)", "Worst single month", "Biggest fall from a peak"):
        assert any(m.label == label for m in at.metric), label
    ctrl.set_value("5 years").run()
    assert not at.exception and total().label == "Total return, last 5 years" and total().value != one_year.value
    next(c for c in at.segmented_control if c.key == "backtest_horizon").set_value("10 years").run()
    assert not at.exception
    assert any("Only about" in i.value and "10 years" in i.value for i in at.info)                  # only ~8 years are saved: it says so
    assert total().label.startswith("Total return, all ")

def test_markets_page_wording_and_columns():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120).run()
    at.switch_page("views/markets.py").run()
    assert not at.exception
    headers = [h.value for h in at.header]
    assert any(h.endswith("Top performing stocks by sector") for h in headers) and not any("Top 10" in h for h in headers)
    assert at.selectbox[0].label == "Sector"                                                      # not "Sector group"
    top = mk.top_by_score(FAKE["scored"], "TECH")
    assert "Not available (left out of the score)" not in top.columns and top.columns[-1] == "3-year return vs sector"
    assert "Return" in mk.top_by_return(FAKE["scored"], FAKE["prices"], "TECH", 12).columns

def test_market_sentiment_page_title_table_and_wording():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120).run()
    at.switch_page("views/sentiment.py").run()
    assert not at.exception
    assert at.title[0].value.endswith("What's the sentiment in the market today?")
    assert at.header[0].value == "Today's move by sector"                                          # the table comes right after the title
    text = _page_text(at)
    for gone in ("We take the latest market headlines", "Market: United States", "snapshot of today"):
        assert gone not in text
    assert "mood" not in text.lower()
    if at.dataframe:
        assert "ETF ticker" in at.dataframe[0].value.columns and "Ticker" not in at.dataframe[0].value.columns

def test_the_word_mood_is_gone_from_the_site():
    root = Path(__file__).resolve().parent.parent
    files = [root / "app.py", *sorted((root / "views").glob("*.py")), *sorted((root / "utils").glob("*.py"))]
    found = [f"{f.name}:{n}" for f in files for n, line in enumerate(f.read_text().splitlines(), 1) if "mood" in line.lower()]
    assert not found, found
    assert (root / "assets" / "images" / "card_marketsentiment.png").exists() and not (root / "assets" / "images" / "card_marketmood.png").exists()

def test_about_page_has_the_four_creators_with_their_linkedin_links_and_the_features():
    from streamlit.testing.v1 import AppTest
    assert [c["url"] for c in CREATORS] == ["https://www.linkedin.com/in/23-muniraja-m", "https://www.linkedin.com/in/davidfernandes11",
                                            "https://www.linkedin.com/in/malavika-p-ranjith", "https://www.linkedin.com/in/anirudh-seshagiri"]
    assert [c["name"] for c in CREATORS] == ["Muniraja Meenatchi Sundaram", "David Fernandes", "Malavika P Ranjith", "Anirudh Seshagiri"]
    assert {f["title"] for f in ABOUT_FEATURES} >= {"Build my profile", "My portfolio", "Markets", "Portfolio manager", "Market Sentiment", "Learn & Ask AI", "Reviews & updates"}
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120).run()
    at.switch_page("views/about.py").run()
    assert not at.exception
    text = _page_text(at)
    assert "Meet the creators" in text and "What you can do here" in text and all(f["title"] in text for f in ABOUT_FEATURES)
    assert at.header[0].value == "Meet the creators"                                              # the creators are at the top

def test_nav_has_an_about_us_button_and_the_sidebar_starts_closed():
    from streamlit.testing.v1 import AppTest
    root = Path(__file__).resolve().parent.parent
    assert 'initial_sidebar_state="collapsed"' in (root / "app.py").read_text()
    at = AppTest.from_file(str(root / "app.py"), default_timeout=120).run()
    keys = {b.key for b in at.button}
    assert {"nav_home", "nav_profile", "nav_portfolio", "nav_markets", "nav_manager", "nav_sentiment", "nav_learn", "nav_reviews", "nav_about"} <= keys


def test_the_old_site_name_is_gone_and_the_new_one_is_used():
    from utils.config import APP_NAME
    old = "da" + "mm"                                                    # the earlier name, in pieces so this file stays clean
    app = Path(__file__).resolve().parent.parent
    assert APP_NAME == "Pennywise"
    files = [f for ext in ("*.py", "*.md", "*.svg", "*.html", "*.txt", "*.toml") for f in app.rglob(ext)
             if "__pycache__" not in f.parts and ".pytest_cache" not in f.parts]
    files += list((app.parent).glob("*.md"))
    found = [f.name for f in files if old in f.read_text(errors="ignore").lower()]
    assert not found, found
    for logo in ("logo.svg", "logo_dark.svg"):
        svg = (app / "assets" / logo).read_text()
        assert ">Pennywise</text>" in svg and 'aria-label="Pennywise beta"' in svg
    assert "pennywise_portfolio" in (app / "views" / "portfolio.py").read_text()


# ---------------------------------------------------------------------------------------------
# About us: creators' photos replace the initials blocks (a missing photo falls back to the initials)
# ---------------------------------------------------------------------------------------------
PHOTO_FILES = ["muniraja-m.jpg", "david-fernandes.jpg", "malavika-p-ranjith.jpg", "anirudh-seshagiri.jpg"]

def _about_cards(at):
    """(name, html) of each creator card on the rendered About page, in page order."""
    import re
    cards = [h.proto.body for h in at.get("html") if ">Creator<" in h.proto.body]
    return [(re.search(r"<h3[^>]*>(.*?)</h3>", c, re.S).group(1).strip(), c) for c in cards]

def _about_page(no_photos=False):
    """Render the About page; with no_photos=True every photo lookup returns None (as if the files were missing)."""
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120).run()
    if no_photos:
        with mock.patch("utils.photos.photo_data_uri", return_value=None):
            at.switch_page("views/about.py").run()
    else:
        at.switch_page("views/about.py").run()
    return at

def test_each_creator_has_a_photo_file_that_is_a_small_square_srgb_jpeg():
    import io
    from PIL import Image, ImageCms
    images = Path(__file__).resolve().parent.parent / "assets" / "images"
    assert [c["photo"] for c in CREATORS] == [f"about/{f}" for f in PHOTO_FILES]                 # same order as the names
    assert [c["initials"] for c in CREATORS] == ["MM", "DF", "MR", "AS"]                         # names, initials and links unchanged
    for creator in CREATORS:
        path = images / creator["photo"]
        assert path.is_file(), path
        assert path.stat().st_size < 150 * 1024, (path.name, path.stat().st_size)                # under 150 KB
        with Image.open(path) as im:
            assert im.format == "JPEG", (path.name, im.format)                                  # a real JPEG, not another format under a .jpg name
            assert im.size == (336, 336) and im.mode == "RGB", (path.name, im.size, im.mode)
            icc = im.info.get("icc_profile")
            if icc:                                                                              # if a profile is embedded it is sRGB
                assert "sRGB" in ImageCms.getProfileDescription(ImageCms.ImageCmsProfile(io.BytesIO(icc)))

def test_about_page_shows_the_photos_with_alt_text_names_and_links_in_order():
    assert CREATOR_PROGRAMME == "MSc. Financial Data Science, UCD"                           # the line under each name
    at = _about_page()
    assert not at.exception
    cards = _about_cards(at)
    assert [name for name, _ in cards] == [c["name"] for c in CREATORS]                         # the four names, in order
    for (name, html), creator in zip(cards, CREATORS):
        assert f'alt="Photo of {creator["name"]}"' in html and "data:image/jpeg;base64," in html
        assert "border-radius:50%" in html and "object-fit:cover" in html and "width:84px" in html and "height:84px" in html
        assert "Initials" not in html                                                            # the monogram is not shown when there is a photo
        assert html.index(creator["name"]) < html.index(CREATOR_PROGRAMME)                       # the programme line sits under the name
    links = [(b.proto.label, b.proto.url) for b in at.get("link_button")]
    assert links == [("LinkedIn profile", c["url"]) for c in CREATORS]                          # the four links, in the same order

def test_about_page_falls_back_to_the_initials_when_a_photo_is_missing():
    from utils.photos import photo_data_uri
    assert photo_data_uri("about/not-a-real-file.jpg", width=336) is None                       # the helper itself never raises
    at = _about_page(no_photos=True)
    assert not at.exception                                                                      # a missing photo never breaks the page
    cards = _about_cards(at)
    assert [name for name, _ in cards] == [c["name"] for c in CREATORS]                         # names still in order
    for (name, html), creator in zip(cards, CREATORS):
        assert f'aria-label="Initials {creator["initials"]}"' in html and "<img" not in html    # the initials block, no broken picture
        assert html.index(creator["name"]) < html.index(CREATOR_PROGRAMME)                       # the programme line is still under the name
    assert [b.proto.url for b in at.get("link_button")] == [c["url"] for c in CREATORS]         # links still in order


# ---------------------------------------------------------------------------------------------
# v2.1.2: a go-up button that appears when you reach the bottom of any page
# ---------------------------------------------------------------------------------------------
def test_site_script_has_a_go_up_button_that_takes_the_place_of_the_go_down_button_at_the_bottom():
    import re
    from utils import ui
    with mock.patch("utils.ui.st.html") as html:
        ui.site_script()
    script = html.call_args.args[0]
    assert "pennywise-scroll-btn" in script and "pennywise-top-btn" in script
    assert "'Scroll to the bottom of the page'" in script and "'Scroll to the top of the page'" in script
    assert "'↓'" in script and "'↑'" in script
    assert "btn.classList.toggle('hidden', left < 80)" in script                                  # ↓ hides within 80 px of the bottom
    assert "btnTop.classList.toggle('hidden', !(left < 80 && s.scrollTop > 80))" in script        # ↑ shows there, if there is page above
    assert "top: target(s)" in script and "s => 0" in script and "s => s.scrollHeight" in script  # ↑ goes to the top, ↓ to the bottom
    assert "prefers-reduced-motion" in script                                                     # no smooth scrolling for people who turn motion off
    inner = script.split("<script>", 1)[1].rsplit("</script>", 1)[0]
    assert not re.search(r"<[A-Za-z/!]", inner)                # Streamlit's sanitiser deletes a script that looks like it holds HTML tags

def test_both_scroll_buttons_share_one_look_and_one_hidden_style():
    from utils import ui
    with mock.patch("utils.ui.st.html") as html:
        ui.inject_css()
    css = html.call_args.args[0]
    assert "#pennywise-scroll-btn, #pennywise-top-btn {" in css and "position: fixed; right: 28px; bottom: 28px" in css   # the same spot
    assert "#pennywise-scroll-btn.hidden, #pennywise-top-btn.hidden {" in css
    assert "@media (prefers-reduced-motion: reduce) { #pennywise-scroll-btn, #pennywise-top-btn" in css


# ---------------------------------------------------------------------------------------------
# v2.1.3: the Pennywise logo (one file per theme), drawn by one helper on every page
# ---------------------------------------------------------------------------------------------
def test_both_logo_files_exist_and_the_helper_trims_and_scales_them():
    import base64, io
    from PIL import Image
    from utils import photos
    folder = Path(__file__).resolve().parent.parent / "assets" / "logo"
    for name in ("pennywise-logo-dark.png", "pennywise-logo-light.png"):
        with Image.open(folder / name) as im:
            assert im.size == (1024, 1024) and im.mode == "RGB"      # read by content: the supplied ".png" files hold JPEG data, and are never changed
    seen = {}
    for theme in ("dark", "light"):
        uri, aspect = photos.logo_data_uri(theme, 48)
        assert uri.startswith("data:image/png;base64,") and 1.0 < aspect < 1.5                   # empty margin trimmed: wider than tall
        with Image.open(io.BytesIO(base64.b64decode(uri.split(",", 1)[1]))) as im:
            assert im.height == 144 and abs(im.width / im.height - aspect) < 0.01                # 3x the 48 px it is shown at
        seen[theme] = uri
        icon = photos.logo_icon(theme)
        assert icon.size == (128, 128) and icon.mode == "RGB"                                    # a square, sharp tab icon
    assert seen["dark"] != seen["light"]                                                          # two different pictures
    import numpy as np
    for theme in ("dark", "light"):
        arr = np.asarray(photos.logo_icon(theme)).astype(int)
        background = np.median(np.array([arr[0, 0], arr[0, -1], arr[-1, 0], arr[-1, -1]]), axis=0)
        filled = (np.abs(arr - background).sum(axis=2) > 40)
        ys, xs = np.where(filled)
        assert (xs.max() - xs.min()) > 0.7 * 128 or (ys.max() - ys.min()) > 0.7 * 128           # the emblem fills most of the tile
    assert photos.logo_icon("light").getpixel((2, 2))[0] > 200 > photos.logo_icon("dark").getpixel((2, 2))[0]   # light tile vs dark tile
    assert photos.logo_data_uri("sepia", 48) is None and photos.logo_icon("sepia") is None       # unknown theme: None, never an error
    photos.logo_data_uri.cache_clear(); photos.logo_icon.cache_clear()
    with mock.patch.object(photos, "LOGO_DIR", Path("/no/such/folder")):
        assert photos.logo_data_uri("dark", 48) is None and photos.logo_icon("dark") is None     # missing file: None
    photos.logo_data_uri.cache_clear(); photos.logo_icon.cache_clear()

def test_show_logo_picks_the_logo_for_the_theme_at_the_size_of_the_place():
    from utils import ui, photos
    for theme in ("dark", "light"):
        for location, height in (("header", 48), ("sidebar", 36)):
            with mock.patch("utils.ui.current_theme", return_value=theme), mock.patch("utils.ui.st.html") as html:
                ui.show_logo(location)
            body = html.call_args.args[0]
            assert 'alt="Pennywise logo"' in body and f"height:{height}px;width:auto" in body    # fixed height, aspect ratio kept
            assert f'data-logo-theme="{theme}"' in body
            assert photos.logo_data_uri(theme, height)[0] in body                                # the logo of this theme, at this size
            other = "light" if theme == "dark" else "dark"
            assert photos.logo_data_uri(other, height)[0] not in body                            # never the other theme's logo
    with pytest.raises(ValueError):
        ui.show_logo("footer")
    with mock.patch("utils.ui.logo_data_uri", return_value=None), mock.patch("utils.ui.st.html") as html:
        ui.show_logo("header")                                                                   # missing file: the name as text, no broken image
    assert "Pennywise" in html.call_args.args[0] and "<img" not in html.call_args.args[0]

def test_theme_is_read_from_streamlit_and_the_tab_icon_follows_it():
    from utils import ui
    root = Path(__file__).resolve().parent.parent
    for kind, want in (("dark", "dark"), ("light", "light"), ("other", "light")):
        fake = mock.Mock(); fake.context.theme.type = kind
        with mock.patch("utils.ui.st", fake):
            assert ui.current_theme() == want
    broken = mock.Mock(); type(broken.context).theme = mock.PropertyMock(side_effect=AttributeError)
    with mock.patch("utils.ui.st", broken):
        assert ui.current_theme() == "light"                                                     # an older Streamlit: light logo, no crash
    with mock.patch("utils.ui.current_theme", return_value="dark"):
        dark_icon = ui.page_icon()
    with mock.patch("utils.ui.current_theme", return_value="light"):
        light_icon = ui.page_icon()
    assert dark_icon.size == light_icon.size == (128, 128) and dark_icon.tobytes() != light_icon.tobytes()
    with mock.patch("utils.ui.logo_icon", return_value=None):
        assert ui.page_icon() == ":material/explore:"                                            # missing file: the old icon
    assert "page_icon=page_icon()" in (root / "app.py").read_text()

def test_every_page_shows_the_header_and_sidebar_logo_with_alt_text():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120).run()
    for view in ("home", "profile", "portfolio", "markets", "manager", "sentiment", "learn", "reviews", "about"):
        if view != "home":
            at.switch_page(f"views/{view}.py").run()
        assert not at.exception, view
        logos = [h.proto.body for h in at.get("html") if 'alt="Pennywise logo"' in h.proto.body]
        assert sum("height:48px" in b for b in logos) == 1, view                                  # one header logo ...
        assert sum("height:36px" in b for b in logos) == 1, view                                  # ... and one sidebar logo
        assert len([h for h in at.sidebar.get("html") if 'alt="Pennywise logo"' in h.proto.body]) == 1, view


# ---------------------------------------------------------------------------------------------
# v2.1.4: a Reset button on the Portfolio manager (clears an uploaded file or the demo and its output)
# ---------------------------------------------------------------------------------------------
def _manager_at():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120)
    at.session_state["profile"] = {"name": "Sam", "age": 30, "gender": "Prefer not to say", "occupation": "Student",
                                   **po.goal_fields("Retirement", 1000, True, "Monthly", 100, 20000, date.today().year + 10)}
    at.session_state["result"] = score_answers(HIGHEST)
    at.run(); at.switch_page("views/manager.py").run()
    return at

def test_reset_button_clears_the_demo_and_its_output_and_the_sliders():
    at = _manager_at()
    assert not at.exception and not any(b.key == "manager_reset" for b in at.button)             # nothing loaded: nothing to reset
    assert any(i.value == "Upload a file or create a demo to get started." for i in at.info)
    at.slider(key="manager_months_0").set_value(24).run()                                         # change the demo slider first
    next(b for b in at.button if b.label == "Create demo portfolio").click().run()
    assert not at.exception and "loaded_record" in at.session_state                              # the demo is shown ...
    assert any("Level" in h.value for h in at.header) and at.slider(key="manager_threshold_0")
    at.slider(key="manager_threshold_0").set_value(8.0).run()
    reset = next(b for b in at.button if b.key == "manager_reset")                               # ... with a Reset button above the output
    assert reset.label.endswith("Reset")
    reset.click().run()
    assert not at.exception
    assert "loaded_record" not in at.session_state and "upload_id" not in at.session_state and "upload_error" not in at.session_state
    assert any(i.value == "Upload a file or create a demo to get started." for i in at.info)    # back to the starting screen
    assert not any("Level" in h.value for h in at.header) and not any(m.label == "Largest drift" for m in at.metric)   # no output left
    assert not any(b.key == "manager_reset" for b in at.button)                                  # and no button to press
    assert at.slider(key="manager_months_1").value == 12                                          # the demo slider is back at 12 months
    next(b for b in at.button if b.label == "Create demo portfolio").click().run()               # a new demo can be made straight away
    assert not at.exception and at.slider(key="manager_threshold_1").value == 5.0                # (the rebalance slider is back at 5 points)

def test_reset_button_also_clears_an_upload_error_and_the_helper_bumps_the_revision():
    at = _manager_at()
    at.session_state["upload_id"] = "abc"
    at.session_state["upload_error"] = "This JSON file couldn't be read."                         # no file, no demo, only an error message
    at.run()
    assert not at.exception and any(b.key == "manager_reset" for b in at.button)                 # an error message alone is enough for the button
    next(b for b in at.button if b.key == "manager_reset").click().run()
    assert "upload_id" not in at.session_state and "upload_error" not in at.session_state
    assert at.session_state["manager_rev"] == 1 and not any(b.key == "manager_reset" for b in at.button)
    from utils import ui
    assert ui.MANAGER_STATE == ("loaded_record", "upload_id", "upload_error")                    # what the Reset button forgets
