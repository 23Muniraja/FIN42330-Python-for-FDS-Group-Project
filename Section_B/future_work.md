# Future work

Ideas and options that were not built (or were put aside) so far. Each one says why.

## Constituent lists: try the sector ETF holdings files (SPDR) if the Wikipedia lists fail

**What is used now (v2).** The stock lists (S&P 500 and S&P SmallCap 600, with each company's GICS sector) are
read from the English Wikipedia pages "List of S&P 500 companies" and "List of S&P 600 companies". Wikipedia text
is licensed under **CC BY-SA 4.0**, which allows copying and saving the list in this repository if the source is
credited and the copy keeps the same licence. The saved copy is `reference_data/constituents.csv`; where it comes
from, the date and the licence are in `reference_data/constituents_sources.csv` and on the Markets page.

**The option to try later: the SPDR sector ETF holdings files.** The holdings of the 11 sector ETFs are
published as Excel files, for example
`https://www.ssga.com/library-content/products/fund-data/etfs/us/holdings-daily-us-en-xlk.xlsx`
(change `xlk` to `xly`, `xlc`, `xlf`, `xli`, `xle`, `xlb`, `xlre`, `xlv`, `xlp`, `xlu`). They would give sector
lists that match the sector ETFs the project already uses (the GICS sectors on Wikipedia are close but not
identical, for example for Real Estate).

**Why it was not used.** Every SPDR page carries the notice that no part of the work may be "reproduced, copied
or transmitted or any of its contents disclosed to third parties without SSGA's express written consent". The
file can be downloaded (and its `robots.txt` does not block it), but saving a copy in a public repository would
be reproducing it. We did not want to do that without permission.

**How it could be tried safely.**
1. Ask State Street Investment Management for written permission, or read their current terms of use again.
2. Or fetch the files only while the site runs and keep them only in `data/` (which is not committed). This
   is still a copy on the user's computer, so decide whether that is acceptable.
3. In either case, keep the source and the date next to the list, as is done for the Wikipedia lists.

**Use this option if** the Wikipedia pages change their layout and the parser stops working (the Markets page
and the portfolio then say the list could not be read), or if the group wants sector lists that match the ETFs.

## Other ideas
- Use the real holdings weights of the sector ETFs (not just the names) to weight stocks inside a sector.
- Fetch company news from Finnhub if the paid plan is ever used (see the v2 per-stock news milestone).
