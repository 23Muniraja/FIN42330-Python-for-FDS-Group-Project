# Pennywise – changelog

## v2.1.5 – 19 Dec 2026
- **A clearer browser-tab icon.** The tab icon is still the logo's emblem for the current theme (the dark icon in dark mode,
  the light icon in light mode, swapping live with the theme button), but it is now cropped tight to the cap, coin and arrow
  so the emblem fills the tile and stays recognisable at 16 px, and it is made at 128 px instead of 64 px so it stays sharp on
  high-resolution screens. `logo_icon()` in `utils/photos.py`; `page_icon()` in `utils/ui.py` is unchanged.
- **What this cannot change.** Before the app has connected, the server's own page still names Streamlit's icon and the title
  "Streamlit" (it is in the file Streamlit sends before any app code runs), so the Streamlit icon can flash for a moment on
  load; Pennywise's icon and title replace it as soon as the app starts. A browser may also keep showing an icon it saved
  earlier until the tab is reloaded or reopened.
- Tests changed rather than added (137 in total): the icon is 128 px, fills its tile, and the light and dark icons differ.

## v2.1.4 – 19 Dec 2026
- **A Reset button on the Portfolio manager.** Once a file has been uploaded, a demo created, or an upload error shown, a
  "Reset" button appears between the load controls and the results. It forgets the loaded portfolio and so everything
  below it, clears the upload box, and puts the demo slider back at 12 months, the rebalance slider at 5 points and the
  new-money box at its starting value. It is hidden when there is nothing to clear. The reset is `reset_portfolio_manager()`
  in `utils/ui.py` (the page's widgets carry a revision number in their key, which the button raises, so they redraw fresh).
  Checked in a browser for both a demo and an uploaded file.
- 2 new tests (137 in total): the demo case, including the sliders, and an upload error on its own.

## v2.1.3 – 19 Dec 2026
- **The Pennywise logo, in both themes.** The supplied logos (`assets/logo/pennywise-logo-dark.png` and `-light.png`) replace
  the old SVG in the top bar (48 px tall), the text heading in the sidebar (36 px tall; the line "Investing and Learning"
  stays) and the generic tab icon (the logo's emblem, 64 px). The dark logo is used in dark mode and the light logo in
  light mode, chosen from `st.context.theme.type` on every run; the theme button in the top bar already reruns the page,
  so the logo swaps by itself. Every page gets it from one helper, `show_logo(location)` in `utils/ui.py`, which the top
  bar and the sidebar call, so no page copies the logic. Alt text is "Pennywise logo"; the height is fixed and the width
  follows from the aspect ratio. If a logo file is missing, the name is shown as text and the tab icon falls back to the
  old Material icon.
- The supplied files are square pictures with a solid background and a wide empty margin, so `utils/photos.py` trims the
  margin in memory and scales the logo to 3 times its display height for sharp screens. The files themselves are not changed.
- Not changed: the old `assets/logo.svg` and `logo_dark.svg` stay in the folder but are no longer used. No logo was added
  to the About page body, the Home headline or the disclaimer, because none of them had a logo or name placeholder.
- Checked in a browser on all 9 pages in dark and light mode, and with the theme switched live.
- 4 new tests.

## v2.1.2 – 18 Dec 2026
- **A go-up button on every page.** When you reach the bottom of a page, a floating ↑ button appears in the same spot where
  the ↓ button was (the ↓ button hides there, as before) and scrolls back to the top. It hides again at the top and on pages
  too short to scroll. Both buttons share one look, keep the keyboard focus ring and have text labels for screen readers
  ("Scroll to the top of the page"). Smooth scrolling is switched off for people who set "reduce motion". Checked in a
  browser on About us, Markets and Home. The code is in `site_script()` and `inject_css()` in `utils/ui.py`.
- 2 new tests (131 in total): the script holds both buttons with the right show/hide rule and passes the sanitiser rule (no
  "<" before a letter), and both buttons share the same CSS.

## v2.1.1 – 18 Dec 2026
- **About us shows the creators' photos.** Each creator card now has the person's photo as an 84 px round picture
  (alt text "Photo of <name>") in place of the initials block. The four photos are 336 x 336 px sRGB JPEGs (about 13 KB
  each, quality 82) in `assets/images/about/`, supplied by the creators. If a photo file is missing, the card shows the
  initials block as before, so the page never breaks. Names, initials, LinkedIn links and the flat card style are
  unchanged; `CREATORS` in `utils/education.py` has a new `photo` field. No other page was changed.
- **"MSc. Financial Data Science, UCD" under each creator's name.** The line is 13px in the eyebrow colour; the text is
  `CREATOR_PROGRAMME` in `utils/education.py`.
- 3 new tests (129 in total, and the card tests also check the programme line): each creator has a photo file that is a real JPEG, 336 px square, under 150 KB and sRGB;
  the page shows the photos with alt text and the four names and links in order; and with no photos the page still
  lists the names and links, using the initials.

## v2.1 – 18 Dec 2026
- **18-stock sample.** The stock screens and the example portfolios now use a fixed sample of 18 S&P 500 stocks
  (2 for each of the 9 sector groups, listed in `SAMPLE_STOCKS` in `utils/config.py`) instead of all the S&P 500
  companies. Only these 18 are downloaded, scored and ranked, so the first load is much quicker. The lists on the
  Markets page ("Who is in each index") still show every company.
- **How this mix behaved in the past.** Buttons for 1, 3, 5 or 10 years (1 year is the default). The chart and every
  number follow the choice: total return (and what €1,000 became), average yearly return, volatility, worst month,
  biggest fall, Sharpe, Treynor and beta. The numbers sit in a highlighted box. Only about 8 years of prices are
  saved (from Jul 2018), so "10 years" shows everything saved and says so. The chart's money axis now starts near the
  data and the dates read "Dec 2025".
- **Markets.** "Top 10 in each sector group" is now "Top performing stocks by sector"; the dropdown is "Sector"; the
  by-return column is just "Return"; the "Not available (left out of the score)" column is gone (a missing number
  still reads "not available" in its own cell).
- **Market mood is now Market Sentiment**, everywhere ("mood" is now "sentiment"). The page starts with "What's the
  sentiment in the market today?" followed by "Today's move by sector" (the ticker column is "ETF ticker"). The
  intro text and the "Market: United States" note are removed. Functions and files were renamed with it
  (`daily_sentiment`, `alt_sentiment_trend`, `card_marketsentiment.png`, widget key `home_card_sentiment`).
- **About us page** (new, last in the top bar): the four creators in photo-card style with a link to each LinkedIn
  profile, what Pennywise is, what every page does, and how the site keeps things honest. The guided tour has a step for it.
- **The sidebar starts closed.** It is still there (arrow at the top left) for "Take the tour", "Clear my data" and
  the key status. "Take the tour" is also on the About page.
- The top bar now holds nine pages: five in the first row, four in the second.
- **The site is now called Pennywise.** The name changed in the page title, both logos (the word's width in the SVG is
  kept), the About page, the AI prompt, the portfolio file names (`pennywise_portfolio...`), the code names that carried
  it (`pennywise-tour-tip`, `pennywiseTour`, `__pennywiseSite` and the other page ids), the web User-Agent, both
  READMEs, the design and decision records, and the project skill folder. Portfolio files saved earlier still load.
- 10 new tests (126 in total), one of them checking that the earlier site name is gone from the code and docs.

## v2.0 – 18 Dec 2026
Version 2 builds example portfolios from individual stocks, not only sector ETFs. It is one release with
v1.13 (Learn page) and v1.14 (goal page). Everything is still an educational example, not advice.
- **Dynamic risk questions.** The 10 fixed questions are replaced by a flow where each answer decides the next
  question (2 to 7 questions). The time horizon comes from the target year for house, education and retirement goals
  and is asked for the other two. Only a long horizon (3+ years) asks about experience, comfort with ups and downs, the
  example portfolios and the return goal; a nervous loss answer adds an income-and-savings question. Level = the
  lower of capacity and willingness, then the time-horizon cap. Skipped or stale answers never count.
- **Stock data (`utils/stockdata.py`).** Monthly prices from Jul 2018 (stocks, S&P 500, sector ETFs) from Yahoo
  Finance, SOFR from the NY Fed as the risk-free rate, beta worked out here from 60 monthly returns (at least 36),
  P/E, debt-to-equity and return on equity. A missing number reads "not available". Retries with waiting, and every
  download has a saved copy in `data/` (not committed).
- **Three portfolios on My portfolio.** The risk-level mix (as before), the mix with the highest Sharpe ratio and
  the mix with the highest Treynor ratio, all with the same cash share, 25% cap and 2% floor; both ratios use SOFR.
  Inside each sector the top 5 stocks by our score share the weight. Each portfolio has its own "Why this mix?"
  and "Why these stocks?" text from computed numbers.
- **Stock score and ranked screen.** Equal-weight average of 0-100 ranks inside a sector group on Treynor ratio,
  beta, P/E, 1-year and 3-year return against the sector, and return on equity (debt-to-equity if missing). The
  screen shows every number with its rank and says which numbers are missing.
- **Change weights and replace stocks.** Pick a stock and type a new weight (the others move in proportion so the
  total stays 100%), or replace a stock from its sector's ranked list. Weights are re-checked after each change and the
  explanation says which stocks you chose. A regular (SIP) amount is split by the weights.
- **Markets page.** Top 10 stocks of each sector group by score and by return (1 or 3 years, period shown), and the
  lists of the S&P 500 (large cap), the S&P SmallCap 600 (small cap) and the 11 sector indices. The lists come from
  Wikipedia (CC BY-SA 4.0) and are saved in `reference_data/` with the source and date. The sector ETF holdings
  option is written down in `future_work.md`.
- **Per-stock news.** On demand, for the stocks in your mix: Finnhub company news (the free plan allows it), scored by
  the AI 40 headlines at a time, saved per stock apart from the sector history. Shown next to the score, not inside it.
- **Stronger warnings** on My portfolio and Markets: the back-test is in-sample, past outperformance does not predict,
  and stock choices use past data and are not recommendations.
- **Portfolio manager and files.** Files now list stocks and cash (and which of the three portfolios); old ETF
  files still load. The planner, the AI facts and the explanations use the stock portfolio.
- Fixes found while building: the ticker `CASH` (a real company in the S&P 600) is reserved for cash; a missing P/E
  never shows as "None".
- 50 new tests since v1.14 (116 in total), including a scan that no new text says buy, sell, recommend or should (only
  denials such as "not recommendations" are allowed).

## v1.14 – 18 Dec 2026
The "Your goal" step is simpler and only asks for a target where one makes sense.
- **Five goals.** Building general savings, House or rent deposit, Further education, Retirement, Not sure yet.
  "Travel or a big purchase" is removed (an old profile with it is read as "Not sure yet").
- **Target only where chosen.** Target portfolio value and target year are asked only for House or rent deposit,
  Further education and Retirement. For the other two goals there is no target, no target year and no target
  planner: the My portfolio page shows a short note that says why. The rule "target must be bigger than the
  starting amount" now applies only where a target exists.
- **Same questions for every goal.** (1) How much could you invest to start? (2) Would you like to follow a
  systematic investment plan (SIP)? Yes / No. (3) Only for Yes: how often (Monthly or Annual) and how much each
  time. The old "every month" question is replaced. A profile that only has the old monthly amount is read as a
  monthly SIP (0 means No). An annual amount is spread over 12 months in the planner.
- **One set of goal questions in two places.** The profile card and the "My profile" pop-up use the same code
  (`goal_inputs` in `utils/ui.py`); the pop-up is no longer a form, so target fields appear as soon as the goal
  changes. The rules are in `utils/profile_options.py` (`goal_fields`, `goal_error`, `sip_settings`,
  `monthly_equivalent`, `merge_goal`).
- **SIP is Yes by default** for a new profile (amount 100, Monthly); change it to No if you do not want a plan.
- Readers updated: target planner (My portfolio), AI facts (`build_portfolio_facts` now says "target: none" or
  gives the regular plan), Portfolio manager top-up default, and the tour text.
- **Fixes found in the browser check.** (1) The "My profile" pop-up could show an old goal after the profile card
  or the planner changed the profile; its widgets now get new keys each time the profile changes
  (`profile_rev`, `editor_prefix`). (2) A leftover variable made My portfolio fail for goals without a target
  (caught by a test).
- 14 new tests (66 in total).


## v1.13 – 18 Dec 2026
The Learn page is now a grid of photo cards with live examples and a short quiz on every topic (Option B).
The Ask AI chat tab, the topic text and the sources are unchanged.
- **Photo-card grid.** A wide header photo, the "general information vs. personal advice" note, a progress line
  ("Opened X of 11 topics · quiz taken on Y") and 11 cards, three per row. Each card has a photo, a short title, a
  one-line hook, a short source line and a "Read →" link. The photos are in `assets/images/learn/` (alt text in
  `utils/education.py`); a missing photo shows a flat block. The Home and Learn cards share one look
  (`photo_card_css` and `photo_card_html` in `utils/ui.py`; Home was changed to use them).
- **Open a topic.** The topic opens as its own screen with "← All topics", the photo, the text and the sources,
  and "previous / next topic" buttons.
- **Try it (live examples).** Diversification: pick 1 to 9 sectors and see the typical yearly risk fall (real sector
  data). Sectors: pick a sector and see its style, volatility and past average return. Cash and inflation: set cash,
  interest, inflation and years, and see what the money buys. Rebalancing: let a shares and cash mix drift for a year
  and see how much to move back. Spotting scams: tick the red flags in three invented offers. The maths is in
  `utils/learn_activities.py`; the old two charts now sit inside the Diversification and Sectors topics.
- **Check yourself.** Three questions per topic, marked on the spot with a one-line reason for each answer. The
  options are shuffled the same way every time. There are no points, streaks or badges: a card only says
  "✓ Read" or "✓ Quiz 2/3". Progress lives in the browser tab and is removed by "Clear my data".
- 5 new tests (57 in total).


## v1.12 – 18 Dec 2026
- **Steadier AI.** Checked on 18 Dec: the "ServerError" on Market mood was Google answering
  "503 UNAVAILABLE: this model is currently experiencing high demand". It comes and goes (in a test about half of
  the scoring calls failed, with plain and JSON answers alike), and it is not a wrong key or model name. `ask_gemini`
  now tries up to 3 times (waiting 2 s, then 5 s; `RETRY_WAITS` in `utils/llm.py`) for 500, 502, 503 and 504 busy
  answers only. Key errors, quota errors and wrong model names are not retried. If it still fails the message now says
  "Gemini is busy right now" instead of "couldn't be reached (ServerError)".
- **Reviews & updates: latest 5 updates.** "Updates from the developers" shows the 5 latest; the rest are in a closed
  expander "Show all updates (N)" (`split_updates` in `utils/reviews.py`).
- 3 new tests (52 in total).

## v1.11 – 18 Dec 2026
Two shorter lists. The maths, the AI and the saved data are unchanged.
- **Market mood lists 10 headlines, not all of them.** All headlines (up to 40) are still fetched, scored by the AI
  (after the US filter from v1.10) and saved, so the mood, the sector chart and the 5-day trend still use every
  one. Only the list under "See the headlines" is shortened to 10: headlines from major sources first
  (newest first), then the most recent others, with no duplicates (`select_display_headlines` in `utils/news.py`).
  `MAJOR_SOURCES` in `utils/config.py` holds the list: Reuters, CNBC, Bloomberg, Financial Times,
  Wall Street Journal, Associated Press (a name matches if it contains one of them, ignoring capitals).
  A note says "Showing 10 of 40 headlines: the most recent and major sources."
- **Reviews & updates shows the 5 newest reviews.** Newest first by their saved date; older ones are in a closed
  expander "Show all reviews (N)". Saving, loading and damaged-file handling are unchanged. Reviews from
  `data/reviews.json` are sorted by their saved date too (this also fixes a month-order slip: "30 Nov" used to
  sort after "16 Dec" as text).
- 7 new tests (49 in total).

## v1.10 – 18 Dec 2026
**One look for the whole site, the US market stated and applied to the news, and a better tour.**
- **Theme on every page.** The photo-led colours (navy ink `#14213d`, action blue `#2f6db5`, white page, muted
  text `#4a5560`) now drive the whole site, not only Home: Streamlit theme (`.streamlit/config.toml`), the colour
  tokens (`utils/config.py`: `brand`, `brand_dark`, `brand_tint`, `text`, `text_secondary`, `check`, `axis`,
  `neutral`, `grid`), both logos, buttons, nav pills, focus ring, tour ring and charts' text. Dark mode: action
  blue `#7fb2ea`, muted `#b4c2c8`. Chart colours (colour-blind-safe blue, vermilion, aqua) and the piggy bank
  are unchanged. The Home-only colour names (`ink`, `action`, ...) are now the same values as the site tokens.
  Cards use 12px corners; the old big-button CSS was removed.
- **US market.** The site now says plainly that it follows the US market (`MARKET_NOTE` in `utils/config.py`):
  a new "Which market does this cover?" box on Home and a market line on Market mood. The AI also marks each
  headline as mattering for US stocks or not; headlines that don't are left out of the mood (if fewer than 5
  would be left, all are kept; with no AI the word-count fallback keeps everything). Prices and the example
  portfolio were already US sector ETFs in US dollars.
- **Tour.** Steps now highlight the top-bar button and the Home card together for Build my profile, Market mood
  and Learn & Ask AI (they open the same pages). The spotlight can have several holes, and a target missing
  from the current page is skipped.
- A failed AI scoring answer is no longer kept for 15 minutes, so a short Google outage fixes itself.
- 5 new tests (42 in total).
- The third Home card is now titled "Learn & Ask AI" (was "Ask AI"), the same name as its top-bar button; the tour text matches.

## v1.9 – 18 Dec 2026
Speed only: no change to how any page looks or what it calculates.
- When the site is first opened, it now loads the slow data in the background (`utils/preload.py`): today's
  sector prices, the latest news, the AI scores for the headlines, and the sector price history. By the time
  you click Market mood, My portfolio, Portfolio manager or Learn, the data is usually ready, so you no longer
  wait there. It happens while you answer the profile questions.
- Nothing is fetched twice: if you open a page while the background job is still running, the page waits
  for that same job. A failed download is forgotten, so the next visit tries again.
- The page loaders (`cached_news`, `cached_quotes`, `cached_prices` in `utils/ui.py`, and the AI scores on
  Market mood) now share this one store. "Refresh news and prices" clears it too.
- If anything fails in the background, nothing shows: the page simply loads the data itself as before.
- 2 new tests (37 in total). Measured on this computer: the Home page appears in about 1 s, the background
  job finishes in about 7 s, and Market mood then opens in about 0.4 s.

## v1.8 – 18 Dec 2026
Home page only: the photo-led card design (option 2 in `DESIGN.md`). Other pages, maths, AI and data are unchanged.
- New Home: headline and three photo cards (Build my profile, Market mood, Ask AI), each with a "Get started"
  link. The checklist card, the diagonal panel and both big buttons are gone: the profile card is the way in,
  so a separate "Start" button would repeat it. The tour's last step now points at the profile card.
- Photos are in `assets/images/`. `utils/photos.py` shrinks each one once to a small JPEG (about 75-100 KB)
  so the page loads fast. If a photo is missing, a flat block with the title shows instead.
- Card text, target page and alt text live together in `HOME_CARDS` in `utils/education.py`.
- New colours in `utils/config.py` (light and dark): `ink`, `action`, `on_action`, `muted`, `eyebrow`,
  `card_border`. Only the Home page uses them; the rest of the site keeps the v1.7 teal for now.
- Cards: 12px corners, 0.5px outline, no shadow. The card outline is decorative (about 1.4:1 on white), because
  the photo and text already show where the card ends; all text and the button meet 4.5:1.
- 3 new tests (35 in total).

## v1.7 – 17 Dec 2026
Look and feel only: no change to pages, maths, AI or data. The design rules are written down in
`DESIGN.md`; `UI_CHANGES.md` lists every old and new value.

**Colours** (`utils/config.py`, `.streamlit/config.toml`)
- New "Calm Clarity" water-tone palette for light and dark mode. Chart roles use colour-blind-safe
  hues: Defensive blue `#0072B2`, Cyclical vermilion `#D55E00`, Cash aqua `#009E73` (dark mode:
  `#56B4E9`, `#E69F00`, `#009E73`).
- Gains and losses are blue and vermilion with ▲ / ▼, never red against green.
- Text, muted text, borders and axis lines are darker, so text meets 4.5:1 and chart marks and
  borders meet 3:1 (measured by a new test). New keys `on_brand` and `warning`; the Home ticks are teal.
- Streamlit theme: added `linkColor` and `borderColor` for both modes.

**Charts** (`utils/charts.py`)
- Bar-segment labels use a colour chosen for each segment (white on blue, near-black on orange and aqua).
- Market mood rows start with ▲, ▼ or –, so mood does not depend on colour.

**Icons**
- Emoji replaced by Streamlit's Material icons (`:material/name:`) in the navigation, page titles,
  headings, buttons, expanders, toasts and notes. Removed outright: 🎉, 🙌, 👋, 👇.
- Guided-tour text is plain (the tour is JavaScript and cannot show Material icons). The theme
  button says "Dark mode" / "Light mode". The sidebar key status reads "✔ … found" / "✖ … missing".
- Market mood trend uses ▲ / ▼ / –.

**Keyboard**: a 3px teal focus outline on buttons and links.

**Tests**: 32 automated tests (4 new: palette contrast in both modes, bar-label contrast, gain/loss
colours, no emoji left in the code); all 7 pages load without errors in Streamlit's `AppTest`.
**Not yet done:** a look at the changed pages in a real browser, in light and dark mode.

## v1.6 – 17 Dec 2026
**Look and feel**
- 🌙 **Dark mode / ☀️ Light mode** button in the top bar (it drives Streamlit's own theme switch, so
  the ⋮ menu works too). Both colour sets are in `.streamlit/config.toml`. Custom parts (cards, home
  page, buttons, piggy text, tour bubble) use CSS `light-dark()`, and charts redraw in a dark palette
  (`DARK_COLOURS`, `SURFACE` in `utils/config.py`). The logo has a dark version (`assets/logo_dark.svg`).
  After a switch, a hidden button makes Python rerun so the charts change at once.
- Guided tour is now a **spotlight**: it dims the page, rings each part of the top bar in turn and
  explains it in a speech bubble (Skip, Back, Next, Esc). The last step opens Build my profile.
- Piggy bank appears only from the **first risk question** (not on the profile-setup cards), centred
  in the right half; the progress bar counts questions.

**Content**
- "Why this mix?" is shorter: two summary lines and a five-column table with a short reason per group
  (full reasons in "Detailed reasons").
- The "Keep this portfolio" and Portfolio manager texts say the file is a list of **sample ETFs**
  standing in for each sector group: examples, not recommendations.

**Reviews**
- Each review is saved as its own file in `reviews/` (tracked by git), so testers share reviews by
  committing and pushing; nobody edits the same file, so there are no merge conflicts.
  `data/reviews.json` from earlier versions is still read. See `reviews/README.md`.

**Fixes found while testing**
- Streamlit's HTML sanitiser silently deleted the whole site script because a JavaScript string
  contained HTML tags; those `<` are now written as `\x3c`.
- Bar-segment gaps were white lines in dark mode; they now use the card colour.

**Tests**: 28 automated tests (2 new: review files, short reasons), all 7 pages load without errors,
14 browser checks (tour spotlight on the right element, Back/Skip, theme switch both ways, piggy
timing and position, review saved as a file, no JavaScript errors), and light/dark screenshots.

## v1.5 – 17 Dec 2026
**Portfolio model**
- 11 sector ETFs combined into **9 sector groups** (`GROUPS` in `utils/config.py`): Technology &
  Communication (XLK+XLC), Industrials & Materials (XLI+XLB), Consumer Discretionary, Financials,
  Energy, Real Estate (cyclical); Health Care, Consumer Staples, Utilities (defensive). Staples and
  Discretionary stay separate to keep the defensive/cyclical split. Each group's return is the
  equal-weighted average of its ETFs; the optimiser, "Why this mix?", comparison, back-test, target
  planner and Learn charts all use the groups. Portfolio files still list the 11 real ETFs (a group's
  share split equally) and the Portfolio manager shows drift per group. News is mapped to the groups.

**Pages**
- Build my profile: question cards on the left half, piggy bank and progress on the right half,
  staying in view while you scroll. "Target amount" renamed "Target portfolio value".
- Floating ↓ button (every page): scrolls to the bottom, hides there, comes back when you scroll up.
- 👤 My profile pop-up in the top bar: view and change name, age, gender, occupation, goal, target
  value, target year, starting and monthly amounts from any page; a link to change questionnaire
  answers. Saving resets every widget holding an old copy, so no stale values show anywhere. The
  target planner's three inputs now also update the profile.
- Comparison chart: fixed overlapping labels. Streamlit's own chart theme squashed the rows into one;
  all charts now use Pennywise's styling only (`theme=None`).
- Past back-test chart: the final value is written at the end of the line.
- "Why this mix?": ⓘ help on the reasons column (double-click a cell to read it) and a
  "Read every reason in full" section.
- Portfolio chat: the question box sits under the conversation instead of being pinned to the window,
  so the page no longer jumps to the bottom on its own; the disclaimer is now the last thing on the page.
- Chat icons: person icon for you, a sparkle icon for the AI (both chats).
- Fixed: rebalancing amounts could be off by fractions of a cent after a file was saved and reloaded
  (target weights are now rescaled to exactly 100%).

## v1.4 – 17 Dec 2026
- Guided tour (`utils/tour.py`): 8 pop-up cards shown the first time someone opens Home, each with
  Skip tour, Back and Next and a progress bar. The last card offers "Build my profile" or "Explore on
  my own". Shown once per browser session (closing it with ✕ or Esc also counts as done);
  "🧭 Take the tour" in the sidebar restarts it from any page.

## v1.3 – 17 Dec 2026
- Level 5 (Adventurous): risk aversion λ lowered from 2 to 1 (`RISK_LEVELS` in `utils/config.py`).
  With real data its whole portfolio is now about 73% cyclical (was 53%), with shares-part volatility
  about 16% (was 14.5%), so it differs clearly from level 4.
- Logo: fixed spacing so "Pennywise" no longer touches the BETA badge.
- Navigation: a custom two-row bar (`top_nav` in `utils/ui.py`) so every section is always visible;
  Streamlit's own top bar hid three tabs behind "3 more". The current page is highlighted.
- Home: less empty space above the "Investing and Learning" heading; Streamlit's header is now see-through.
- Fixed: `st.html` strips inline SVG pictures, so the piggy bank and the green ticks on the home page
  were invisible. The piggy bank is now an image (its fill animation still plays); the ticks are plain HTML.
- Testing round (17 Dec): new `tests/test_logic.py` (25 automated checks) plus a scripted click-through in
  Chrome on real data. Fixes from it:
  - Portfolio manager: after uploading a file, creating a demo was undone by the next click (the upload
    was re-read on every refresh). A file is now read only when a new one is uploaded.
  - Top-up plan: amounts under €1 were dropped without sharing their money out again (e.g. €149.19 of
    €150 allocated). Now always adds up to the full amount.
  - Saving reviews and mood history no longer crashes a page if the data folder can't be written.
- Note: after updating files, stop the server (Ctrl + C) and start it again. A server left running
  can keep old settings in memory and show errors such as `KeyError: 'brand_tint'`.

## v1.2 – 17 Dec 2026
**Design**
- New look, design option C ("Calm Clarity"): light background, deep-teal text, teal buttons,
  Plus Jakarta Sans font (`.streamlit/config.toml`), Pennywise logo in the top bar (`assets/logo.svg`).
- Home page: centred headline, white checklist card with the three steps, two equal teal buttons.

**Portfolio maths**
- Every sector now keeps at least 2% of the shares part (`MIN_SECTOR_WEIGHT` in `utils/config.py`),
  so all 11 sectors are always held. With real data the cyclical share now rises steadily with the
  risk level (about 21% at level 1 to 53% at level 5 of the whole portfolio).

**New features**
- *Why this mix?* (`utils/explain.py`): a rule-based reason for every sector's share, worked out from
  the optimiser's own numbers (risk and expected-return ranks; at the 25% maximum, the 2% minimum or
  in between). The AI gets these reasons as facts and may not contradict them.
- *Compare with the levels either side*: the user's portfolio next to one level more cautious and one
  more adventurous, with past statistics.
- *Portfolio manager* (`views/manager.py`, `utils/manager.py`): download the portfolio as JSON or CSV
  (amount, weights, prices, units), upload it later, see drift (target vs current weights at today's
  prices) and two rebalancing examples (sell/buy back to target, or top up with new money only).
  A demo creates a portfolio "invested" 3–36 months ago using real past prices. Nothing is stored.
- *5-day mood trend* (Market mood page): scored headlines saved in `data/sentiment_history.csv`,
  averaged per day with a 3-day rolling average and an improving / steady / worsening label.

**Other**
- README: step-by-step instructions for running on a Mac.
- Friendlier messages for unreadable portfolio files.

## v1.1 – 17 Dec 2026
- Name: Pennywise – Investing and Learning; navigation tabs along the top.
- Profile as step-by-step animated cards with a piggy bank that fills as questions are answered;
  ℹ️ explanations for every option; exact € amounts plus target amount and year.
- Interactive Altair charts (hover for values); target planner (bootstrap simulation).
- Portfolio chat and Ask AI chat with a fixed question box and scrolling conversation.
- Reviews & updates page.

## v1.0 – 16 Dec 2026
- First version: profile, 10-question risk questionnaire, sector mean-variance portfolio with a cash
  share, back-test, Gemini explanation, Finnhub news sentiment, sourced Learn page, fallbacks when a
  key or data is missing.
