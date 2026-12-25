# Report notes

**Checks**
- 10 of 10 measures match `expected.json` in all 10 filter contexts: 80 of 80 comparisons, run as real DAX queries. Details: `check_results.csv`.
- Negative control: with the Loan Type relationship switched off 26 of 80 comparisons fail; with the age limit moved by 12 months 25 fail. Both undone, 0 fail.

**DAX that changed**
- Comparable Years: `+ 0` added, because it returned blank instead of 0 for a year that is too young.
- Loss Rate at Age: `+ 0` in the numerator, so a year without a loss shows 0. Usual Loss Rate at Age: a variable instead of `EARLIER`.

**Differences from MODEL.md and PAGES.md**
- All measures sit in the table Key Measures. A measure may not share its name with a column of its own table, and Approved Amount does.
- Short label columns (Sector Short, Size, Term, Programme Short, Loans a Year) and seven display measures were added; they are not in `expected.json`.
- The curves on page 1 stop at month 60, and page 3 starts at month 12, because earlier months have too few losses.
- Page 3 quotes two figures from `results/`, not from a measure: rank correlation 0.75, weakest year 0.58.

**Open it**
- `LoanVintageRisk.pbip` is the project. Set the `DataFolder` parameter to your own `powerbi/data/` path (with a final backslash) and refresh.

**Not tested**
- Filters were tested by presetting five loan ages and four approval years (FY2010, FY2020, FY2022, FY2023) and reloading, not by mouse clicks. The Loan term list was not tried.
- Screen reader reading order, Power BI Service, mobile layout, and versions of Power BI Desktop other than 2.161.
