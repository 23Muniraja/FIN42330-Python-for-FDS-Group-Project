"""Reviews & updates: peer reviews of Pennywise and the developers' update log."""

import streamlit as st

from utils.reviews import (RECENT_REVIEWS, RECENT_UPDATES, UPDATES, load_reviews, save_review, split_recent,
                           split_updates)
from utils.ui import disclaimer

ss = st.session_state
ss.setdefault("review_form_id", 0)  # changing this clears the form after a submit

st.title(":material/star: Reviews & updates")
st.markdown("Tell us what works and what doesn't. Every review helps us improve Pennywise, "
            "and the developers post what they've changed here.")

reviews_col, updates_col = st.columns([1.3, 1])

# ----------------------------------------------------------------------------
# Peer reviews
# ----------------------------------------------------------------------------
with reviews_col:
    reviews = load_reviews()
    st.subheader("Peer reviews")
    if reviews:
        avg = sum(r["stars"] for r in reviews) / len(reviews)
        a, b = st.columns(2)
        a.metric("Average rating", f"{avg:.1f} / 5", "★" * round(avg), delta_color="off")
        b.metric("Reviews", len(reviews))
    else:
        st.caption("No reviews yet. Be the first!")

    with st.container(border=True):
        st.markdown("**Leave a review**")
        fid = ss.review_form_id
        c1, c2 = st.columns(2)
        nickname = c1.text_input("Your name or nickname (optional)", max_chars=40, key=f"rv_name_{fid}")
        role = c2.selectbox("You are a…", ["Classmate", "Lecturer", "Tester", "Other"], key=f"rv_role_{fid}")
        page = st.selectbox("Which part are you reviewing?",
                            ["Whole website", "Home", "Build my profile", "My portfolio", "Market Sentiment",
                             "Learn & Ask AI"], key=f"rv_page_{fid}")
        st.caption("Your rating")
        stars = st.feedback("stars", key=f"rv_stars_{fid}")
        liked = st.text_area("What worked well?", max_chars=600, key=f"rv_liked_{fid}")
        improve = st.text_area("What should we improve?", max_chars=600, key=f"rv_improve_{fid}")
        st.caption("Your review is saved as its own file in the `reviews/` folder (only what you type here) and is "
                   "never sent to the AI. Testers share reviews through GitHub: after leaving one, run "
                   "`git add reviews`, commit and push; `git pull` brings in everyone else's.")
        if st.button("Submit review", type="primary"):
            if stars is None:
                st.error("Please choose a star rating.")
            elif not (liked.strip() or improve.strip()):
                st.error("Please write at least one comment.")
            else:
                if save_review(nickname, role, page, stars + 1, liked, improve):  # feedback gives 0-4
                    ss.review_form_id += 1
                    st.toast("Thanks for your review!")
                    st.rerun()
                else:
                    st.error("Sorry, your review couldn't be saved on this computer (the data folder isn't writable).")

    def show_review(r):
        with st.container(border=True):
            st.markdown(f"**{r['nickname']}** · {r['role']} · {r['time']}  \n"
                        f"{'★' * r['stars']}{'☆' * (5 - r['stars'])} on *{r['page']}*")
            if r.get("liked"):
                st.markdown(f":material/thumb_up: {r['liked']}")
            if r.get("improve"):
                st.markdown(f":material/build: {r['improve']}")

    recent, older = split_recent(reviews)           # newest first; only the newest few are shown by default
    for r in recent:
        show_review(r)
    if older:
        with st.expander(f"Show all reviews ({len(reviews)})"):
            st.caption(f"The {RECENT_REVIEWS} newest are above. Here are the {len(older)} older ones, newest first.")
            for r in older:
                show_review(r)

# ----------------------------------------------------------------------------
# Developer updates
# ----------------------------------------------------------------------------
with updates_col:
    st.subheader("Updates from the developers")
    def show_update(u):
        with st.container(border=True):
            st.markdown(f"**v{u['version']} · {u['title']}**  \n*{u['date']}*")
            st.markdown("\n".join(f"- {n}" for n in u["notes"]))

    latest, earlier = split_updates()               # newest first; only the latest few are shown by default
    for u in latest:
        show_update(u)
    if earlier:
        with st.expander(f"Show all updates ({len(UPDATES)})"):
            st.caption(f"The latest {RECENT_UPDATES} are above. Here are the {len(earlier)} earlier ones, newest first.")
            for u in earlier:
                show_update(u)

disclaimer()
