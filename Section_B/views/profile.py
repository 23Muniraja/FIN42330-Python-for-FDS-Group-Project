"""
Build my profile: step-by-step cards instead of one long form.

Steps:  0 = About you,  1 = Your goal and amounts,  2-11 = the 10 questions (one per card),
        12 = piggy bank full -> unlock the portfolio.
The piggy bank at the top gains a coin for every question answered.
"""

from datetime import date

import streamlit as st

from utils.config import RISK_LEVELS
from utils.questionnaire import EXPLANATIONS, INTRO_TEXT, PART_TITLES, QUESTIONS, score_answers
from utils.ui import disclaimer, piggy_bank

ss = st.session_state
PROFILE_STEPS = 2
UNLOCK_STEP = PROFILE_STEPS + len(QUESTIONS)

from utils.profile_options import GENDERS, GOALS, OCCUPATIONS  # noqa: E402  (shared with "My profile")


# ----------------------------------------------------------------------------
# Callbacks (run before the page re-draws)
# ----------------------------------------------------------------------------
def go_to(step: int):
    ss.step = step


def choose(qid: str, label):
    """Save an answer and slide to the next card."""
    ss.answers[qid] = label
    ss.step += 1


def save_slider(qid: str):
    ss.answers[qid] = ss[f"slider_{qid}"]
    ss.step += 1


def save_about():
    name = ss.get("p_name", "").strip()
    if not name:
        ss.profile_error = "Please enter your first name so we can greet you."
        return
    ss.profile_error = None
    ss.profile = {**(ss.profile or {}), "name": name, "age": int(ss.p_age),
                  "gender": ss.p_gender, "occupation": ss.p_occupation}
    ss.step = 1


def save_goal():
    if ss.p_target <= ss.p_start:
        ss.profile_error = "Your target should be bigger than the amount you start with."
        return
    ss.profile_error = None
    ss.profile.update({"goal": ss.p_goal, "target_amount": float(ss.p_target),
                       "target_year": int(ss.p_year), "start_amount": float(ss.p_start),
                       "monthly": float(ss.p_monthly)})
    ss.step = PROFILE_STEPS


def _index(options, value, default=0):
    return options.index(value) if value in options else default


# ----------------------------------------------------------------------------
# Page
# ----------------------------------------------------------------------------
st.title(":material/savings: Build my profile")
if ss.step > 0 and not ss.profile:  # e.g. after "Clear my data"
    ss.step = 0

coins = sum(ss.answers.get(q["id"]) is not None for q in QUESTIONS)
saved = ss.profile or {}
step = ss.step

# The two profile-setup cards are shown alone in the centre. From the first risk question on, the
# page splits in two equal halves: questions on the left, the piggy bank centred on the right
# (it stays in view while you scroll: CSS "sticky", see utils/ui.py).
if step < PROFILE_STEPS:
    _, middle, _ = st.columns([1, 3, 1])
else:
    middle, side = st.columns([1, 1], gap="large")
    with side:
        with st.container(key="piggy_side"):
            piggy_bank(coins, ss.prev_coins)
            answered_q = min(step - PROFILE_STEPS, len(QUESTIONS))
            st.progress(answered_q / len(QUESTIONS),
                        text=f"Question {min(answered_q + 1, len(QUESTIONS))} of {len(QUESTIONS)}"
                        if step < UNLOCK_STEP else "All questions answered")
    ss.prev_coins = coins

with middle:
    if ss.get("profile_error"):
        st.error(ss.profile_error)
    with st.container(border=True, key=f"card_{step % 2}_{step}"):

        # ---------------- Card 1: about you ----------------
        if step == 0:
            st.subheader("First, about you")
            st.caption(":material/lock: Kept in this browser tab only. Your name is just for greeting you.")
            st.text_input("First name", value=saved.get("name", ""), max_chars=40, key="p_name")
            st.number_input("Age", min_value=18, max_value=100, value=int(saved.get("age", 25)),
                            key="p_age", help="You need to be 18 or over to open most investment accounts.")
            st.selectbox("Gender (optional)", GENDERS, index=_index(GENDERS, saved.get("gender")),
                         key="p_gender", help="Optional and never used in any calculation or sent to the AI.")
            st.selectbox("Occupation", OCCUPATIONS, index=_index(OCCUPATIONS, saved.get("occupation")),
                         key="p_occupation", help="Helps the AI explain things in a way that fits your situation.")
            st.button("Next →", type="primary", on_click=save_about, width="stretch")

        # ---------------- Card 2: goal and amounts ----------------
        elif step == 1:
            st.subheader(":material/flag: Your goal")
            this_year = date.today().year
            st.selectbox("What are you investing for?", GOALS, index=_index(GOALS, saved.get("goal")),
                         key="p_goal", help="Your reason for investing. It helps the AI make its explanation relevant to you.")
            c1, c2 = st.columns(2)
            with c1:
                st.number_input("Target portfolio value (€)", min_value=100, max_value=10_000_000, step=500,
                                value=int(saved.get("target_amount", 10_000)), key="p_target",
                                help="The amount you'd like your portfolio to reach. We'll estimate how long it "
                                     "might take. You can change it any time under My profile at the top of the page.")
                st.number_input("How much could you invest to start? (€)", min_value=0, max_value=10_000_000,
                                step=100, value=int(saved.get("start_amount", 1_000)), key="p_start",
                                help="A one-off amount you could put in today. It can be €0.")
            with c2:
                st.number_input("Target year", min_value=this_year + 1, max_value=this_year + 50,
                                value=int(saved.get("target_year", this_year + 5)), key="p_year",
                                help="When you'd like to reach the target. We'll show the chance of getting there by then.")
                st.number_input("How much could you invest every month? (€)", min_value=0, max_value=100_000,
                                step=25, value=int(saved.get("monthly", 100)), key="p_monthly",
                                help="A regular monthly amount you could add. Only include money you won't need for bills.")
            b1, b2 = st.columns(2)
            b1.button("← Back", on_click=go_to, args=(0,), width="stretch")
            b2.button("Next: the 10 questions →", type="primary", on_click=save_goal, width="stretch")

        # ---------------- Cards 3-12: one question each ----------------
        elif step < UNLOCK_STEP:
            q = QUESTIONS[step - PROFILE_STEPS]
            number = step - PROFILE_STEPS + 1
            info = EXPLANATIONS[q["id"]]
            part = next(title for qid, title in reversed(list(PART_TITLES.items()))
                        if int(qid[1:]) <= number)
            if number == 1:
                st.info(INTRO_TEXT)
            st.caption(f"{part} · Question {number} of {len(QUESTIONS)}")
            head, tip = st.columns([6, 1])
            head.markdown(f"### {q['text']}")
            with tip.popover(":material/info:", help="What do these options mean?"):
                st.markdown(f"**Why we ask:** {info['why']}")
                for option, meaning in info["options"].items():
                    st.markdown(f"- **{option}**: {meaning}")
            if q.get("help") and q["type"] != "slider":
                st.caption(q["help"])

            if q["type"] == "slider":
                st.caption(q["help"])
                st.slider("Your comfort level", 1, 5, value=int(ss.answers.get(q["id"], 3)),
                          key=f"slider_{q['id']}", label_visibility="collapsed")
                st.button("Next →", type="primary", on_click=save_slider, args=(q["id"],), width="stretch")
            else:
                current = ss.answers.get(q["id"])
                for i, (label, _) in enumerate(q["options"]):
                    st.button((":material/check_circle:  " if label == current else "") + label, key=f"opt_{q['id']}_{i}",
                              type="primary" if label == current else "secondary",
                              on_click=choose, args=(q["id"], label), width="stretch")
            st.button("← Back", on_click=go_to, args=(step - 1,))

        # ---------------- Final card: unlock ----------------
        else:
            missing = [q for q in QUESTIONS if ss.answers.get(q["id"]) is None]
            if missing:
                st.subheader("Almost there!")
                st.write("A few questions still need an answer:")
                for q in missing:
                    idx = QUESTIONS.index(q)
                    st.button(f"Answer question {idx + 1}: {q['text']}", key=f"jump_{q['id']}",
                              on_click=go_to, args=(PROFILE_STEPS + idx,))
            else:
                st.subheader("Your piggy bank is full!")
                st.write("Check your answers below, then unlock your example portfolio.")
                if st.button(":material/lock_open:  Unlock my example portfolio", type="primary", width="stretch"):
                    ss.result = score_answers(ss.answers)
                    ss.portfolio_chat = []  # old chat no longer matches the new result
                    st.switch_page("views/portfolio.py")
                with st.expander("Review or change my answers"):
                    for i, q in enumerate(QUESTIONS):
                        c1, c2 = st.columns([5, 1])
                        c1.markdown(f"**{i + 1}. {q['text']}**  \n{ss.answers[q['id']]}")
                        c2.button("Edit", key=f"edit_{q['id']}", on_click=go_to, args=(PROFILE_STEPS + i,))
            st.button("← Back", on_click=go_to, args=(step - 1,))

if ss.result:
    lvl = ss.result["level"]
    st.caption(f"Your last result: risk level {lvl} of 5 ({RISK_LEVELS[lvl]['name']}). "
               "Change any answer and unlock again to update it.")

disclaimer()
