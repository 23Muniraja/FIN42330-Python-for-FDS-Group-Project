"""
Home page, design option C ("Calm Clarity"): a centred headline, a white checklist card with the
three steps, and two teal buttons of the same size.
"""

import streamlit as st

from utils.config import APP_TAGLINE, COLOURS, SURFACE
from utils.ui import disclaimer, ld

SURF = f"light-dark({SURFACE['light']}, {SURFACE['dark']})"  # card background in either theme

# Soft teal diagonal panel behind the lower half of the page (home page only)
st.html(f"""
<style>
.stApp::before {{
  content: ""; position: fixed; left: 0; right: 0; bottom: 0; height: 46vh; z-index: 0;
  background: {ld('brand_tint')}; pointer-events: none;
  clip-path: polygon(0 35%, 45% 100%, 100% 10%, 100% 100%, 0 100%);
}}
[data-testid="stMain"] {{ position: relative; z-index: 1; }}
</style>
""")

# Teal tick circle (plain HTML: st.html removes inline <svg> pictures)
CHECK = (f'<span aria-hidden="true" style="flex:none;width:30px;height:30px;border-radius:50%;'
         f'background:{ld("check")};color:{ld("on_brand")};font-weight:800;font-size:17px;display:flex;'
         f'align-items:center;justify-content:center">✓</span>')
STEPS = [
    ("Tell us about you", "Quick cards and 10 questions. Fill the piggy bank to unlock your portfolio."),
    ("See your example portfolio", "Risk level, cash buffer, a sector split, why the mix looks the way it does, "
                                   "and how long your target might take."),
    ("Understand it", "Chat with AI, check the market mood, keep your portfolio in a file, and learn the "
                      "basics from trusted sources."),
]
items = "".join(
    f'<div style="display:flex;gap:16px;align-items:flex-start">{CHECK}'
    f'<div><div style="font-size:18px;font-weight:700;color:{ld("brand_dark")}">{title}</div>'
    f'<div style="font-size:15px;color:{ld("text_secondary")};line-height:1.45">{text}</div></div></div>'
    for title, text in STEPS
)

st.html(f"""
<div style="max-width:900px;margin:0 auto 8px;text-align:center;font-family:inherit">
  <div style="font-size:13px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:{ld('brand')}">
    {APP_TAGLINE}</div>
  <h1 style="margin:10px 0 0;font-size:54px;line-height:1.08;font-weight:800;letter-spacing:-0.025em;
             color:{ld('brand_dark')}">Learn to invest, one friendly step at a time</h1>
  <p style="margin:18px auto 0;font-size:20px;line-height:1.5;color:{ld('text_secondary')};max-width:720px">
    Answer 10 questions, see an example portfolio built for someone like you, and ask AI to explain it
    in plain English. No sign-up, and nothing personal is stored.</p>
</div>
<div style="max-width:640px;margin:28px auto 8px;background:{SURF};border-radius:22px;padding:30px 34px;
            display:flex;flex-direction:column;gap:18px;box-shadow:0 10px 30px rgba(18,49,58,.08)">
  {items}
</div>
""")

st.write("")
_, left, right, _ = st.columns([1, 2, 2, 1])
with left:
    if st.button("Start: build my profile →", key="cta_start", width="stretch"):
        st.switch_page("views/profile.py")
with right:
    if st.button("Browse the basics with AI chat", key="cta_browse", width="stretch"):
        st.switch_page("views/learn.py")

st.write("")
_, middle, _ = st.columns([1, 4, 1])
with middle:
    with st.expander(":material/lock: What happens to my details?"):
        st.markdown(
            "- Everything you enter stays **in this browser tab only**. Nothing is saved to a database "
            "or file, and it's deleted when you close the tab or click *Clear my data*.\n"
            "- When you chat with the AI, we send your **answers and the example portfolio** to Google's "
            "Gemini AI. We **never send your name or gender**.\n"
            "- Saved on this computer: reviews (only if you leave one) and the scores of public news "
            "headlines for the mood trend. Your portfolio file stays with you."
        )
    with st.expander(":material/help: Is this financial advice?"):
        st.markdown(
            "No. DAMM Hub is an **educational tool**. The example portfolio shows *how* a mix could be built "
            "for a profile like yours, so you can learn the ideas. It doesn't recommend buying or selling "
            "anything. For decisions about your own money, speak to a financial adviser authorised by the "
            "Central Bank of Ireland."
        )
    disclaimer()
