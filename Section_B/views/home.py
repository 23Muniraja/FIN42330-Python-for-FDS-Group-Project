"""
Home page, photo-led cards (v1.8, DESIGN.md "photo-led cards"): a headline and three photo cards
(profile, market sentiment, Learn & Ask AI); the profile card is the way in, so there is no separate start
button. Views only draw the screen; card text and alt text are in utils/education.py (HOME_CARDS); the card
look is shared with the Learn page (photo_card_css / photo_card_html in utils/ui.py).
"""

import streamlit as st

from utils.config import APP_TAGLINE, MARKET_NOTE
from utils.education import HOME_CARDS
from utils.ui import disclaimer, ld, photo_card_css, photo_card_html

# Page styles for the Home page only; colours come from the site-wide theme (utils/config.py)
st.html(f"""
<style>
[data-testid="stMainBlockContainer"] {{ max-width: 1040px; }}

{photo_card_css("home_card_", "home_go_")}
@media (max-width: 760px) {{ .home-h1 {{ font-size: 30px !important; }} }}
</style>
<div style="font-family:inherit;margin-bottom:30px">
  <div style="font-size:13px;color:{ld('eyebrow')};margin-bottom:8px">{APP_TAGLINE}</div>
  <h1 class="home-h1" style="margin:0 0 12px;font-size:40px;font-weight:500;line-height:1.15;max-width:640px;
             color:{ld('ink')}">Learn to invest, one friendly step at a time.</h1>
  <p style="margin:0;font-size:18px;line-height:1.5;color:{ld('muted')};max-width:600px">
    Plain-English investing for beginners. Start with your profile, then check the market sentiment or ask the AI.</p>
</div>
""")

for col, card in zip(st.columns(3, gap="medium"), HOME_CARDS):
    with col, st.container(key=f"home_card_{card['key']}"):
        st.html(photo_card_html(card["image"], card["alt"], card["title"], card["text"]))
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
        "headlines for the sentiment trend. Your portfolio file stays with you."
    )
with st.expander(":material/public: Which market does this cover?"):
    st.markdown(MARKET_NOTE)
with st.expander(":material/help: Is this financial advice?"):
    st.markdown(
        "No. Pennywise is an **educational tool**. The example portfolio shows *how* a mix could be built "
        "for a profile like yours, so you can learn the ideas. It doesn't recommend buying or selling "
        "anything. For decisions about your own money, speak to a financial adviser authorised by the "
        "Central Bank of Ireland."
    )
disclaimer()
