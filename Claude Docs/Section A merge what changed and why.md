# Section A merge: what changed and why

Dec 16, 2026 · @Muniraja

`Section_A_Merged.ipynb` joins A1 to A5 into one notebook that runs from top to bottom with no errors and reproduces every number from the five separate notebooks. It sits in the project folder next to the old notebooks, which were not changed.

## What the merged notebook is

To run it, open it, choose Restart and Run All, and keep these files in the same folder:

- `Data_on_assets/` with the three Excel files (stock index, bond index, risk-free rate)
- `PredictorData2023 - Copy.xlsx`, sheet `Monthly`
- Python packages: numpy, pandas, matplotlib, scipy, openpyxl

The notebook has 56 cells (27 code, 29 markdown), three figures and no saved files. Each part passes its results to the next one in memory, so there are no CSV files to create first.

## Conventions every section follows now

The five notebooks disagreed on the date type and on the asset names. The merged notebook uses one choice for each.

| Item | A1 | A2 | A3 | A4 | A5 | Merged notebook |
| --- | --- | --- | --- | --- | --- | --- |
| Date index | Monthly period | Monthly period | Monthly period | Month-end date | Month-end date | Monthly period |
| Asset names | Excel headers (`stock index price`, ` Bond index price  `) | `stock`, `bond` | `Stock`, `Bond` | `Stock`, `Bond` | `stock`, `bond` | `Stock`, `Bond` |
| Rolling window | not used | 252 | 252 | taken from the in-sample length (252) | 252 | one setting `WINDOW = 252`, used by A2, A3, A4 |
| Where settings live | inline | inline | inline | inline | inline | one Set up cell: files, periods, window, predictors, lambda |
| Asset Excel files read | 3, in A1 | 3, again | 0 (used CSV files) | 3, again | 3, again | 3, once, in A1 |

The one rule that holds in every part: a forecast, covariance matrix or weight stored under month t uses data up to month t-1 only, and is compared with the return of month t.

## Files each section needs

Before the merge, sections passed data to each other through CSV files, so they had to be run in the order A2, A3, A5 and the files had to be in the folder. Now only A1 and A3 read files from disk, and nothing writes files.

| Section | Read before | Reads now | Wrote before | Writes now |
| --- | --- | --- | --- | --- |
| A1 | `Data_on_assets` (3 files) | `Data_on_assets` (3 files) | nothing | nothing |
| A2 | `Data_on_assets` (3 files) | nothing (uses A1's excess returns) | `excess_returns.csv`, `benchmark_forecast.csv` | nothing |
| A3 | `PredictorData2023 - Copy.xlsx`, `excess_returns.csv`, `benchmark_forecast.csv` | `PredictorData2023 - Copy.xlsx` (uses A1 and A2 results from memory) | `A3_stock_forecasts.csv`, `A3_bond_forecasts.csv` | nothing |
| A4 | `Data_on_assets` (3 files) | nothing (uses A1's excess returns) | `A4_covariance_forecasts.csv`, `A4_Sigma_forecasts.npy` | nothing |
| A5 | `Data_on_assets` (3 files), `A3_stock_forecasts.csv`, `A3_bond_forecasts.csv` | nothing (uses A1 to A4 results from memory) | `A5_portfolio_statistics.csv`, `A5_weights.csv`, `A5_portfolio_returns.csv` | nothing |

The CSV and `.npy` files that are already in the folder were left where they are. The old notebooks still use them, but the merged notebook does not.

## What changed in each section

The calculations in A2, A3, A4 and A5 were not changed. The changes are about where data comes from, names and dates, and removed duplicates.

**A1**

- `summary_statistics` is unchanged.
- Data loading now uses A4's `load_series`, which reads each file separately and takes its first column. Before, A1 and A2 depended on the long Excel header text (`stock index price`, ` Bond index price  ` with a trailing space).
- Excess returns now come from A2's `make_excess_returns`, so there is one calculation instead of one in A1 and one in A2.
- The check that price months match risk-free months is now an `assert`, so the notebook stops if the dates do not line up.
- New: a written explanation of the results.

**A2**

- `split_sample`, the loop version of `benchmark_forecast`, `run_checks`, `msfe`, and both text cells are kept. References to "Q3" and "Q4" now read A3 and A4.
- The data loading, the column rename, the repeated `describe` and the CSV writes were removed.
- The `msfe` function moved up so A3 can use it.

**A3**

- The regression, combination, Diebold-Mariano and evaluation code is unchanged, and the discussion is kept word for word.
- It no longer reads and renames the two A2 CSV files. It uses `excess` and `fc_bench` from the earlier cells.
- It uses A2's `msfe` and the shared `WINDOW` and `PREDICTORS` settings.
- The check that the forecast months match the benchmark months moved here from A5.

**A4**

- `rolling_cov_forecast` is unchanged apart from the date type: the table now has a monthly period index like the other parts, and printed dates use `strftime`.
- The window is passed in as `WINDOW`, so A2, A3 and A4 cannot drift apart. The check that A4's months match the benchmark months is kept.
- The verification block, summary table and figure are kept.

**A5**

- `optimal_weights`, `portfolio_excess_return`, `run_portfolio`, the three checks and the figure code are kept.
- The whole Set up section (a copy of A1, A2 and A4) was removed.
- The model forecasts are taken straight from A3's two tables instead of from CSV files.
- The results table uses A1's `summary_statistics`, so `performance_stats` is gone.
- The Discussion was a placeholder and is now written.

## Code that did nothing

These pieces ran (or sat in the notebook) without changing any result, table or figure, so they are not in the merged notebook.

| Section | Code | Why it had no effect |
| --- | --- | --- |
| A1 | The empty last cell | Contains nothing. |
| A1 | The `.head()` displays of prices, risk-free rate and simple returns | Only printed a preview. Later steps never use what they show. |
| A2 | The commented `START`, `END` settings and the commented one-line rolling-mean function | Comments never run. The idea survives as check 3 inside `run_checks`. |
| A2 | The column rename cell | Only needed because the Excel headers were long. The new loader names the columns directly. |
| A2 | The `describe()` cell | Printed the same table as A1's `describe()`. |
| A2 | `to_csv` for the excess returns and the benchmark forecast | Wrote files only so A3 could read them. |
| A3 | `stock_ratios`, `bond_ratios`, `stock_benchmark_msfe`, `bond_benchmark_msfe` | Calculated in the MSFE cell and never used. `evaluate_forecasts` recalculates everything. |
| A3 | The second `msfe` and the second `window = 252` | Copies of A2's `msfe` and of the shared window setting. |
| A3 | `to_csv` for the stock and bond forecasts | Wrote files only so A5 could read them. |
| A4 | The "Initial Set Up Outlay" note and its repeated imports | The note itself says it is not needed in the combined solution. |
| A4 | `cov_table.to_csv` and `np.save` | Nothing reads these files. |
| A5 | The Set up section (data loading, benchmark forecast, covariance forecast) | Rebuilt A1, A2 and A4 so A5 could run alone. |
| A5 | `load_model_forecasts`, the "files not found" branch and the `if` for the combination line in the figure | Only handled the case where A3's CSV files were missing. |
| A5 | `performance_stats` | A second copy of A1's annualising code. |
| A5 | The three `to_csv` lines at the end | Nothing reads these files. |
| Folder | `Section_A_Final_Merge.ipynb` | A placeholder that prints 0 to 9 and "Hey". It was not edited. |

One extra the brief did not ask for was kept: A4's figure of rolling volatility and correlation. It does run and it helps explain the A5 weights.

## Code that was repeated and now appears once

| What | Where it appeared before | Where it is now |
| --- | --- | --- |
| Reading the three Excel files and matching months | A1, A2, A4 (as `load_series`), A5 | A1 |
| Simple and excess return calculation | A1 inline, A2 as a function, A4 inline, A5 inline | `make_excess_returns` in A1 |
| `benchmark_forecast` and `split_sample` | A2 and a copy in A5 | A2 |
| `rolling_cov_forecast` | A4 and a copy in A5 | A4 |
| `msfe` | A2 and A3 | A2 |
| Annualised mean, volatility and Sharpe ratio | `summary_statistics` in A1 and `performance_stats` in A5 | `summary_statistics` in A1, reused in A5 |
| Window length, sample dates, predictor list, lambda | Typed again in A2, A3, A4 and A5 | One Set up cell |
| Imports and display settings | Every notebook | One Set up cell |

## Added during the merge

I wrote the items marked "new text". Read them, check the numbers against the notebook, and rewrite them in the group's words.

| Where | What | Kind |
| --- | --- | --- |
| Top of notebook | Title, table of parts, files needed, packages, the shared conventions | New text |
| Set up | One cell with imports and all settings (files, periods, window, predictors, lambda) | New code |
| A1 | Explanation of the summary statistics, written in the plain style of A2's text cells | New text |
| A1 | `assert` that price months and risk-free months match | The old print check, now stopping the notebook on a mismatch |
| A3 | `assert` that the forecast months equal the benchmark months | Moved from A5 |
| A4 | `assert` that the covariance months equal the benchmark months | Moved from A5 |
| A5 | The Discussion: what the table shows, the answer on economic gains, four limitations | New text |
| A5 | One sentence in Step 2 saying the statistics reuse A1's function | New text |

The A5 discussion makes these points, so the group can confirm it agrees with each one:

- Four of six models have a clearly higher Sharpe ratio than the benchmark, and the combination reaches 0.80 against 0.57.
- The A3 evidence is weak (no p-value below 0.05, smallest 0.11), yet the portfolios gain, because the weights magnify small forecast differences. A 0.1% a month higher bond forecast raises the bond weight by about 2.5.
- Limits: the Sharpe gap is not tested, the weights are unconstrained (stock weight -3.1 in March 2009, bond weight 16.1 in January 2009), there is one sample and one window, and the cumulative return is a running sum.

## How the merge was checked

I ran the merged notebook from a clean start and compared its results with the saved results of the original notebooks:

| Compared | Against | Result |
| --- | --- | --- |
| Excess returns (528 months) | `excess_returns.csv` | Equal |
| Benchmark forecasts (276 months) | `benchmark_forecast.csv` | Equal |
| A3 stock and bond forecasts, all six columns | `A3_stock_forecasts.csv`, `A3_bond_forecasts.csv` | Equal |
| A3 MSFE ratios, Diebold-Mariano statistics and p-values | The tables printed in `A3.ipynb` | Equal |
| A4 first and last matrices, symmetry and positive definiteness | The output printed in `Section_A4.ipynb` | Equal |
| A5 weights, portfolio returns and statistics for all seven portfolios | The A5 CSV files | Equal |

The notebook's own checks (A2 `run_checks`, A4 verification, A5 hand calculation) all pass, and the three figures render.

Files in the project folder: the only change is the new `Section_A_Merged.ipynb`. Every other file kept its original size and modification time, including the old A1 to A5 notebooks, the CSV files, the data and the placeholder `Section_A_Final_Merge.ipynb`. Rename or delete the placeholder yourself if you want the merged notebook to take its name.

Not checked: I ran the notebook on Python 3.13 with pandas 3.0, not on your Anaconda setup. The code uses no recent-only features, but run it once on your machine before submitting.
