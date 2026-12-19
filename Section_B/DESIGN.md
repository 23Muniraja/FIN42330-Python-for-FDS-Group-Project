---
name: Pennywise
description: Investing and Learning. A calm, plain-English educational investing site (Streamlit) built as "The Patient Tutor".
colors:
  harbour-teal: "#245b70"
  deep-fjord: "#12313a"
  driftwood: "#4f6b74"
  reef-line: "#6f8a92"
  sea-glass-tint: "#d5e9ec"
  shoal: "#e4eff1"
  mist: "#f4f7f7"
  foam: "#ffffff"
  rust-buoy: "#9c3d1a"
  lit-harbour: "#5fb3c9"
  moonlit-foam: "#e6f0f2"
  pale-driftwood: "#9fb6bc"
  night-reef: "#5f7f88"
  deep-sea-glass: "#1f3d45"
  deep-channel: "#18272b"
  night-harbour: "#0f1a1d"
  sunset-buoy: "#f0a37a"
  deep-water-blue: "#0072B2"
  buoy-vermilion: "#D55E00"
  sky-water: "#56B4E9"
  lantern-orange: "#E69F00"
  tide-pool: "#009E73"
typography:
  display:
    fontFamily: "Plus Jakarta Sans, sans-serif"
    fontSize: "54px"
    fontWeight: 800
    lineHeight: 1.08
    letterSpacing: "-0.025em"
  headline:
    fontFamily: "Plus Jakarta Sans, sans-serif"
    fontSize: "2rem"
    fontWeight: 700
    letterSpacing: "-0.02em"
  title:
    fontFamily: "Plus Jakarta Sans, sans-serif"
    fontSize: "18px"
    fontWeight: 700
    lineHeight: 1.3
  lede:
    fontFamily: "Plus Jakarta Sans, sans-serif"
    fontSize: "20px"
    fontWeight: 400
    lineHeight: 1.5
  body:
    fontFamily: "Plus Jakarta Sans, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.45
  label:
    fontFamily: "Plus Jakarta Sans, sans-serif"
    fontSize: "13px"
    fontWeight: 700
    letterSpacing: "0.12em"
rounded:
  sm: "10px"
  md: "12px"
  lg: "18px"
  xl: "22px"
  pill: "999px"
spacing:
  xs: "6px"
  sm: "8px"
  md: "18px"
  lg: "30px"
components:
  button-primary:
    backgroundColor: "{colors.harbour-teal}"
    textColor: "{colors.foam}"
    typography: "{typography.title}"
    rounded: "{rounded.md}"
    height: "72px"
  button-secondary:
    backgroundColor: "{colors.foam}"
    textColor: "{colors.harbour-teal}"
    typography: "{typography.title}"
    rounded: "{rounded.md}"
    height: "72px"
  button-secondary-hover:
    backgroundColor: "{colors.sea-glass-tint}"
    textColor: "{colors.deep-fjord}"
  nav-pill:
    backgroundColor: "{colors.mist}"
    textColor: "{colors.deep-fjord}"
    rounded: "{rounded.pill}"
    height: "42px"
  nav-pill-active:
    backgroundColor: "{colors.harbour-teal}"
    textColor: "{colors.foam}"
    rounded: "{rounded.pill}"
    height: "42px"
  card:
    backgroundColor: "{colors.foam}"
    textColor: "{colors.deep-fjord}"
    rounded: "{rounded.lg}"
    padding: "30px 34px"
  answer-option:
    backgroundColor: "{colors.foam}"
    textColor: "{colors.deep-fjord}"
    rounded: "{rounded.md}"
    height: "52px"
  answer-option-selected:
    backgroundColor: "{colors.sea-glass-tint}"
    textColor: "{colors.deep-fjord}"
---

# Design System: Pennywise

## Overview

**Creative North Star: "The Patient Tutor"**

Pennywise is "The Patient Tutor": a calm, friendly, trustworthy place where students and young professionals learn how investing works without being rushed, sold to or intimidated. It is educational, not financial advice, and the design says so plainly without shouting. A warm, plain-English tutor sits beside a nervous beginner at a calm, uncluttered desk. Personality lives in the words and in one or two small, optional moments (the piggy bank filling as you answer), never in the chrome. On data pages the tutor steps back: charts and their plain-English explanations lead, decoration recedes.

The look is Calm Clarity: Harbour Teal on Mist, white Foam cards, Plus Jakarta Sans, medium-rounded corners, generous whitespace and one primary action per screen. It blends the Friendly Tutor (voice), the Calm Study Desk (restraint) and the Clear Lens (data pages). Warmth comes from copy and small optional moments, never from rewards for taking risk. Every number shows how it was made and how wrong it could be: data pages carry a "how we worked this out" note and an honest range.

It is **not** a trading terminal (no dense dark neon dashboards, tickers, flashing prices or red/green gambling cues). It is **not** a crypto or fintech hype site (no gradients, glow, urgency, countdowns or "get rich" language). It is **not** a childish edtech game or a bank brochure (no confetti, streaks, leaderboards, points-for-prizes or cartoon mascots; no stock-photo couples or walls of legalese).

**Key Characteristics:**
- Calm, friendly, reassuring; trustworthy and educational; honest about uncertainty.
- Teal-led water tones on soft white cards, with a mirrored dark mode.
- One primary action per screen; generous spacing; medium-rounded corners.
- Charts and plain-English explanations lead on data pages.
- Colour is never the only signal: chart roles are always labelled.
- WCAG 2.2 AA: text 4.5:1, chart marks, borders and focus rings 3:1; motion respects `prefers-reduced-motion`.

## Colors

A calm water palette: one teal does all the brand work, neutrals are tinted toward it, and chart hues come from the colour-blind-safe Okabe-Ito set.

### Primary
- **Harbour Teal** (#245b70): primary buttons, links, the active nav pill and the focus ring. Dark mode: **Lit Harbour** (#5fb3c9), with Night Harbour (#0f1a1d) text on primary buttons.

### Neutral
- **Deep Fjord** (#12313a): body text and headings. Dark: **Moonlit Foam** (#e6f0f2).
- **Driftwood** (#4f6b74): muted and secondary text. Dark: **Pale Driftwood** (#9fb6bc).
- **Reef Line** (#6f8a92): input and control borders, meeting the 3:1 boundary rule. Dark: **Night Reef** (#5f7f88).
- **Sea-Glass Tint** (#d5e9ec): brand tint, soft teal panels, selected-answer fill. Dark: **Deep Sea-Glass** (#1f3d45).
- **Shoal** (#e4eff1): secondary background. 
- **Mist** (#f4f7f7): page background. Dark: **Night Harbour** (#0f1a1d).
- **Foam** (#ffffff): cards. Dark: **Deep Channel** (#18272b), which is also the dark secondary background.
- **Rust Buoy** (#9c3d1a): warning and error text. Dark: **Sunset Buoy** (#f0a37a).

### Chart roles (always paired with a label)
- **Defensive**: Deep Water Blue (#0072B2); dark Sky Water (#56B4E9).
- **Cyclical**: Buoy Vermilion (#D55E00); dark Lantern Orange (#E69F00).
- **Cash**: Tide Pool (#009E73) in both modes.
- **Gain / loss**: Deep Water Blue with ▲ for gains and Buoy Vermilion with ▼ for losses (dark: Sky Water / Lantern Orange). Never red against green.

### Named Rules
**The One Teal Rule.** Harbour Teal is the only brand colour. Everything else is a tint of it, a neutral, or a labelled chart role.
**The No Red-Green Rule.** Gains and losses use the blue/vermilion pair plus a ▲/▼ glyph, never red versus green, which reads as gambling and fails colour-blind users.
**The Label Rule.** A chart colour never carries meaning alone; a text label or direct annotation always does.

## Typography

**Display / Body / Label Font:** Plus Jakarta Sans (400 to 800, falling back to the system sans-serif). One friendly geometric family does everything; hierarchy comes from weight and size, not extra fonts.

### Hierarchy
- **Display** (800, 54px, 1.08, -0.025em): home headline only.
- **Headline** (700, h1 to h3, -0.02em tracking, Deep Fjord): page and section titles.
- **Title** (700, 18px): checklist items, card titles, tour step titles.
- **Lede** (400, 20px, 1.5, Driftwood, max 720px): the one introductory paragraph under a headline.
- **Body** (400, 15px, 1.45): explanations; keep measure around 65 to 75 characters.
- **Label** (700, 13px, 0.12em, uppercase): the tagline eyebrow above the headline.

## Layout

Streamlit `layout="wide"`, with a two-row top navigation bar (logo plus pill buttons) above a divider, and a sidebar for profile summary and status. Page content sits in a centred column: hero copy up to 900px, the checklist card 640px, the CTA pair in a 1:2:2:1 column split so both buttons are equal. Main block top padding is 4.4rem. Spacing is generous and uneven on purpose: 8px between small controls, 18px between list items, 30px to 34px inside cards. The profile wizard shows one card at a time; the piggy bank stays sticky at 22vh beside it.

## Elevation & Depth

Mostly flat, with tonal layering: white Foam cards on Mist, a Sea-Glass diagonal panel behind the lower home page. Shadows are soft and used only to lift a card off the page, never for glow.

**Shadow Vocabulary**
- **Card lift** (`0 10px 30px rgba(18,49,58,.08)`): home checklist card.
- **Wizard card** (`0 10px 30px rgba(0,0,0,.1)`): profile question cards.
- **Primary CTA** (`0 6px 18px rgba(0,0,0,.2)`): the single primary button.
- **Floating overlay** (`0 12px 40px rgba(0,0,0,.35)`): guided-tour bubble; the two scroll buttons (down, and from v2.1.2 up, which takes the down button's place at the bottom of a page) use `0 6px 18px rgba(0,0,0,.3)`.

### Named Rules
**The Flat Until Floating Rule.** Only things that sit above the page (cards being answered, the primary action, tour and scroll overlays) get a shadow; everything inline stays flat.

## Shapes

Medium-rounded throughout (Streamlit `baseRadius = "medium"`). Nav buttons are full pills (999px); cards are 18px (22px for the home checklist card); the big CTAs 14px; answer options 12px; the tour bubble 16px. Checklist ticks are circles. Borders are hairline, in Reef Line where a control needs a 3:1 boundary.

## Components

### Buttons
Calm and decisive. **Primary** is Harbour Teal with Foam text, 72px tall, 800 weight, 14px radius, a soft lift shadow, and a `brightness(1.1)` hover. **Secondary** is Foam with a 2px teal border and teal text, flipping to a Sea-Glass fill on hover. Only one primary per screen.

### Navigation
Two rows of pill buttons (42px, 600 weight): inactive are tertiary text, the current page is a filled Harbour Teal pill. A pill-shaped theme switch and "My profile" popover sit in the same grid.

### Cards
Foam surface, 18px radius, 30px/34px padding on feature cards, soft shadow only when lifted. Bordered Streamlit containers become cards automatically.

### Answer options
52px tall, left-aligned, 12px radius, full width, behaving like tappable cards. Selected state uses the Sea-Glass fill, never colour alone (also a check or border change).

### Signature: the Piggy Bank
A pink-and-gold SVG piggy bank that fills one coin per answered question, centred beside the wizard. It is the only decorative moment, is optional, and its animation is disabled under `prefers-reduced-motion`. Pink and gold here are illustration colours, not UI tokens.

### Guided tour
A spotlight cut-out (4px teal ring, dimmed page) with a 360px speech bubble. Skippable, keyboard-escapable, and its transitions stop under reduced motion.

## Do's and Don'ts

### Do:
- **Do** keep one primary action per screen, in Harbour Teal.
- **Do** write in plain English and show how every number was made, with an honest range.
- **Do** pair every chart colour with a label, and use ▲/▼ with the blue/vermilion pair for gains and losses.
- **Do** use `light-dark()` pairs so custom CSS flips with Streamlit's theme at the same instant.
- **Do** keep text at 4.5:1 and chart marks, borders and focus rings at 3:1.
- **Do** disable animation under `prefers-reduced-motion`.
- **Do** keep the educational, not-financial-advice disclaimer visible and plain.

### Don't:
- **Don't** use gradients, glow, urgency, countdowns or "get rich" language.
- **Don't** show tickers, flashing prices, neon or red/green gambling cues.
- **Don't** add confetti, streaks, leaderboards, points, cartoon mascots or stock-photo couples.
- **Don't** reward taking more risk; the piggy bank fills for answering, not for risk.
- **Don't** use a second brand colour or a second typeface.
- **Don't** put shadows on inline elements; shadows are for things that float.

---

## Direction under consideration: photo-led cards (sample 2, 18 Dec 2026)

Status: **built in v1.8 (Home) and applied to the whole site in v1.10 (18 Dec 2026). This section now overrides the teal "Harbour" colours, names and values in the Colors section above (kept for history).** Site tokens: brand/action `#2f6db5` (dark `#7fb2ea`), ink/text/headings `#14213d` (dark `#e6f0f2`), muted `#4a5560` (dark `#b4c2c8`), page white, sidebar `#f1f5f9`, axis and neutral `#6b7885`, selected fill `#e3edf8` (dark `#1d3550`). Chart colours and the piggy bank are unchanged. Sample page: `design_samples/option2_photo_cards.html`. Dark-mode values in use: ink `#e6f0f2`, action `#7fb2ea` (button text `#0f1a1d`), muted `#b4c2c8`, eyebrow `#9fb6bc`, card border `#3a4f56`. The card outline is decorative (about 1.4:1 on white) because the photo and text already bound the card; text and button are tested at 4.5:1.

**Feel.** Clean white page, navy ink and a clear blue action colour, with photos at the top of each card. Friendlier and more visual than v1.7, but still calm and plain. Keeps every rule above (one primary action per screen, disclaimer, plain English, colour never the only signal).

**Colours (proposed tokens, to be added to `utils/config.py` in both modes):**
- Ink (headings): `#14213d`. Dark mode: to be chosen so it passes 4.5:1.
- Action blue (primary button, links): `#2f6db5`.
- Body muted: `#4a5560`. Eyebrow and notes: `#5b6772`.
- Card border: `#d6dde0` (0.5px, meets the 3:1 border rule on white only where needed; check with the tests).
- Page and card surface: `#ffffff`.

**Type.** Plus Jakarta Sans, as now. Headline 40px weight 500 (30px on phones); lede 18px; card title 19px weight 500; body 15px.

**Shapes.** Cards 12px radius with a 0.5px border and no shadow (the "flat until floating" rule still holds). Primary button 10px radius, 12px by 22px padding. Card photo 190px tall, `object-fit: cover`.

**Photo rules (new).**
- Photos show scenes, not posed people. No faces, and no stock-photo couples (as in the anti-references above). **One exception (18 Dec 2026, v2.1.1): the four creators' own photos on the About us page**, supplied by the people themselves; see the v2.1 additions below.
- Each photo has meaningful alt text.
- Files live in `assets/images/` and are named by card: `card_profile.png` (Build my profile), `card_marketsentiment.png` (Market Sentiment; replaced the example-portfolio card on 18 Dec; renamed from `card_marketmood.png` in v2.1), `card_ask.png` (Learn & Ask AI). `card_portfolio.png` is kept in the folder but not used.
- Learn photos (v1.13) are in `assets/images/learn/<topic-slug>.png`, plus `learn-header.png` (wide banner) and `check-yourself.png`; the Learn grid uses the same card as Home (`photo_card_css` / `photo_card_html`), with the title, text and source line reserving a fixed number of lines so cards in a row end at the same height.
- Photos are committed to git with the rest of the assets, not in `data/`.
- v2 tables (stocks, ranked screen, Markets) are plain Streamlit dataframes in the same palette. News sentiment and gains or losses always carry a glyph and a word (▲ positive, ▼ negative, ■ neutral), never colour alone. A missing number reads "not available". The three stock warnings sit in one warning box.
- The goal card (v1.14) keeps the same card style: goal, then target value and year (three goals only), then start amount, SIP yes/no and, for yes, how often and how much. Questions that do not apply are not shown; a one-line note says why.
- Keep image files under about 2 MB each, or compress them before committing.
- **Logo (v2.1.3).** The Pennywise logo comes in two files, one per theme (`assets/logo/pennywise-logo-dark.png`, `-light.png`): the dark logo on the dark page, the light logo on the light page, never one fixed picture. It is drawn 48 px tall in the top bar and 36 px tall in the sidebar (fixed height, width from the aspect ratio, 8px rounded corners so the dark logo's navy background reads as a small icon tile), with alt text "Pennywise logo". The tab icon is the logo's emblem for the current theme, cropped tight so it fills a 128 px square (dark tile in dark mode, light tile in light mode). The logo's empty margin is trimmed when it is drawn. One helper, `show_logo(location)` in `utils/ui.py`, draws it everywhere. At 48 px the word "Pennywise" is small but readable and the tagline is not; a wide, transparent logo would suit the top bar better.
- **v2.1 additions, same card rules.** *About us* creator cards use the flat card (12px corners, 0.5px border, no shadow) with the person's **photo as an 84px round picture** (336 x 336 px sRGB JPEG in `assets/images/about/`, `object-fit: cover`, alt text "Photo of <name>"; v2.1.1 replaced the initials block) or, if the file is missing, the old 84px rounded initials block in `brand_tint`, the name in 19px weight 500, the line "MSc. Financial Data Science, UCD" under it (13px, eyebrow colour; `CREATOR_PROGRAMME`) and a text link "LinkedIn profile" with an open-in-new icon (action blue). Feature cards on the same page are the same flat card with a Material icon and title (h5) and a 15px muted line. *Metrics box* (`metric_box_css(key)` in `utils/ui.py`, used for "How this mix behaved in the past"): a 16px-rounded panel in `brand_tint` holding white / `#18272b` tiles with a 5px action-blue left edge, 30px weight-600 value, 14px muted label, at least 118px tall; every tile has a text label and the total return carries a ▲ / ▼. Look-back buttons are a `st.segmented_control` ("1 year", "3 years", "5 years", "10 years"). The top bar has nine pages in two rows (row 1: logo, five pages, My profile; row 2: four pages, theme button). Chart money axes for a window start near the data, not at €0, and dates read "Dec 2025".

**What changes in the app (for when it is built).** Layer 2 (colour tokens, light and dark), layer 1 (`.streamlit/config.toml`), layer 3 (card and button CSS in `inject_css()`), layer 4 (`views/home.py`: hero, three cards, photos), layer 6 (logo colours in both SVGs to match the new ink and blue). The contrast tests in `tests/test_logic.py` must pass in both modes.
