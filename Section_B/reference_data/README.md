# reference_data

Saved lists used by the Markets page and by the stock picks in the example portfolio.

| File | What it is |
|---|---|
| `constituents.csv` | Companies in the S&P 500 (large cap) and the S&P SmallCap 600 (small cap), each with its GICS sector and the Pennywise sector group (`group_id`). |
| `constituents_sources.csv` | Where each list came from, its licence and the date it was retrieved. |

**Source and licence.** The lists are taken from the English Wikipedia pages
[List of S&P 500 companies](https://en.wikipedia.org/wiki/List_of_S%26P_500_companies) and
[List of S&P 600 companies](https://en.wikipedia.org/wiki/List_of_S%26P_600_companies). Wikipedia text is available
under the [Creative Commons Attribution-ShareAlike 4.0 licence (CC BY-SA 4.0)](https://creativecommons.org/licenses/by-sa/4.0/).
These two files are therefore also shared under CC BY-SA 4.0: if you reuse them, credit Wikipedia and its
contributors, say what was changed (here: tickers written the way Yahoo Finance writes them, and a `group_id`
column added), and keep the same licence. The rest of this repository keeps its own licence (see `LICENSE`).

The Russell 2000 is not used. To update the files, run `python refresh_data.py` (needs internet).
