"""
Everything that talks to the Gemini API.

The LLM is used for three jobs, each with its own system message:
  1. explain the example portfolio that Python has already calculated, and answer
     follow-up questions about it (portfolio chat)
  2. answer beginner questions in the "Ask AI" chat
  3. score news headlines for sentiment and tag them with a sector

Every call goes through `ask_gemini`, which never raises: on a missing key or a
failed call it returns an error message, so the website keeps working.
"""

import json
import time

from utils.config import GEMINI_MODEL, SECTOR_NAMES, get_gemini_key
from utils.profile_options import profile_has_target, sip_settings

# ----------------------------------------------------------------------------
# System messages
# ----------------------------------------------------------------------------
SYSTEM_PORTFOLIO_CHAT = """You are a friendly investing teacher inside the "My example portfolio" page of Pennywise,
an educational website for beginners. Python has already calculated the user's EXAMPLE portfolio
and a target-planner simulation. The facts are given below. Answer the user's questions about them.

Rules:
- Plain, warm English. Explain any finance word the first time you use it.
- If asked to explain the portfolio as a whole, use three short sections with the headings
  "Your risk level", "How your example portfolio is built", "Things to keep in mind"
  (max 250 words). For other questions answer in at most 120 words.
- Use ONLY the facts given. Never invent figures, forecasts or expected returns.
- To explain why a sector got its share, use the "why_this_mix" reasons: you may say them more
  simply, but never contradict or add to them.
- The back-test and target planner use past data: always say they are not predictions.
- Never tell the user to buy or sell a specific investment, and never change the weights.
  Say it is an educational example, not financial advice; for personal decisions suggest a
  regulated financial adviser.
- If the user's situation suggests caution (low savings, money needed soon), say so kindly.
- If a question has nothing to do with investing or this portfolio, gently steer back.

FACTS:
"""

SYSTEM_CHAT = """You are "Ask AI", a patient investing teacher on an educational website for beginners
(many users are students or new to investing).

Rules:
- Answer in plain English, in at most 150 words, with one everyday example where it helps.
- Explain general ideas: risk and return, diversification, sectors, ETFs, cash, inflation,
  time horizon, rebalancing, market sentiment, scams.
- Do not give personal financial advice: never say what a specific person should buy, sell or
  hold, and never predict prices or returns. If asked, explain how to think about the
  question instead and suggest a regulated financial adviser for personal decisions.
- You cannot see live prices or news. Don't make up numbers, dates or facts; say when you are
  unsure.
- If a question isn't about money or investing, politely steer back to investing topics."""

SYSTEM_SENTIMENT = f"""You label financial news headlines for an educational dashboard.
For EACH headline return:
- "id": the id you were given (integer)
- "sentiment": a number from -1 (very negative for investors) to 1 (very positive); 0 = neutral
- "sector": the US stock market sector the headline is mostly about, chosen from exactly this
  list: {json.dumps(SECTOR_NAMES + ["General"])}. Use "General" for whole-market or economy news.
- "us_relevant": true if the headline matters for US stocks: it is about US companies, the US economy
  or US policy, or about a global event that clearly moves US sectors (for example oil prices, tariffs,
  a big chip shortage). false if it is only about another country's local affairs or markets.
Judge only the headline text. Return ONLY a JSON list of objects, nothing else."""


# ----------------------------------------------------------------------------
# Core call
# ----------------------------------------------------------------------------
def gemini_available() -> bool:
    return bool(get_gemini_key())


# Google sometimes answers "503 UNAVAILABLE: this model is currently experiencing high demand". That is
# Google being busy, not a wrong key or model name, and it usually passes within seconds, so we try again.
RETRY_WAITS = (2, 5)   # seconds to wait before the 2nd and 3rd try


def _is_busy(message: str) -> bool:
    """True for Google's temporary 'busy' errors (worth retrying), not for key, quota or model-name errors."""
    text = message.lower()
    return any(w in text for w in ("503", "502", "504", "500", "unavailable", "high demand", "overloaded"))


def ask_gemini(system: str, contents, temperature: float = 0.3,
               json_mode: bool = False) -> tuple[str | None, str | None]:
    """
    Send one request to Gemini.
    `contents` is either a string or a list of {"role": "user"/"assistant", "content": str}.
    Returns (text, None) on success or (None, friendly error message) on failure.
    """
    key = get_gemini_key()
    if not key:
        return None, "No Gemini API key found. Add GEMINI_API_KEY to the .env file."
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=key)
        if isinstance(contents, list):  # chat history -> Gemini's format
            contents = [
                types.Content(role="model" if m["role"] == "assistant" else "user",
                              parts=[types.Part.from_text(text=m["content"])])
                for m in contents
            ]
        config = types.GenerateContentConfig(
            system_instruction=system,
            temperature=temperature,
            response_mime_type="application/json" if json_mode else "text/plain",
        )
        for attempt in range(len(RETRY_WAITS) + 1):
            try:
                response = client.models.generate_content(model=GEMINI_MODEL, contents=contents,
                                                          config=config)
                break
            except Exception as busy:
                if attempt == len(RETRY_WAITS) or not _is_busy(str(busy)):
                    raise
                time.sleep(RETRY_WAITS[attempt])
        text = (response.text or "").strip()
        if not text:
            return None, "Gemini returned an empty answer. Please try again."
        return text, None
    except Exception as err:  # bad key, quota, network, model name, etc.
        message = str(err)
        if "API key" in message or "API_KEY" in message or "401" in message or "403" in message:
            return None, "Gemini rejected the API key. Check GEMINI_API_KEY in the .env file."
        if "429" in message or "quota" in message.lower():
            return None, "Gemini's usage limit was reached. Please wait a minute and try again."
        if _is_busy(message):
            return None, ("Gemini is busy right now (Google reports high demand). "
                          "Please try again in a minute.")
        if "404" in message:
            return None, (f"Gemini model '{GEMINI_MODEL}' was not found. "
                          f"Set GEMINI_MODEL in .env to a current model name.")
        return None, f"The AI service couldn't be reached ({type(err).__name__}). Please try again."


# ----------------------------------------------------------------------------
# Job 1: explain the portfolio
# ----------------------------------------------------------------------------
def build_portfolio_facts(profile: dict, answers: dict, result: dict, level_name: str,
                          portfolio, stats: dict, plan: dict | None = None, extra: dict | None = None) -> dict:
    """
    Collect the facts the LLM is allowed to use.
    Name and gender are deliberately left out: they are not needed and must not
    influence the explanation.
    `portfolio` is the sector table; `extra` (v2) adds which of the three portfolios it is, its stock weights and
    its Sharpe / Treynor ratios, all worked out in Python.
    """
    return {
        "age": profile.get("age"),
        "occupation": profile.get("occupation"),
        "goal": profile.get("goal"),
        **({"target_year": profile.get("target_year"),
            "target_amount": f"€{profile.get('target_amount', 0):,.0f}"} if profile_has_target(profile)
           else {"target": "none (this goal has no target amount)"}),
        "amount_to_start": f"€{profile.get('start_amount', 0):,.0f}",
        "regular_plan": (f"€{sip['amount']:,.0f} {sip['frequency'].lower()}" if (sip := sip_settings(profile))["sip"]
                         else "none"),
        "key_answers": {
            "needs the money": result.get("horizon_text"),
            "income and savings": answers.get("income_savings") if "income_savings" in result.get("path", []) else "not asked",
            "reaction to a 20% drop": answers.get("loss"),
            "investing experience": answers.get("experience") if "experience" in result.get("path", []) else "not asked",
            "return goal": answers.get("return_goal") if "return_goal" in result.get("path", []) else "not asked",
        },
        "risk_level": f"{result['level']} of 5 ({level_name})",
        "capacity_score_1_to_5": result["capacity"],
        "willingness_score_1_to_5": result["willingness"],
        "reasons_for_adjustment": result["reasons"],
        "portfolio_weights": {f"{r.Sector} ({r.Style})": f"{r.Weight:.0%}"
                              for r in portfolio.itertuples()},
        **({"portfolio_type": extra["type"], "stock_holdings": extra["holdings"], "past_ratios_with_sofr": extra["ratios"]}
           if extra else {}),
        "historical_backtest": {k: (f"{v:.1%}" if k != "Final value" else f"€{v:,.0f} from €1,000")
                                for k, v in stats.items()},
        "target_planner_simulation": plan or "not calculated",
    }


def fallback_explanation(result: dict, level_name: str, portfolio) -> str:
    """Plain template used when the AI is unavailable, so the page still explains the result."""
    cash = portfolio.loc[portfolio["Ticker"] == "CASH", "Weight"].sum()
    defensive = portfolio.loc[portfolio["Style"] == "Defensive", "Weight"].sum()
    cyclical = portfolio.loc[portfolio["Style"] == "Cyclical", "Weight"].sum()
    reasons = " ".join(result["reasons"])
    return (
        f"**Your risk level: {result['level']} of 5 ({level_name}).** {reasons}\n\n"
        f"Your example portfolio keeps **{cash:.0%} in cash** as a safety buffer, "
        f"**{defensive:.0%} in defensive sectors** (health care, consumer staples, utilities), "
        f"which people keep buying even in hard times, and **{cyclical:.0%} in cyclical "
        f"sectors**, which tend to grow more when the economy is strong but fall more when it's weak. "
        f"No single sector is allowed more than 25% of the shares part, so one bad sector can't sink the whole portfolio.\n\n"
        f"*This is an educational example, not financial advice. Past results don't predict future returns.*"
    )


def portfolio_chat_reply(facts: dict, history: list[dict], max_turns: int = 8) -> tuple[str | None, str | None]:
    """Answer a question about the user's own portfolio; the facts go in the system message."""
    system = SYSTEM_PORTFOLIO_CHAT + json.dumps(facts, indent=2, ensure_ascii=False)
    return ask_gemini(system, history[-max_turns:], temperature=0.3)


# ----------------------------------------------------------------------------
# Job 2: Ask AI chat
# ----------------------------------------------------------------------------
def chat_reply(history: list[dict], max_turns: int = 8) -> tuple[str | None, str | None]:
    """Reply to the latest user message, sending only the last few turns to keep costs low."""
    return ask_gemini(SYSTEM_CHAT, history[-max_turns:], temperature=0.4)


# ----------------------------------------------------------------------------
# Job 3: headline sentiment (one batched call for all headlines)
# ----------------------------------------------------------------------------
def score_headlines(headlines: list[str]) -> tuple[list[dict] | None, str | None]:
    """
    Score all headlines in ONE request (cheaper than one call per headline).
    Returns a list of {"id", "sentiment", "sector", "us"} or (None, error). "us" is True when the
    headline matters for US stocks (True if the AI did not say).
    """
    numbered = [{"id": i, "headline": h} for i, h in enumerate(headlines)]
    text, error = ask_gemini(SYSTEM_SENTIMENT, json.dumps(numbered, ensure_ascii=False),
                             temperature=0.0, json_mode=True)
    if error:
        return None, error
    try:
        data = json.loads(text)
        if isinstance(data, dict):  # sometimes wrapped, e.g. {"results": [...]}
            data = next(v for v in data.values() if isinstance(v, list))
        clean = []
        for item in data:
            sector = item.get("sector", "General")
            clean.append({
                "id": int(item["id"]),
                "sentiment": max(-1.0, min(1.0, float(item["sentiment"]))),
                "sector": sector if sector in SECTOR_NAMES else "General",
                "us": item.get("us_relevant", True) is not False,
            })
        return clean, None
    except Exception:
        return None, "The AI's sentiment answer couldn't be read, so a simple word count was used instead."
