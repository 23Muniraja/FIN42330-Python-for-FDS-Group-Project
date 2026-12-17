"""
The 10-question risk and return questionnaire, and the scoring rules.

Questions 1-5 measure risk CAPACITY (how much risk the user can afford).
Questions 6-10 measure risk WILLINGNESS (how much risk the user is comfortable with)
and the return goal.

Scoring is done here in plain Python, not by the LLM, so the same answers
always give the same result.
"""

import math

INTRO_TEXT = (
    "These 10 questions take about 3 minutes. There are no right or wrong answers. "
    "They help us understand **how long your money can stay invested**, "
    "**how you feel about ups and downs**, and **what you're hoping for**. "
    "We use your answers to build an *educational* example portfolio. "
    "This isn't financial advice, and your answers are deleted when you close the site."
)

# Each question: id, part, text, type ("choice" or "slider"), options [(label, score)]
QUESTIONS = [
    # ---------------- Part 1: your situation (capacity) ----------------
    {
        "id": "q1", "part": "capacity",
        "text": "When do you expect to need most of this money?",
        "type": "choice",
        "options": [("Within 1 year", 1), ("1–3 years", 2), ("3–5 years", 3),
                    ("5–10 years", 4), ("More than 10 years", 5)],
    },
    {
        "id": "q2", "part": "capacity",
        "text": "If you lost your income tomorrow, how long could your savings cover your living costs?",
        "type": "choice",
        "options": [("I have no savings set aside", 1), ("Less than 1 month", 2),
                    ("1–3 months", 3), ("3–6 months", 4), ("More than 6 months", 5)],
    },
    {
        "id": "q3", "part": "capacity",
        "text": "How steady is your income?",
        "type": "choice",
        "options": [("I don't have a regular income right now", 1),
                    ("It changes a lot from month to month", 2),
                    ("Fairly steady (e.g. part-time or a contract)", 3),
                    ("Very steady (e.g. permanent job)", 5)],
    },
    {
        "id": "q4", "part": "capacity",
        "text": "What share of your total savings is this money?",
        "type": "choice",
        "options": [("Almost all of it (75%+)", 1), ("About half to three-quarters", 2),
                    ("About a quarter to a half", 3), ("Less than a quarter", 5)],
    },
    {
        "id": "q5", "part": "capacity",
        "text": "How likely is it that you'll need to take some of this money out early?",
        "type": "choice",
        "options": [("Very likely", 1), ("Possibly", 3), ("Very unlikely", 5)],
    },
    # ---------------- Part 2: how you feel about risk (willingness) ----------------
    {
        "id": "q6", "part": "willingness",
        "text": "Your investment drops 20% in one month. What would you most likely do?",
        "type": "choice",
        "options": [("Sell everything to stop the losses", 1), ("Sell some of it", 2),
                    ("Do nothing and wait", 4), ("Invest more while prices are low", 5)],
    },
    {
        "id": "q7", "part": "willingness",
        "text": "On a scale of 1 to 5, how comfortable are you with your money going up and down in value?",
        "type": "slider",
        "help": "1 = \"It would keep me up at night\" … 5 = \"I don't mind at all\"",
        "options": [],
    },
    {
        "id": "q8", "part": "willingness",
        "text": "Which of these example portfolios would you pick?",
        "type": "choice",
        "help": "Hypothetical numbers for illustration only. They are not predictions.",
        "options": [("A: best year +4%, worst year −2%", 1),
                    ("B: best year +8%, worst year −8%", 2),
                    ("C: best year +15%, worst year −18%", 4),
                    ("D: best year +25%, worst year −32%", 5)],
    },
    {
        "id": "q9", "part": "willingness",
        "text": "How much investing have you done before?",
        "type": "choice",
        "options": [("None at all", 1), ("I've read about it but never invested", 2),
                    ("I've invested a little (e.g. an app or a fund)", 3),
                    ("I invest regularly and understand the ups and downs", 5)],
    },
    # ---------------- Part 3: return goal ----------------
    {
        "id": "q10", "part": "willingness",
        "text": "Which of these sounds most like what you want from this money?",
        "type": "choice",
        "options": [("Keep it safe, even if it barely grows", 1),
                    ("Grow a little faster than prices rise (inflation)", 2),
                    ("Steady growth with some ups and downs", 3),
                    ("Strong growth, and I accept bigger swings", 4),
                    ("As much growth as possible, and big losses along the way are OK", 5)],
    },
]

PART_TITLES = {
    "q1": "Part 1 – Your situation",
    "q6": "Part 2 – How you feel about risk",
    "q10": "Part 3 – Your return goal",
}

# Time-horizon cap: score on Q1 -> highest risk level allowed
HORIZON_CAP = {1: 1, 2: 2, 3: 3, 4: 5, 5: 5}

MISMATCH_GAP = 1.5  # explain the result when capacity and willingness differ this much


def option_score(question: dict, answer) -> int:
    """Turn one answer (a label, or a number for the slider) into its 1-5 score."""
    if question["type"] == "slider":
        return int(answer)
    for label, score in question["options"]:
        if label == answer:
            return score
    raise ValueError(f"Unknown answer '{answer}' for {question['id']}")


def round_half_up(x: float) -> int:
    """Round 2.5 -> 3 (Python's round() would give 2)."""
    return int(math.floor(x + 0.5))


def score_answers(answers: dict) -> dict:
    """
    Score a complete set of answers.

    Steps:
      1. capacity    = average score of Q1-Q5
      2. willingness = average score of Q6-Q10
      3. level       = the lower of the two, rounded to 1-5
      4. the time horizon (Q1) caps the level
    Returns a dict with all the numbers plus plain-English reasons.
    """
    missing = [q["id"] for q in QUESTIONS if answers.get(q["id"]) is None]
    if missing:
        raise ValueError(f"Unanswered questions: {', '.join(missing)}")

    scores = {q["id"]: option_score(q, answers[q["id"]]) for q in QUESTIONS}
    capacity = sum(scores[q["id"]] for q in QUESTIONS if q["part"] == "capacity") / 5
    willingness = sum(scores[q["id"]] for q in QUESTIONS if q["part"] == "willingness") / 5

    uncapped = min(max(round_half_up(min(capacity, willingness)), 1), 5)
    cap = HORIZON_CAP[scores["q1"]]
    level = min(uncapped, cap)

    reasons = []
    if willingness - capacity >= MISMATCH_GAP:
        reasons.append(
            "You're comfortable with risk, but your situation (savings, income or "
            "how soon you need the money) suggests caution, so we've used the safer level."
        )
    elif capacity - willingness >= MISMATCH_GAP:
        reasons.append(
            "Your situation could handle more risk, but you told us big swings would "
            "worry you, so we've matched the level to your comfort."
        )
    if level < uncapped:
        reasons.append(
            f"We've set your risk level lower because you'll need this money soon "
            f"(\"{answers['q1']}\"). Money needed in the near future has less time "
            f"to recover from a fall."
        )

    return {
        "scores": scores,
        "capacity": round(capacity, 2),
        "willingness": round(willingness, 2),
        "uncapped_level": uncapped,
        "horizon_cap": cap,
        "level": level,
        "reasons": reasons,
    }


# ----------------------------------------------------------------------------
# Plain-English explanations shown behind the "i" button on each question
# ----------------------------------------------------------------------------
EXPLANATIONS = {
    "q1": {
        "why": "How soon you need the money is the biggest factor in how much risk makes sense. "
               "Markets can fall, and recovering takes time.",
        "options": {
            "Within 1 year": "Money for something very soon. A fall might not recover in time, so safety matters most.",
            "1–3 years": "A short time. Only small ups and downs make sense.",
            "3–5 years": "A medium time. Some ups and downs are fine, but a big fall near the end could still hurt.",
            "5–10 years": "A fairly long time. There's usually time to recover from a fall.",
            "More than 10 years": "A long time. Short-term falls matter less because there are many years to recover.",
        },
    },
    "q2": {
        "why": "An emergency fund means a surprise bill won't force you to sell investments at a bad moment.",
        "options": {
            "I have no savings set aside": "Any surprise cost might force you to sell investments, maybe at a loss.",
            "Less than 1 month": "A very small cushion.",
            "1–3 months": "Some cushion, a reasonable start.",
            "3–6 months": "A solid safety net.",
            "More than 6 months": "A strong safety net, so you can leave investments alone in hard times.",
        },
    },
    "q3": {
        "why": "A steady income lets you keep paying your bills (and saving) without touching your investments when markets fall.",
        "options": {
            "I don't have a regular income right now": "You may need your savings for living costs, so less risk is safer.",
            "It changes a lot from month to month": "Some months may be tight, so you might need to dip into savings.",
            "Fairly steady (e.g. part-time or a contract)": "Mostly predictable, with some uncertainty.",
            "Very steady (e.g. permanent job)": "Reliable income, so you can usually ride out a market fall.",
        },
    },
    "q4": {
        "why": "If this money is most of what you have, a loss would hurt a lot more.",
        "options": {
            "Almost all of it (75%+)": "Losing part of it would affect your whole financial life, so take care.",
            "About half to three-quarters": "A big share of your savings.",
            "About a quarter to a half": "A meaningful amount, but you have other savings too.",
            "Less than a quarter": "A small part of your savings, so a fall would be easier to handle.",
        },
    },
    "q5": {
        "why": "Taking money out early can mean selling just after a fall and turning a temporary dip into a real loss.",
        "options": {
            "Very likely": "You may need to sell at a bad time, so lower risk is safer.",
            "Possibly": "There's some chance you'll need it early.",
            "Very unlikely": "You can probably leave it invested through ups and downs.",
        },
    },
    "q6": {
        "why": "How you'd actually react matters. Selling in a panic is one of the most common ways people lose money.",
        "options": {
            "Sell everything to stop the losses": "You'd lock in the loss. A calmer mix may stop you getting to this point.",
            "Sell some of it": "A cautious reaction; a gentler mix may suit you.",
            "Do nothing and wait": "You'd give prices time to recover, a common long-term approach.",
            "Invest more while prices are low": "You see falls as a chance to buy cheaper, which suits people very comfortable with risk.",
        },
    },
    "q7": {
        "why": "Your gut feeling about watching your balance move up and down from week to week.",
        "options": {
            "1": "Very uncomfortable: drops would really worry you.",
            "3": "In the middle: you'd notice, but you wouldn't panic.",
            "5": "Relaxed: day-to-day moves don't bother you.",
        },
    },
    "q8": {
        "why": "Bigger possible gains usually come with bigger possible losses. These made-up examples show that trade-off.",
        "options": {
            "A: best year +4%, worst year −2%": "Small ups and downs, small growth.",
            "B: best year +8%, worst year −8%": "Moderate ups and downs.",
            "C: best year +15%, worst year −18%": "More growth possible, but a bad year could lose almost a fifth.",
            "D: best year +25%, worst year −32%": "The most growth possible, but a bad year could lose about a third.",
        },
    },
    "q9": {
        "why": "People who have seen markets go up and down before are often calmer during a fall.",
        "options": {
            "None at all": "Completely new, which is perfectly fine. This site is built for you.",
            "I've read about it but never invested": "You know some ideas but haven't felt a real fall yet.",
            "I've invested a little (e.g. an app or a fund)": "Some real experience with small amounts.",
            "I invest regularly and understand the ups and downs": "You've seen markets move and know what to expect.",
        },
    },
    "q10": {
        "why": "Your return goal: what you hope this money will do for you.",
        "options": {
            "Keep it safe, even if it barely grows": "Protecting the money comes first, even if rising prices slowly eat into it.",
            "Grow a little faster than prices rise (inflation)": "Keep your money's buying power, with low risk.",
            "Steady growth with some ups and downs": "A balance between growth and stability.",
            "Strong growth, and I accept bigger swings": "Growth matters more than a smooth ride.",
            "As much growth as possible, and big losses along the way are OK": "You accept large falls for the chance of the highest growth.",
        },
    },
}
