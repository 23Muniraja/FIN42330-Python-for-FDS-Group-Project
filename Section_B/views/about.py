"""
About us (v2.1): who made Pennywise (a card for each creator with a link to their LinkedIn profile, in the same
flat card style as the photo cards on Home and Learn) and what every part of the site does. Names, links and the
feature text are in utils/education.py (CREATORS, ABOUT_INTRO, ABOUT_FEATURES, ABOUT_PRINCIPLES).
"""

from html import escape

import streamlit as st

from utils.education import ABOUT_FEATURES, ABOUT_INTRO, ABOUT_PRINCIPLES, CREATORS
from utils.tour import restart_tour
from utils.ui import disclaimer, ld, photo_card_css

st.html(f"""
<style>
[data-testid="stMainBlockContainer"] {{ max-width: 1040px; }}
{photo_card_css("about_creator_", "about_unused_")}
{photo_card_css("about_feature_", "about_unused_")}
[class*="st-key-about_feature_"] {{ padding: 18px 18px 14px; min-height: 152px; }}
[class*="st-key-about_link_"] a {{
    color: {ld('action')}; font-size: 15px; font-weight: 500; padding: 0 18px 18px; min-height: 0;
    background: transparent; border: none; text-decoration: none; justify-content: flex-start; }}
[class*="st-key-about_link_"] a:hover {{ text-decoration: underline; color: {ld('action')}; background: transparent; }}
[class*="st-key-about_link_"] a, [class*="st-key-about_link_"] a > div {{ width: 100%; justify-content: flex-start; }}
</style>
""")

st.title(":material/groups: About us")

# ----------------------------------------------------------------------------
# The creators: monogram block (no photos of people), name, LinkedIn link. Two cards per row so every name fits on one line.
# ----------------------------------------------------------------------------
st.header("Meet the creators")
for row in range(0, len(CREATORS), 2):
    for col, person in zip(st.columns(2, gap="medium"), CREATORS[row:row + 2]):
        key = person["initials"].lower()
        with col, st.container(key=f"about_creator_{key}"):
            st.html(f"""
            <div style="font-family:inherit;display:flex;align-items:center;gap:18px;padding:18px 18px 8px">
              <div role="img" aria-label="Initials {escape(person['initials'])}" style="flex:none;width:84px;height:84px;
                   border-radius:12px;display:flex;align-items:center;justify-content:center;background:{ld('brand_tint')};
                   color:{ld('ink')};font-size:28px;font-weight:500;letter-spacing:.04em">{escape(person['initials'])}</div>
              <div>
                <div style="font-size:13px;color:{ld('eyebrow')};margin-bottom:4px">Creator</div>
                <h3 style="margin:0;font-size:19px;line-height:1.3;font-weight:500;color:{ld('ink')};
                    letter-spacing:0">{escape(person['name'])}</h3>
              </div>
            </div>""")
            with st.container(key=f"about_link_{key}"):
                st.link_button("LinkedIn profile", person["url"], type="tertiary", icon=":material/open_in_new:")

# ----------------------------------------------------------------------------
# What the site is and does
# ----------------------------------------------------------------------------
st.header("What is Pennywise?")
st.markdown(ABOUT_INTRO)

st.header("What you can do here")
for row in range(0, len(ABOUT_FEATURES), 2):
    for col, feature in zip(st.columns(2, gap="medium"), ABOUT_FEATURES[row:row + 2]):
        with col, st.container(key=f"about_feature_{feature['icon']}"):
            st.markdown(f"##### :material/{feature['icon']}: {feature['title']}")
            st.html(f'<p style="margin:0;font-family:inherit;font-size:15px;line-height:1.5;color:{ld("muted")}">'
                    f'{escape(feature["text"])}</p>')
st.button(":material/explore: Take the tour", on_click=restart_tour,
          help="A 30-second walk through every part of Pennywise.")

st.header("How we keep it honest")
st.markdown("\n".join(f"- {p}" for p in ABOUT_PRINCIPLES))
disclaimer()
