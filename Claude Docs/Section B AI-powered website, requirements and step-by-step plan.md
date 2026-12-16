# Section B: AI-powered website, requirements and step-by-step plan

Dec 16, 2026 · @Muniraja

Section B is worth 50% of the project. You build a Streamlit website that calls at least one large language model (LLM) through its API and helps a specific group of users with a real financial analysis problem. The lecturer runs it with their own API keys, so the folder must run on its own. The deadline is Saturday 19 December 2026, 5pm, which leaves three days.

## What Section B asks for

The brief gives the topic freely. It says to choose "a real financial analysis problem that a specific group of users faces", with examples such as an earnings call summarizer, a news sentiment dashboard, or a portfolio risk explainer. You may extend the website built in class or start a new one.

You hand in two things for Section B:

1. **A folder** with everything needed to run the website.
2. **Part of the PDF report** (the same PDF as Section A) with three explanations: the problem, the functions, and your reflections on AI.

## Mandatory requirements

Every line below comes from the brief. Missing one costs marks, especially under code quality (20%).

- [ ] Built with Streamlit, so it starts with `streamlit run app.py` (or your file name).
- [ ] Calls at least one LLM through its API (DeepSeek, OpenAI, Gemini or Claude).
- [ ] Reads API keys from a `.env` file. The submitted `.env` lists the key names with empty values, for example `OPENAI_API_KEY=`. The lecturer uses their own keys.
- [ ] Includes a `requirements.txt`.
- [ ] Includes a short `README.md` with the command to start the website.
- [ ] The folder holds every file needed to run it, including any sample data.
- [ ] Handles errors without crashing, for example a missing key or a failed API call.
- [ ] Uses well-named functions with clear comments.
- [ ] Uses each provider's cheaper models. The brief warns that development and testing should cost no more than a few euros.
- [ ] The group checks the code and results. Every member must be able to explain how the code works. AI coding assistants are allowed.
- [ ] The code is in the zip file together with Section A's notebook.

## How Section B is graded

The five criteria below add up to 100% of Section B.

| Criterion | Weight | A strong submission |
| --- | --- | --- |
| Problem and background | 20% | Names a clear, realistic problem for a specific group of users, and explains why an AI website is a good way to solve it. |
| Website functionality and use of AI | 30% | Works as described, has useful features beyond a basic chat box, and uses the LLM thoughtfully: a well-designed system message, or the LLM combined with data processed in NumPy or Pandas, or Matplotlib charts. |
| Code quality and reproducibility | 20% | Runs with `streamlit run` by following the README. Includes `requirements.txt` and a `.env` with empty values. Handles a missing key or a failed API call without crashing. Has well-named functions with clear comments. |
| Creativity and presentation | 20% | Original idea, clear and easy-to-use interface, well-organised write-up with informative screenshots. |
| Reflections on AI | 10% | Gives specific, honest examples of where AI helped and where it fell short, and discusses limits such as accuracy, cost, privacy or regulation. |

Website functionality is the biggest block. A text box that sends a question to an LLM and prints the answer will score low on it.

## What the report must contain for Section B

Section B has no separate report. It is one part of the single PDF, written in the Brightspace template. The brief names three items. The right-hand column lists what to collect while you build, because it is hard to recreate on Saturday.

| Report item | What to explain | Collect while building |
| --- | --- | --- |
| 1. Background and problem | Who the users are, what problem the website solves, and why AI is a good fit for it. | Two or three real examples of the problem, such as a claim in a 10-K that took a long time to check by hand. |
| 2. Functions of the website | What the site can do, shown with screenshots. How the main code works: how the API is called, what the system message says, how data is processed with NumPy and Pandas. | Screenshots of every screen and of an error message. The system message text. A few lines of the key functions. |
| 3. Group reflections on AI | What AI did well and where it fell short (wrong or inconsistent answers, cost, privacy, regulation). How AI tools changed the way the group learned and worked. | A running list of specific wrong or odd answers, the API cost so far, and notes on where Claude or ChatGPT helped with the code and where it broke it. |

The template also asks for the group number, each member's name and student number, and each member's individual contribution. Fill the contribution lines for Section B as you go, not on the last day.

## The chosen project in plain words

The idea you chose is a **claim verifier for company annual reports (10-K filings)**. It is the narrow core version; the optional tone-versus-numbers add-on is left for later.

**The problem.** In the Management Discussion and Analysis (MD&A) part of a 10-K, management describes the year in words: "revenue grew 12%", "margins improved", "operating cash flow increased". The real numbers sit in the financial statements. A student, junior analyst or retail investor has to read the text, find each claim, look up the numbers and do the arithmetic by hand. That is slow, so most readers skip it.

**What the website does.** The user types a company ticker and picks a year. The site then:

1. Downloads the 10-K text and the company's financial data from the SEC EDGAR website. This is free and needs no API key, but every request must carry a User-Agent header with a name and email, and the SEC allows at most 10 requests a second.
2. Sends the MD&A text to an LLM, which finds the claims that can be checked and returns them as structured data.
3. Uses Python and Pandas to calculate the real value for each claim from the filing's XBRL data (the machine-readable financial statements).
4. Shows an **evidence table**: the claim, the XBRL source, the computed value and a verdict such as supported, not supported or cannot check.

**Why AI fits, and where it must not be used.** Finding claims in free text is what an LLM is good at. Calculating the numbers is not, because an LLM can invent figures. So the LLM only reads and extracts, and Python does all the arithmetic. This split is also what the grading rubric rewards: it asks for the LLM combined with data processed in Pandas, beyond a basic chat box.

**A realistic scope for three days (a proposal, change it freely).** Check only a short list of metrics: revenue, net income, operating income, gross margin, earnings per share and operating cash flow. Anything outside the list gets the verdict "cannot check".

## How the website works

*Diagram: The LLM reads the text and Python checks the numbers (claim verifier flow · two lanes meeting in one table)*

The user gives a ticker and a year. The text lane and the numbers lane run side by side and meet at the comparison, which fills the evidence table. The LLM never calculates a number, so a wrong claim is caught by Python and not repeated by the model.

## Step-by-step build order

The brief gives no required architecture, so this order is a proposal for three days. Adjust it to how many people work on Section B. Each step ends with something you can test, so a broken step shows up early.

1. **Project set up (Wed, 1 hour).** Create the folder, a virtual environment, `requirements.txt`, the `.env` with empty key names and a stub `README.md`. Make one small call to the cheaper model of your chosen provider and print the reply. Test: the call works with your own key and gives a clear message when the key is empty.
2. **Numbers from the SEC (Wed).** Turn a ticker into the company's CIK number, download its XBRL company facts, and build a Pandas table of yearly values for the short list of metrics. Test: three companies give the revenue and net income you see in their annual reports.
3. **Text from the SEC (Wed).** Find the company's latest 10-K, download it and cut out the MD&A section. Test: the extracted text starts and ends where the MD&A does. Keep a fallback in mind: if cutting out the MD&A is unreliable, let the user paste the text.
4. **Claim extraction with the LLM (Thu).** Write the system message. It should tell the model to return only claims that contain a number or a direction, as JSON with the claim text, the metric, the period and the stated change. Parse the JSON and handle replies that are not valid JSON. Test: ten claims from one filing, checked by eye against the text.
5. **Verification in Pandas (Thu).** For each claim, look up the metric in the table from step 2, calculate the real change and compare it with the claim using a tolerance. Give each row a verdict: supported, not supported or cannot check. Test: one claim you change by hand turns "supported" into "not supported".
6. **Streamlit screens (Thu).** Add the inputs, a progress spinner, the evidence table, one Matplotlib chart of the metric behind a selected claim, and a download button for the table.
7. **Error handling and cost control (Fri).** Handle a missing key, a failed API call, a company with no XBRL data, a filing with no claims and a timeout from the SEC. Cache the SEC downloads and the LLM reply for a ticker so repeated clicks do not cost money or break the 10 requests a second limit.
8. **README, `requirements.txt`, screenshots (Fri).** Take screenshots of each screen and of one error message. Copy the system message and the key functions into the report notes.
9. **Clean-room test and zip (Sat morning).** Unzip into a new folder, create a fresh virtual environment, install from `requirements.txt`, add a key and follow only the README. Fix anything that fails. Submit well before 5pm.

## Risks and open decisions

| Item | Why it matters | Suggested handling |
| --- | --- | --- |
| Cutting the MD&A out of a 10-K | Filings are long HTML files and the MD&A has no fixed markup, so extraction can fail for some companies. | Test on three companies early. Offer a text box where the user pastes the MD&A as a fallback. |
| XBRL tag names differ between companies | Revenue can sit under more than one tag. | Keep the metric list short and try a short list of alternative tags for each metric. |
| The LLM misreads or invents a claim | A wrong claim would show a false verdict. | Ask for the exact sentence with each claim and check in Python that the number appears in the text. Record failures for the AI reflections. |
| SEC fair access | Requests need a User-Agent with a name and email, and the limit is 10 requests a second. There is no API key. | Put the User-Agent in the code or `.env`, cache downloads, and pause between requests. |
| Which LLM provider | The `.env` key names must match the provider the code reads, and the lecturer uses their own keys. | Decide one provider now and name its key in `.env`, `README.md` and the report. |
| Optional tone-versus-numbers add-on | It is extra work for an already tight schedule. | Leave it out unless the core works by Friday. |
| Who writes what | The template needs each member's contribution. | Agree the split for Section B code and report items today. |

Sources: the SEC pages [Accessing EDGAR Data](https://www.sec.gov/os/accessing-edgar-data) and [EDGAR Application Programming Interfaces](https://www.sec.gov/search-filings/edgar-application-programming-interfaces?ref=edgartools.io) for the 10 requests a second limit, the User-Agent rule, the no-key access and the API addresses (`data.sec.gov/submissions/` and `data.sec.gov/api/xbrl/companyfacts/`, with a 10-digit CIK). The requirements and grading come from the brief, `FIN42330 Group Project.pdf`.
