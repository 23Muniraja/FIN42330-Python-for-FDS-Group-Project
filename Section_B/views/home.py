"""
Home page, photo-led cards (v1.8, DESIGN.md "photo-led cards"): a headline and three photo cards
(profile, market mood, Learn & Ask AI); the profile card is the way in, so there is no separate start button. Views only draw the screen; card text and alt text are in
utils/education.py (HOME_CARDS) and the photo helper is utils/photos.py.
"""

from html import escape

import streamlit as st

from utils.config import APP_TAGLINE, MARKET_NOTE
from utils.education import HOME_CARDS
from utils.photos import photo_data_uri
from utils.ui import disclaimer, ld

# Page styles for the Home page only; colours come from the site-wide theme (utils/config.py)
st.html(f"""
<style>
[data-testid="stMainBlockContainer"] {{ max-width: 1040px; }}

/* Photo cards: flat, 12px corners, 0.5px outline, no shadow */
[class*="st-key-home_card_"] {{
    background: light-dark(#ffffff, #18272b); border: 0.5px solid {ld('card_border')}; border-radius: 12px;
    overflow: hidden; gap: 0; height: 100%;
}}
[class*="st-key-home_card_"] > div {{ width: 100%; }}
[class*="st-key-home_go_"] button {{
    color: {ld('action')}; font-size: 15px; font-weight: 500; padding: 0 18px 18px; min-height: 0;
    justify-content: flex-start; background: transparent; border: none;
}}
[class*="st-key-home_go_"] button, [class*="st-key-home_go_"] button > div {{ width: 100%; justify-content: flex-start; text-align: left; }}
[class*="st-key-home_go_"] button:hover {{ background: transparent; text-decoration: underline; color: {ld('action')}; }}
@media (max-width: 760px) {{ .home-h1 {{ font-size: 30px !important; }} }}
</style>
<div style="font-family:inherit;margin-bottom:30px">
  <div style="font-size:13px;color:{ld('eyebrow')};margin-bottom:8px">{escape(APP_TAGLINE)}</div>
  <h1 class="home-h1" style="margin:0 0 12px;font-size:40px;font-weight:500;line-height:1.15;max-width:640px;
             color:{ld('ink')}">Learn to invest, one friendly step at a time.</h1>
  <p style="margin:0;font-size:18px;line-height:1.5;color:{ld('muted')};max-width:600px">
    Plain-English investing for beginners. Start with your profile, then check the market mood or ask the AI.</p>
</div>
""")

for col, card in zip(st.columns(3, gap="medium"), HOME_CARDS):
    with col, st.container(key=f"home_card_{card['key']}"):
        uri = photo_data_uri(card["image"])
        if uri:   # photo, 190px tall, cropped to fit
            photo = (f'<img src="{uri}" alt="{escape(card["alt"], quote=True)}" '
                     f'style="display:block;width:100%;height:190px;object-fit:cover">')
        else:     # fallback: flat block in the border colour, with the title
            photo = (f'<div role="img" aria-label="{escape(card["alt"], quote=True)}" style="height:190px;'
                     f'background:{ld("card_border")};color:{ld("ink")};display:flex;align-items:center;'
                     f'justify-content:center;font-weight:500">{escape(card["title"])}</div>')
        st.html(f"""
        <div style="font-family:inherit">{photo}
          <div style="padding:16px 18px 6px">
            <h2 style="margin:0 0 6px;font-size:19px;font-weight:500;color:{ld('ink')};letter-spacing:0">
              {escape(card['title'])}</h2>
            <p style="margin:0;font-size:15px;line-height:1.45;color:{ld('muted')}">{escape(card['text'])}</p>
          </div>
        </div>""")
        if st.button("Get started →", key=f"home_go_{card['key']}", type="tertiary"):
            st.switch_page(card["page"])

st.write("")
with st.expander(":material/lock: What happens to my details?"):
    st.markdown(
        "- Everything you enter stays **in this browser tab only**. Nothing is saved to a database "
        "or file, and it's deleted when you close the tab or click *Clear my data*.\n"
        "- When you chat with the AI, we send your **answers and the example portfolio** to Google's "
        "Gemini AI. We **never send your name or gender**.\n"
        "- Saved on this computer: reviews (only if you leave one) and the scores of public news "
        "headlines for the mood trend. Your portfolio file stays with you."
    )
with st.expander(":material/public: Which market does this cover?"):
    st.markdown(MARKET_NOTE)
with st.expander(":material/help: Is this financial advice?"):
    st.markdown(
        "No. DAMM Hub is an **educational tool**. The example portfolio shows *how* a mix could be built "
        "for a profile like yours, so you can learn the ideas. It doesn't recommend buying or selling "
        "anything. For decisions about your own money, speak to a financial adviser authorised by the "
        "Central Bank of Ireland."
    )
disclaimer()
