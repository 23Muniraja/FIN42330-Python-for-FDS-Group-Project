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
