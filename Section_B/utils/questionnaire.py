"""
The risk questionnaire (v2: a flow where each question depends on the earlier answers) and the scoring rules.

Flow (see question_path):
  1. Goal: asked on the goal card, not here.
  2. Time horizon: worked out from the target year when the goal has one (house, education, retirement);
     asked ("When do you expect to need most of this money?") for the other two goals.
       short = under 1 year   medium = 1-3 years   long = 3 years or more
  3. Experience: long horizon only. It only changes which loss question is shown; it is not scored.
  4. Loss reaction: short horizon -> a short question; medium horizon -> the plain question;
     long horizon -> the plain question for "no experience", the detailed one for "some" / "experienced".
  5. Income and savings: only when the loss answer shows LOW tolerance (the first two options).
  6. Long horizon only: comfort with ups and downs, example portfolios, and the return goal.

Scoring, per path (every score is 1 to 5):
  capacity    = the time-horizon score, or the average of the time-horizon score and the income-and-savings
                score when that question was asked
  willingness = the loss-reaction score (short and medium paths), or the average of the loss-reaction,
                comfort, example-portfolio and return-goal scores (long path)
  level       = the lower of the two, rounded to 1-5, then capped by the time horizon.
Questions that are not on the path for the current answers are ignored, even if they were answered before.

The wording is written by the project group (it was approved on 18 Dec 2026). Scoring is plain Python, not the AI,
so the same answers always give the same result.
"""

import math
from datetime import date

INTRO_TEXT = (
    "You'll get between 2 and 7 questions, depending on your answers. They take about 2 minutes, and there are "
    "no right or wrong answers. They help us understand **how long your money can stay invested** and "
    "**how you feel about ups and downs**. "
    "We use your answers to build an *educational* example portfolio. "
    "This isn't financial advice, and your answers are deleted when you close the site."
)

SHORT, MEDIUM, LONG = "short", "medium", "long"     # time-horizon buckets
LOW_TOLERANCE_MAX_SCORE = 2                         # the first two loss options mean "would take money out"

# Time horizon: the options are scored 1-5 and fall in a bucket
HORIZON_Q = {
    "id": "horizon", "part": "capacity", "type": "choice",
    "text": "When do you expect to need most of this money?",
    "options": [("Within 1 year", 1), ("1–3 years", 2), ("3–5 years", 3), ("5–10 years", 4),
                ("More than 10 years", 5)],
}
BUCKET_OF_SCORE = {1: SHORT, 2: MEDIUM, 3: LONG, 4: LONG, 5: LONG}

EXPERIENCE_Q = {
    "id": "experience", "part": "willingness", "type": "choice",
    "text": "How much investing have you done before?",
    "options": [("None. I'm new to investing", 1), ("A little, for example an app or a fund", 3),
                ("A lot. I invest regularly", 5)],
}

LOSS_SHORT = {
    "id": "loss", "part": "willingness", "type": "choice", "variant": "short",
    "text": "You need this money soon. If its value fell by 20% next month, what would you most likely do?",
    "options": [("Take all of it out to stop the loss", 1), ("Take some of it out", 2), ("Leave it and wait", 4)],
}
LOSS_PLAIN = {
    "id": "loss", "part": "willingness", "type": "choice", "variant": "plain",
    "text": ("Imagine you invest €1,000. A month later it is worth €800, a fall of 20%. "
             "What would you most likely do?"),
    "options": [("Take it all out, so I don't lose more (I'd get €800 back)", 1),
                ("Take half out and leave half in", 2),
                ("Leave it and wait for prices to recover", 4),
                ("Add more money while prices are lower", 5)],
}
LOSS_DETAILED = {
    "id": "loss", "part": "willingness", "type": "choice", "variant": "detailed",
    "text": ("Your investments fall 20% in one month, the news is gloomy, and nobody knows when prices will "
             "recover. What would you most likely do?"),
    "options": [("Move everything to cash", 1),
                ("Move part of it to cash to lower the risk", 2),
                ("Leave it as it is and keep to my plan", 4),
                ("Keep to my plan and add new money while prices are lower", 5)],
}
INCOME_Q = {
    "id": "income_savings", "part": "capacity", "type": "choice",
    "text": "Which sentence fits your income and your savings best?",
    "options": [("I have no regular income and little or no savings set aside", 1),
                ("My income changes a lot, and I have saved less than 3 months of living costs", 2),
                ("My income is fairly steady, and I have saved 1–3 months of living costs", 3),
                ("My income is steady, and I have saved 3–6 months of living costs", 4),
                ("My income is steady, and I have saved more than 6 months of living costs", 5)],
}
COMFORT_Q = {
    "id": "comfort", "part": "willingness", "type": "slider",
    "text": "On a scale of 1 to 5, how comfortable are you with your money going up and down in value?",
    "help": "1 = \"It would keep me up at night\" … 5 = \"I don't mind at all\"",
    "options": [],
}
PORTFOLIOS_Q = {
    "id": "portfolios", "part": "willingness", "type": "choice",
    "text": "Which of these example portfolios would you pick?",
    "help": "Hypothetical numbers for illustration only. They are not predictions.",
    "options": [("A: best year +4%, worst year −2%", 1), ("B: best year +8%, worst year −8%", 2),
                ("C: best year +15%, worst year −18%", 4), ("D: best year +25%, worst year −32%", 5)],
}
RETURN_GOAL_Q = {
    "id": "return_goal", "part": "willingness", "type": "choice",
    "text": "Which of these sounds most like what you want from this money?",
    "options": [("Keep it safe, even if it barely grows", 1),
                ("Grow a little faster than prices rise (inflation)", 2),
                ("Steady growth with some ups and downs", 3),
                ("Strong growth, and I accept bigger swings", 4),
                ("As much growth as possible, and big losses along the way are OK", 5)],
}

# Every question the flow can show (used for the explanations and to find a question by id and variant)
ALL_QUESTIONS = [HORIZON_Q, EXPERIENCE_Q, LOSS_SHORT, LOSS_PLAIN, LOSS_DETAILED, INCOME_Q, COMFORT_Q,
                 PORTFOLIOS_Q, RETURN_GOAL_Q]

PART_TITLES = {"capacity": "Your situation", "willingness": "How you feel about risk"}

# Time-horizon cap: horizon score -> highest risk level allowed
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


def is_answered(question: dict, answers: dict) -> bool:
    """True if there is a valid answer for THIS question (an answer to another wording does not count)."""
    value = answers.get(question["id"])
    if value is None:
        return False
    if question["type"] == "slider":
        return isinstance(value, (int, float)) and 1 <= value <= 5
    return value in [label for label, _ in question["options"]]


def round_half_up(x: float) -> int:
    """Round 2.5 -> 3 (Python's round() would give 2)."""
    return int(math.floor(x + 0.5))


# ----------------------------------------------------------------------------
# The flow
# ----------------------------------------------------------------------------
def horizon_from_target_year(target_year: int, this_year: int | None = None) -> tuple[str, int]:
    """(bucket, score 1-5) from a target year: 1 year or less = short, 2-3 years = medium, 4 or more = long."""
    years = int(target_year) - (this_year or date.today().year)
    if years <= 1:
        return SHORT, 1
    if years <= 3:
        return MEDIUM, 2
    return LONG, (3 if years <= 5 else 4 if years <= 10 else 5)


def target_year_of(profile: dict | None):
    """The target year if this goal has a target, else None (these goals are asked for their time horizon)."""
    from utils.profile_options import profile_has_target
    return int(profile["target_year"]) if profile_has_target(profile) else None


def question_path(profile: dict | None, answers: dict, assume_longest: bool = False,
                  this_year: int | None = None) -> list[dict]:
    """
    The questions that apply for these answers, in order. The list stops at the first question that has no
    answer yet (that is the next one to ask). With assume_longest, a missing answer is assumed to lead to the
    longest path, which gives the largest number of questions still possible (for the piggy bank).
    """
    path = []

    def ask(question, default_score=None):
        """Add the question; return its answer's score, or None when not answered (and not assumed)."""
        path.append(question)
        if is_answered(question, answers):
            return option_score(question, answers[question["id"]])
        return default_score if assume_longest else None

    year = target_year_of(profile)
    if year is not None:
        bucket, h_score = horizon_from_target_year(year, this_year)
    else:
        h_score = ask(HORIZON_Q, 5)
        if h_score is None:
            return path
        bucket = BUCKET_OF_SCORE[h_score]

    if bucket == SHORT:
        loss_q = LOSS_SHORT
    elif bucket == MEDIUM:
        loss_q = LOSS_PLAIN
    else:
        experience = ask(EXPERIENCE_Q, 3)
        if experience is None:
            return path
        loss_q = LOSS_PLAIN if experience == 1 else LOSS_DETAILED

    loss = ask(loss_q, 1)
    if loss is None:
        return path
    if loss <= LOW_TOLERANCE_MAX_SCORE:
        if ask(INCOME_Q, 1) is None:
            return path
    if bucket == LONG:
        for q in (COMFORT_Q, PORTFOLIOS_Q, RETURN_GOAL_Q):
            if ask(q, 3) is None:
                return path
    return path


def answered_path(profile: dict | None, answers: dict, this_year: int | None = None) -> tuple[list[dict], bool]:
    """(the questions on the path so far, whether the last one is answered, i.e. the path is complete)."""
    path = question_path(profile, answers, this_year=this_year)
    complete = bool(path) and is_answered(path[-1], answers) and \
        len(question_path(profile, answers, assume_longest=True, this_year=this_year)) == len(path)
    return path, complete


def expected_total(profile: dict | None, answers: dict, this_year: int | None = None) -> int:
    """How many questions there will be at most, given what is answered so far (for the piggy bank)."""
    path, complete = answered_path(profile, answers, this_year)
    return len(path) if complete else len(question_path(profile, answers, True, this_year))


# ----------------------------------------------------------------------------
# Scoring
# ----------------------------------------------------------------------------
def score_answers(answers: dict, profile: dict | None = None, this_year: int | None = None) -> dict:
    """
    Score the answers on the path for this profile. Returns the scores plus plain-English reasons.
    Raises ValueError if a question on the path has no answer.
    """
    path, complete = answered_path(profile, answers, this_year)
    if not complete:
        missing = [q["id"] for q in path if not is_answered(q, answers)] or ["(next question)"]
        raise ValueError(f"Unanswered questions: {', '.join(missing)}")

    scores = {q["id"]: option_score(q, answers[q["id"]]) for q in path if q["id"] in answers}
    year = target_year_of(profile)
    if year is not None:
        bucket, h_score = horizon_from_target_year(year, this_year)
        horizon_text = f"by {year}"
    else:
        h_score = scores["horizon"]
        bucket = BUCKET_OF_SCORE[h_score]
        horizon_text = answers["horizon"]
    ids = [q["id"] for q in path]

    capacity_parts = [h_score] + ([scores["income_savings"]] if "income_savings" in ids else [])
    capacity = sum(capacity_parts) / len(capacity_parts)
    will_ids = ["loss"] + (["comfort", "portfolios", "return_goal"] if bucket == LONG else [])
    willingness = sum(scores[i] for i in will_ids) / len(will_ids)

    uncapped = min(max(round_half_up(min(capacity, willingness)), 1), 5)
    cap = HORIZON_CAP[h_score]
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
            f"(\"{horizon_text}\"). Money needed in the near future has less time "
            f"to recover from a fall."
        )

    return {
        "scores": scores,
        "path": ids,
        "bucket": bucket,
        "horizon_text": horizon_text,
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
    "horizon": {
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
    "experience": {
        "why": "People who have seen markets go up and down before are often calmer during a fall. "
               "Your answer only decides how we word the next question; it does not change your score.",
        "options": {
            "None. I'm new to investing": "Completely new, which is perfectly fine. This site is built for you.",
            "A little, for example an app or a fund": "Some real experience with small amounts.",
            "A lot. I invest regularly": "You've seen markets move and know what to expect.",
        },
    },
    "loss": {
        "why": "How you'd actually react matters. Taking money out in a panic is one of the most common ways "
               "people turn a temporary fall into a real loss.",
        "options": {
            "Take all of it out to stop the loss": "You'd lock in the loss. A calmer mix may stop you getting to this point.",
            "Take some of it out": "A cautious reaction; a gentler mix may suit you.",
            "Leave it and wait": "You'd give prices time to recover.",
            "Take it all out, so I don't lose more (I'd get €800 back)": "You'd lock in the loss. A calmer mix may stop you getting to this point.",
            "Take half out and leave half in": "A cautious reaction; a gentler mix may suit you.",
            "Leave it and wait for prices to recover": "You'd give prices time to recover, a common long-term approach.",
            "Add more money while prices are lower": "You see falls as a chance to invest at lower prices, which suits people very comfortable with risk.",
            "Move everything to cash": "You'd lock in the loss. A calmer mix may stop you getting to this point.",
            "Move part of it to cash to lower the risk": "A cautious reaction; a gentler mix may suit you.",
            "Leave it as it is and keep to my plan": "You'd stay with your plan and give prices time to recover.",
            "Keep to my plan and add new money while prices are lower": "You see falls as a chance to invest at lower prices, which suits people very comfortable with risk.",
        },
    },
    "income_savings": {
        "why": "A steady income and some savings mean a surprise bill won't force you to take money out of "
               "your investments at a bad moment.",
        "options": {
            "I have no regular income and little or no savings set aside": "Any surprise cost might force you to take money out, maybe at a loss.",
            "My income changes a lot, and I have saved less than 3 months of living costs": "Some months may be tight, and the cushion is small.",
            "My income is fairly steady, and I have saved 1–3 months of living costs": "Mostly predictable, with a reasonable start on savings.",
            "My income is steady, and I have saved 3–6 months of living costs": "A solid safety net.",
            "My income is steady, and I have saved more than 6 months of living costs": "A strong safety net, so you can leave investments alone in hard times.",
        },
    },
    "comfort": {
        "why": "Your gut feeling about watching your balance move up and down from week to week.",
        "options": {
            "1": "Very uncomfortable: drops would really worry you.",
            "3": "In the middle: you'd notice, but you wouldn't panic.",
            "5": "Relaxed: day-to-day moves don't bother you.",
        },
    },
    "portfolios": {
        "why": "Bigger possible gains usually come with bigger possible losses. These made-up examples show that trade-off.",
        "options": {
            "A: best year +4%, worst year −2%": "Small ups and downs, small growth.",
            "B: best year +8%, worst year −8%": "Moderate ups and downs.",
            "C: best year +15%, worst year −18%": "More growth possible, but a bad year could lose almost a fifth.",
            "D: best year +25%, worst year −32%": "The most growth possible, but a bad year could lose about a third.",
        },
    },
    "return_goal": {
        "why": "Your return goal: what you hope this money will do for you.",
        "options": {
            "Keep it safe, even if it barely grows": "Protecting the money comes first, even if rising prices slowly eat into it.",
            "Grow a little faster than prices rise (inflation)": "Keep your money's purchasing power, with low risk.",
            "Steady growth with some ups and downs": "A balance between growth and stability.",
            "Strong growth, and I accept bigger swings": "Growth matters more than a smooth ride.",
            "As much growth as possible, and big losses along the way are OK": "You accept large falls for the chance of the highest growth.",
        },
    },
}
