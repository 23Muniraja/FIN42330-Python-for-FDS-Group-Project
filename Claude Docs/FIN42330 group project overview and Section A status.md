# FIN42330 group project: overview and Section A status

Dec 16, 2026 · @Muniraja

The group project is due **Saturday 19 December 2026, 5pm** on Brightspace. It has two sections of 50% each: Section A is return forecasting and portfolio allocation (a Jupyter notebook), and Section B is an AI-powered Streamlit website. Today is 16 December, so three days remain.

## The project in brief

| Section | Topic | Weight | Code you submit |
| --- | --- | --- | --- |
| A | Return forecasting and portfolio allocation (stocks and bonds, 1980 to 2023) | 50% | One Jupyter notebook |
| B | AI-powered website on a real financial problem | 50% | A folder that runs with `streamlit run` |

You submit two things in one Brightspace upload:

1. A zip file with the Section A notebook and the Section B folder.
2. One PDF write-up, written in the Brightspace template. It must show the group number, each member's name and student number, and each member's individual contribution. The template is not in the project folder, so download it from Brightspace.

## Section A in brief

Section A is finished at the question level. Parts A1 to A5 forecast monthly excess returns on the S&P 500 and the US Aggregate Bond Index and turn the forecasts into mean-variance portfolios.

| Part | What it does | Headline result |
| --- | --- | --- |
| A1 | Excess returns and summary statistics | Stock Sharpe 0.39, bond Sharpe 0.52 |
| A2 | Benchmark forecast: 252-month rolling average, out of sample 2001 to 2023 | MSFE stock 0.001981, bond 0.000144 |
| A3 | Five predictor regressions and their average, tested against the benchmark | No Diebold-Mariano p-value below 0.05 |
| A4 | 252-month rolling variance-covariance forecasts | Matrices symmetric and positive definite |
| A5 | Optimal weights with risk aversion 3, for the benchmark and the six models | Sharpe 0.57 (benchmark) vs 0.80 (combination) |

## Section A cross-check against the brief

I read every notebook in the folder and reran the merged version. It reproduces the saved numbers in all parts: the excess returns, the benchmark forecasts, all 12 columns of A3 forecasts, the A3 tables, the A4 matrices and the A5 weights and statistics. Each part answers its question; the gaps are written explanations and a few sentences of justification.

| Part | What the brief asks | Where | Status |
| --- | --- | --- | --- |
| A1 | Simple and excess returns, a function for five statistics, a table, an explanation | A1\_Complete.ipynb | Calculations and table done. No written explanation of the results existed. |
| A2 | In-sample and out-of-sample split, a rolling-window benchmark forecast, a function | A2.ipynb | Done and checked (period lengths, no look-ahead). |
| A3 | Five predictors, rolling OLS, combination, MSFE ratios, own Diebold-Mariano function with a stated null, discussion, figure | A3.ipynb | Done. The predictor choice is not justified in words. |
| A4 | Rolling 2 by 2 covariance forecasts with the same window | Section\_A4.ipynb | Done, with its own verification checks. |
| A5 | Weights from equation (2), returns from equation (3), statistics, six model portfolios, table and explanation, answer on economic gains, figure | A5.ipynb | Done. The Discussion cell is still a placeholder. |

Problems found while merging, none of which changed a result:

- The parts use different conventions: monthly periods in A1 to A3 and month-end dates in A4 and A5, and `stock`/`bond` in A2 and A5 against `Stock`/`Bond` in A3 and A4.
- A3 reads A2's two CSV files and A5 reads A3's two CSV files. Running A3 or A5 on its own fails unless those files already exist.
- Four parts each reload the same three Excel files.
- `Section_A_Final_Merge.ipynb` is a placeholder that prints 0 to 9 and "Hey".
- A3's `d/y` is almost the same series as `d/p` (their MSFE ratios are 0.9975 and 0.9968 for stocks), so the combination is less diverse than five predictors suggest.

## Section A: done and still to do

Done:

- A1 to A5 are coded, checked and agree with each other.
- `Section_A_Merged.ipynb` is in the project folder. It runs top to bottom with Restart and Run All and has no errors.
- A1 now has a written explanation of the summary statistics, and A5 has a written discussion. I wrote both during the merge, so the group should read them.

Still to do:

- [ ] Restart and Run All on your own machine and confirm there are no errors.
- [ ] Edit the A1 explanation and the A5 discussion into the group's own words. The brief says every member must be able to explain the code.
- [ ] Add one or two sentences in A3 saying why the five predictors were chosen, citing Rapach, Ringgenberg and Zhou (2016) and Lin, Wu and Zhou (2017).
- [ ] Decide whether to mention in the report that `d/y` is nearly the same as `d/p`, that the Diebold-Mariano test treats the models as non-nested, and that the Sharpe ratio gap in A5 is not tested.
- [ ] Copy the tables and figures into the PDF report (see the next section).
- [ ] Zip `Section_A_Merged.ipynb`, the `Data_on_assets` folder, `PredictorData2023 - Copy.xlsx` and the Section B folder. Leave the old A1 to A5 notebooks out of the zip.

## Does Section A need a separate report?

No. The brief asks for one PDF "write-up of your results/answers" for the whole project, written in the Brightspace template. Section A has no separate report. Its answers go into that one PDF, next to the three Section B items.

The Section A part of the PDF needs:

1. A1: the summary statistics table and its explanation.
2. A2: a short description of the benchmark forecast (252-month rolling average).
3. A3: the MSFE and Diebold-Mariano tables for stocks and bonds, the figure of benchmark and combination forecasts, the stated null hypothesis, and the discussion.
4. A4: a short note on the covariance forecasts. The brief asks for no table or figure here.
5. A5: the results table, its explanation, the answer to whether statistical evidence turns into economic gains, and the figure of weights and cumulative returns.

The template is on Brightspace and is not in the project folder, so I could not check its layout or page limit. It must show the group number, each member's name and student number, and each member's contribution.

## Section B in brief

Section B is a Streamlit website that calls at least one LLM through its API, reads keys from a `.env` file with empty values, and ships with `requirements.txt` and `README.md`. The chosen idea is a claim verifier for 10-K filings: the LLM extracts claims from the MD&A, Python and Pandas check them against the SEC's XBRL data, and the site shows an evidence table. The report needs three explanations: the problem, the functions with screenshots, and reflections on AI.

The full requirements, grading, report checklist and build order are in Doc.

The merge of Section A, with every change and the code that was removed, is in Doc. The merged notebook itself is `Section_A_Merged.ipynb` in the project folder.
