"""Profile form + the 10-question risk and return questionnaire."""

from datetime import date

import streamlit as st

from utils.config import RISK_LEVELS
from utils.questionnaire import INTRO_TEXT, PART_TITLES, QUESTIONS, score_answers
from utils.ui import disclaimer

st.title("📝 Your profile & questionnaire")

# ----------------------------------------------------------------------------
# Step 1: profile
# ----------------------------------------------------------------------------
st.header("Step 1 – About you")
st.caption("🔒 Kept in this browser tab only. Your name is used just to greet you, and "
           "gender is optional and never used in the calculations.")

OCCUPATIONS = ["Student", "Employed full-time", "Employed part-time", "Self-employed",
               "Looking for work", "Retired", "Other"]
GENDERS = ["Prefer not to say", "Female", "Male", "Non-binary", "Other"]
GOALS = ["Building general savings", "House or rent deposit", "Further education",
         "Travel or a big purchase", "Retirement", "Not sure yet"]
AMOUNTS = ["Under €1,000", "€1,000–€5,000", "€5,000–€20,000", "€20,000–€50,000", "Over €50,000"]
MONTHLY = ["Nothing regular", "Under €50", "€50–€200", "€200–€500", "Over €500"]

saved = st.session_state.profile or {}


def _index(options, value, default=0):
    return options.index(value) if value in options else default


with st.form("profile_form"):
    c1, c2 = st.columns(2)
    with c1:
        name = st.text_input("First name *", value=saved.get("name", ""), max_chars=40)
        age = st.number_input("Age *", min_value=18, max_value=100,
                              value=int(saved.get("age", 25)), step=1,
                              help="You need to be 18 or over to open most investment accounts.")
        gender = st.selectbox("Gender (optional)", GENDERS, index=_index(GENDERS, saved.get("gender")))
        occupation = st.selectbox("Occupation *", OCCUPATIONS,
                                  index=_index(OCCUPATIONS, saved.get("occupation")))
    with c2:
        goal = st.selectbox("What are you investing for? *", GOALS, index=_index(GOALS, saved.get("goal")))
        this_year = date.today().year
        target_year = st.number_input("Roughly when would you like to reach this goal? *",
                                      min_value=this_year, max_value=this_year + 50,
                                      value=int(saved.get("target_year", this_year + 5)), step=1)
        amount = st.selectbox("How much could you invest to start?", AMOUNTS,
                              index=_index(AMOUNTS, saved.get("amount"), 1))
        monthly = st.selectbox("How much could you add each month?", MONTHLY,
                               index=_index(MONTHLY, saved.get("monthly"), 1))
    submitted = st.form_submit_button("Save my profile", type="primary")

if submitted:
    if not name.strip():
        st.error("Please enter your first name so we can greet you.")
    else:
        st.session_state.profile = {
            "name": name.strip(), "age": int(age), "gender": gender, "occupation": occupation,
            "goal": goal, "target_year": int(target_year), "amount": amount, "monthly": monthly,
        }
        st.success(f"Thanks, {name.strip()}! Now answer the questions below.")

# ----------------------------------------------------------------------------
# Step 2: questionnaire
# ----------------------------------------------------------------------------
st.divider()
st.header("Step 2 – Let's get to know how you invest 🧭")
st.markdown(INTRO_TEXT)

answers = dict(st.session_state.answers)
for q in QUESTIONS:
    if q["id"] in PART_TITLES:
        st.subheader(PART_TITLES[q["id"]])
    number = q["id"][1:]
    if q["type"] == "slider":
        answers[q["id"]] = st.slider(f"**{number}. {q['text']}**", 1, 5,
                                     value=int(answers.get(q["id"], 3)), key=f"ans_{q['id']}")
        st.caption(q["help"])
    else:
        labels = [label for label, _ in q["options"]]
        previous = answers.get(q["id"])
        answers[q["id"]] = st.radio(f"**{number}. {q['text']}**", labels,
                                    index=labels.index(previous) if previous in labels else None,
                                    key=f"ans_{q['id']}")
        if q.get("help"):
            st.caption(q["help"])

answered = sum(answers.get(q["id"]) is not None for q in QUESTIONS)
st.progress(answered / len(QUESTIONS), text=f"{answered} of {len(QUESTIONS)} answered")

if st.button("See my example portfolio →", type="primary", disabled=answered < len(QUESTIONS)):
    if not st.session_state.profile:
        st.error("Please fill in and save your profile in Step 1 first.")
    else:
        st.session_state.answers = answers
        st.session_state.result = score_answers(answers)
        st.session_state.explanation = None  # old explanation no longer matches
        st.switch_page("views/portfolio.py")

if st.session_state.result:
    lvl = st.session_state.result["level"]
    st.caption(f"Your last result: risk level {lvl} of 5 ({RISK_LEVELS[lvl]['name']}). "
               "Change any answer and press the button again to update it.")

disclaimer()
