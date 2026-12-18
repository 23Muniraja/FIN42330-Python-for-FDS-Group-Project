"""
Build my profile: step-by-step cards instead of one long form.

Steps:  0 = About you,  1 = Your goal, target (some goals only), start amount and SIP,  2 onwards = the risk questions (one per card; which ones and how many depends on the answers, see
        utils/questionnaire.py), then the last card unlocks the portfolio.
The piggy bank gains a coin for every question answered.
"""

import streamlit as st

from utils.config import RISK_LEVELS
from utils.questionnaire import (EXPLANATIONS, INTRO_TEXT, PART_TITLES, answered_path, expected_total,
                                 is_answered, score_answers)
from utils.ui import disclaimer, goal_inputs, piggy_bank, read_goal_inputs, reset_editor_widgets

ss = st.session_state
PROFILE_STEPS = 2

from utils.profile_options import GENDERS, OCCUPATIONS, merge_goal  # noqa: E402  (shared with "My profile")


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
    reset_editor_widgets()
    ss.step = 1


def save_goal():
    fields, error = read_goal_inputs("p_")
    if error:
        ss.profile_error = error
        return
    ss.profile_error = None
    ss.profile = merge_goal(ss.profile, fields)
    reset_editor_widgets()
    ss.step = PROFILE_STEPS


def _index(options, value, default=0):
    return options.index(value) if value in options else default


# ----------------------------------------------------------------------------
# Page
# ----------------------------------------------------------------------------
st.title(":material/savings: Build my profile")
if ss.step > 0 and not ss.profile:  # e.g. after "Clear my data"
    ss.step = 0

saved = ss.profile or {}
# The questions that apply to these answers (v2): each question can change which ones come next
path, complete = answered_path(ss.profile, ss.answers) if ss.profile else ([], False)
total = expected_total(ss.profile, ss.answers) if ss.profile else 0
coins = sum(is_answered(q, ss.answers) for q in path)
step = ss.step
if step >= PROFILE_STEPS:        # an earlier answer may have changed the path: keep the step on a real card
    last = PROFILE_STEPS + len(path)
    step = min(step, last) if complete else min(step, last - 1)
    ss.step = step

# The two profile-setup cards are shown alone in the centre. From the first risk question on, the
# page splits in two equal halves: questions on the left, the piggy bank centred on the right
# (it stays in view while you scroll: CSS "sticky", see utils/ui.py).
if step < PROFILE_STEPS:
    _, middle, _ = st.columns([1, 3, 1])
else:
    middle, side = st.columns([1, 1], gap="large")
    with side:
        with st.container(key="piggy_side"):
            piggy_bank(coins, ss.prev_coins, total=max(total, 1))
            on_card = step - PROFILE_STEPS
            st.progress(min(on_card / max(total, 1), 1.0),
                        text=f"Question {on_card + 1} of {total}" if on_card < len(path) else "All questions answered")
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
            goal_inputs("p_", saved)
            b1, b2 = st.columns(2)
            b1.button("← Back", on_click=go_to, args=(0,), width="stretch")
            b2.button("Next: the questions →", type="primary", on_click=save_goal, width="stretch")

        # ---------------- One card per question on the path ----------------
        elif step - PROFILE_STEPS < len(path):
            q = path[step - PROFILE_STEPS]
            number = step - PROFILE_STEPS + 1
            info = EXPLANATIONS[q["id"]]
            if number == 1:
                st.info(INTRO_TEXT)
            st.caption(f"{PART_TITLES[q['part']]} · Question {number} of {total}")
            head, tip = st.columns([6, 1])
            head.markdown(f"### {q['text']}")
            shown = {label for label, _ in q["options"]}
            with tip.popover(":material/info:", help="What do these options mean?"):
                st.markdown(f"**Why we ask:** {info['why']}")
                for option, meaning in info["options"].items():
                    if q["type"] == "slider" or option in shown:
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
                    st.button((":material/check_circle:  " if label == current else "") + label,
                              key=f"opt_{q['id']}_{i}", type="primary" if label == current else "secondary",
                              on_click=choose, args=(q["id"], label), width="stretch")
            st.button("← Back", on_click=go_to, args=(step - 1,))

        # ---------------- Final card: unlock ----------------
        else:
            st.subheader("Your piggy bank is full!")
            st.write("Check your answers below, then unlock your example portfolio.")
            if st.button(":material/lock_open:  Unlock my example portfolio", type="primary", width="stretch"):
                ss.result = score_answers(ss.answers, ss.profile)
                ss.portfolio_chat = []  # old chat no longer matches the new result
                st.switch_page("views/portfolio.py")
            with st.expander("Review or change my answers"):
                for i, q in enumerate(path):
                    c1, c2 = st.columns([5, 1])
                    c1.markdown(f"**{i + 1}. {q['text']}**  \n{ss.answers[q['id']]}")
                    c2.button("Edit", key=f"edit_{q['id']}", on_click=go_to, args=(PROFILE_STEPS + i,))
            st.button("← Back", on_click=go_to, args=(step - 1,))

if ss.result:
    lvl = ss.result["level"]
    st.caption(f"Your last result: risk level {lvl} of 5 ({RISK_LEVELS[lvl]['name']}). "
               "Change any answer and unlock again to update it.")

disclaimer()
