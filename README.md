# FIN42330 Group Project: Return Forecasting and Pennywise

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Jupyter](https://img.shields.io/badge/Section_A-Jupyter_Notebook-F37626?logo=jupyter&logoColor=white)
![Streamlit](https://img.shields.io/badge/Section_B-Streamlit_%E2%89%A51.68-FF4B4B?logo=streamlit&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-NumPy_%7C_SciPy-150458?logo=pandas&logoColor=white)
![Tests](https://img.shields.io/badge/pytest-129_tests-0A9EDC?logo=pytest&logoColor=white)

Group project for **UCD FIN42330 Python for Financial Data Science**. **Section A** forecasts stock and bond excess returns and builds mean-variance portfolios in a Jupyter notebook. **Section B** is **Pennywise**, an educational Streamlit website that turns a risk questionnaire into an example sector portfolio and explains it with the Gemini AI. Pennywise is not financial advice.

---

## 1. Features and project structure

**Section A: return forecasting and portfolio allocation** (`Section_A_Final_Merge.ipynb`)
- A1: simple excess returns on stocks and bonds, with summary statistics.
- A2: benchmark forecast (rolling 252-month average of excess returns).
- A3: predictive regressions, a combination forecast, MSFE ratios and Diebold-Mariano tests.
- A4: rolling variance-covariance matrix forecasts.
- A5: optimal mean-variance portfolios (risk aversion 3) for the benchmark and the six models.

**Section B: Pennywise, Investing and Learning** (`Section_B/`)
- Nine pages: Home, Build my profile, My portfolio, Markets, Portfolio manager, Market Sentiment, Learn & Ask AI, Reviews & updates, About us.
- A 10-question risk questionnaire scored in Python (risk level 1 to 5, with a time-horizon cap).
- An example portfolio: a cash share plus 9 sector groups built from 11 US sector ETFs, chosen by mean-variance optimisation (SciPy).
- A target planner (bootstrap simulation), a rule-based "Why this mix?", and comparison with the levels either side.
- Portfolio manager: save and load a portfolio as JSON/CSV, drift and rebalancing examples.
- Gemini explains numbers it is given (portfolio chat, Ask AI, headline sentiment). Finnhub supplies news and quotes; Yahoo Finance (`yfinance`) supplies monthly sector prices. Saved copies in `Section_B/data/` are used if a live call fails.
- Light and dark mode, a guided tour, and peer reviews saved one file each in `Section_B/reviews/`.
- 129 automated tests (`Section_B/tests/test_logic.py`).

**Directory tree**

```text
.
├── Section_A_Final_Merge.ipynb       Section A, all five parts in one notebook (run this one)
├── A1_Complete.ipynb, A2.ipynb,      earlier separate notebooks, one per part; A3 and A5 refer to
│   A3.ipynb, Section_A4.ipynb,       CSV files that are not in the repository, so use the merged
│   A5.ipynb                          notebook above
├── Data_on_assets/                   Excel inputs for Section A
│   ├── S&P500_stock_price_index.xlsx
│   ├── US_Aggregate_bond_price_index.xlsx
│   ├── Risk-free_rate_of_return.xlsx
│   └── PredictorData2023.xlsx
├── FIN42330 Group Project.pdf        the project brief
├── LICENSE                           MIT License
├── Claude Docs/                      three Markdown notes on the project and the Section A merge
├── Section_B/                        Pennywise (Streamlit)
│   ├── app.py                        entry point: page style, top navigation, tour
│   ├── views/                        one file per page (home, profile, portfolio, manager,
│   │                                 sentiment, learn, reviews)
│   ├── utils/                        logic: config, questionnaire, portfolio, projection, explain,
│   │                                 manager, llm, news, education, charts, reviews, tour, ui,
│   │                                 profile_options
│   ├── tests/test_logic.py           automated tests
│   ├── assets/                       logo.svg, logo_dark.svg, images/ (Home card photos)
│   ├── data/                         saved prices, news, quotes and sentiment history (CSV), legacy reviews.json
│   ├── reviews/                      one JSON file per review (+ README.md)
│   ├── .streamlit/config.toml        light and dark theme
│   ├── refresh_data.py               saves backup data into data/
│   ├── requirements.txt              Section B packages
│   ├── sample.env                    template for the API keys
│   ├── README.md                     Section B guide
│   ├── CHANGELOG.md                  every version's changes
│   ├── section-b-decisions.md        design and build log
│   ├── DESIGN.md, UI_CHANGES.md      design rules and the v1.7 look-and-feel changes
├── .vscode/settings.json             VS Code uses conda as the environment manager
└── .claude/, .agents/, .codex/       Impeccable design-tool files (not part of the project code)
```

---

## 2. Prerequisites

| Need | Details |
|---|---|
| Python | 3.11 or newer (`Section_B/requirements.txt`). The notebooks were last run on Python 3.12 and 3.14. |
| Git | To clone the repository. |
| Jupyter | Any front end that can open `.ipynb` files (JupyterLab, Notebook, or VS Code). Not listed in `requirements.txt`. |
| `openpyxl` | Needed by `pandas.read_excel` for the Excel files. Not listed in `requirements.txt`. |
| Internet | Section B downloads prices (Yahoo Finance), news and quotes (Finnhub) and calls Gemini. Section A needs no internet. |
| Gemini API key | Needed for the AI features. https://aistudio.google.com/apikey |
| Finnhub API key | Needed for live news and quotes (free plan). https://finnhub.io/register |

Without the keys, Section B still runs: it shows a message, uses a built-in explanation and word-count sentiment, and falls back to the saved files in `Section_B/data/`.

---

## 3. Installation and setup

The repository folder name is `FIN42330-Python-for-FDS-Group-Project`. Run every command from the repository root unless a step says otherwise.

### macOS (Zsh / Bash)

```bash
git clone https://github.com/23Muniraja/FIN42330-Python-for-FDS-Group-Project.git
cd FIN42330-Python-for-FDS-Group-Project
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r Section_B/requirements.txt openpyxl notebook
```

Add your API keys (Section B only):

```bash
cp Section_B/sample.env Section_B/.env
open -e Section_B/.env
```

Edit the two lines so each has a key after the `=`, then save. `Section_B/.env` is listed in `.gitignore`: never commit it.

Run Section A:

```bash
jupyter notebook Section_A_Final_Merge.ipynb
```

Run Section B:

```bash
cd Section_B
python refresh_data.py
streamlit run app.py
```

Streamlit opens http://localhost:8501. Stop it with `Ctrl + C`.

### Windows (PowerShell)

```powershell
git clone https://github.com/23Muniraja/FIN42330-Python-for-FDS-Group-Project.git
cd FIN42330-Python-for-FDS-Group-Project
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r Section_B\requirements.txt openpyxl notebook
```

If activation is blocked ("running scripts is disabled on this system"), allow scripts for your user once, then activate again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

Add your API keys (Section B only):

```powershell
Copy-Item Section_B\sample.env Section_B\.env
notepad Section_B\.env
```

Run Section A:

```powershell
jupyter notebook Section_A_Final_Merge.ipynb
```

Run Section B:

```powershell
cd Section_B
python refresh_data.py
streamlit run app.py
```

### Windows (Command Prompt)

```cmd
git clone https://github.com/23Muniraja/FIN42330-Python-for-FDS-Group-Project.git
cd FIN42330-Python-for-FDS-Group-Project
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r Section_B\requirements.txt openpyxl notebook
```

```cmd
copy Section_B\sample.env Section_B\.env
notepad Section_B\.env
```

```cmd
jupyter notebook Section_A_Final_Merge.ipynb
```

```cmd
cd Section_B
python refresh_data.py
streamlit run app.py
```

> **Every time after the first setup**, activate the environment again (`source .venv/bin/activate` on macOS, `.\.venv\Scripts\Activate.ps1` in PowerShell, `.venv\Scripts\activate.bat` in Command Prompt) before running anything.

---

## 4. Configuration and usage

### Section A

1. Start Jupyter from the **repository root**, so the relative paths `Data_on_assets/...` resolve.
2. Open `Section_A_Final_Merge.ipynb` and choose **Kernel → Restart Kernel and Run All Cells**. The parts depend on each other, so run it top to bottom.
3. Settings (files, periods, window, predictors, lambda) are in one "Set up" cell near the top.

The notebook reads these files and writes none:

| File | Used for |
|---|---|
| `Data_on_assets/S&P500_stock_price_index.xlsx` | Stock index prices |
| `Data_on_assets/US_Aggregate_bond_price_index.xlsx` | Bond index prices |
| `Data_on_assets/Risk-free_rate_of_return.xlsx` | Risk-free rate |
| `Data_on_assets/PredictorData2023.xlsx` (sheet `Monthly`) | Predictors for A3 |

<!-- TODO: the notebook's intro text still mentions "PredictorData2023 - Copy.xlsx", but the cell that loads the data reads Data_on_assets/PredictorData2023.xlsx. Fix the intro text or confirm which file is intended. -->

### Section B

Run from `Section_B/`, in this order:

| Step | Command | What it does |
|---|---|---|
| 1 | `python refresh_data.py` | Saves backup prices, news and quotes into `data/` (needs internet). Optional but recommended. Without a Finnhub key it saves prices only. |
| 2 | `streamlit run app.py` | Starts the website at http://localhost:8501. |
| 3 | `python -m pytest tests -q` | Runs the automated tests (optional, needs no API keys). |

**Environment variables** (in `Section_B/.env`, template in `Section_B/sample.env`; never put real values in the README or in Git):

| Variable | Required | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | For AI features | Portfolio chat, Ask AI, headline sentiment. |
| `FINNHUB_API_KEY` | For live news and quotes | Market Sentiment page and `refresh_data.py`. |
| `GEMINI_MODEL` | No | Overrides the default model, `gemini-3.5-flash-lite`. |

**Other settings:** the theme (colours, font, corner radius) is in `Section_B/.streamlit/config.toml`; risk levels, sector groups and chart colours are in `Section_B/utils/config.py`.

### Verify it worked

| Check | Expected result |
|---|---|
| `python -m pytest tests -q` in `Section_B/` | `129 passed` |
| `python refresh_data.py` | A line like `Sector prices: <n> months saved (...)` (about 100 months), then news and quotes lines if a Finnhub key is set |
| `streamlit run app.py` | Browser opens at http://localhost:8501 showing the Pennywise home page |
| Sidebar, "Service status" | `✔ Gemini AI key found` and `✔ Finnhub news key found` when both keys are set |
| Market Sentiment page | "Source: Finnhub, live" and today's sector moves |
| Section A notebook | Runs to the last cell with no errors and shows its three figures |

More detail (user journey, manual test checklist, design decisions) is in `Section_B/README.md` and `Section_B/section-b-decisions.md`.

---

## 5. Troubleshooting

| Problem | Fix |
|---|---|
| `command not found: python` (macOS) | Use `python3` before the virtual environment is active; after `source .venv/bin/activate`, `python` works. |
| `'python' is not recognized` (Windows) | Use the launcher: `py -m venv .venv`. After activation, `python` works. If the Microsoft Store opens, turn off the "python.exe" app alias in Settings → Apps → Advanced app settings → App execution aliases. |
| PowerShell: "running scripts is disabled" | `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`, then activate again. Or use Command Prompt and `.venv\Scripts\activate.bat`. |
| `pip` installs into the wrong Python (for example conda) | Activate `.venv` first, then use `python -m pip install ...` so pip matches the active Python. |
| `streamlit: command not found` | The environment is not active, or packages are not installed. Activate `.venv` and rerun the `pip install` line. |
| Theme looks wrong, or `"theme.light.base" is not a valid config option` | Streamlit is older than 1.68. Run `pip install -U "streamlit>=1.68,<2"`. |
| `KeyError: 'brand_tint'` or other odd errors after updating files | A server left running mixes old and new code. Stop it with `Ctrl + C` and start it again. |
| Notebook: `ModuleNotFoundError: openpyxl` | `pip install openpyxl`. |
| Notebook: `FileNotFoundError: Data_on_assets/...` | Start Jupyter from the repository root, not from a subfolder, and keep `Data_on_assets/` next to the notebook. |
| `.env` is not visible | It is hidden. macOS Finder: `Cmd + Shift + .`. Windows Explorer: View → Show → Hidden items. Or open it from the terminal as shown above. |
| "Gemini key rejected" or "No Gemini key found" | Check `Section_B/.env` has a key after `GEMINI_API_KEY=` with no spaces or quotes, then restart Streamlit. |
| Yahoo Finance or Finnhub request fails | Check your internet connection. The site falls back to the saved files in `Section_B/data/`; run `python refresh_data.py` when online. |
| `Port 8501 is already in use` | Stop the other Streamlit with `Ctrl + C`, or run `streamlit run app.py --server.port 8502`. |
| Tests fail with a missing `data/sector_prices_monthly.csv` | Run `python refresh_data.py` from `Section_B/` first. |

---

## 6. Contributors and license

**Contributing**
- Work on a branch or pull before you push (`git pull`), and do not commit `Section_B/.env` or other secrets.
- Run `python -m pytest tests -q` in `Section_B/` before pushing code changes.
- Section B changes follow the steps in §0 of `Section_B/section-b-decisions.md` (version number, `CHANGELOG.md`, update list, log).
- To share a site review, commit the new file in `Section_B/reviews/` (see `Section_B/reviews/README.md`).

**Contributors**

| Name | GitHub account |
|---|---|
| Muniraja Meenatchi Sundaram | [`23Muniraja`](https://github.com/23Muniraja) (repository owner) |
| David Fernandes | [`davidferns`](https://github.com/davidferns) |
| Malavika P Ranjith | [`malavika-0i0`](https://github.com/malavika-0i0) |
| Anirudh Seshagiri | [`Spaceyy-y`](https://github.com/Spaceyy-y) |

<!-- TODO: add the group number (it is not stored in the repository). -->

**License**

Released under the [MIT License](LICENSE), copyright 2026 Muniraja Meenatchi Sundaram, David Fernandes, Malavika P Ranjith and Anirudh Seshagiri.
