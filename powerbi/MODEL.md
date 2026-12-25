# Power BI model

Status: built and checked. The report is in [`report/`](report/), all 80 comparisons with `expected.json` match ([check_results.csv](check_results.csv)), and [REPORT_NOTES.md](REPORT_NOTES.md) lists what changed.

## Tables (`data/`, Parquet)

| Table | One row per | Rows matter for |
|---|---|---|
| Loans | loan that was paid out | amounts, losses, age at charge-off |
| Vintage | fiscal year of approval (October to September) | how many months the whole year has been observed |
| Sector | industry | slicing |
| Loan Type | combination of size, term, programme and lender group | slicing |
| Date | day | approval date; mark as the date table |
| Age | loan age in months, 0 to 120 | the horizontal axis of the curves and the age slicer; **not related to any table** |

## Relationships (all one to many, single direction, filter flows to Loans)

- Vintage[Fiscal Year] 1 → * Loans[Fiscal Year]
- Sector[Sector Key] 1 → * Loans[Sector Key]
- Loan Type[Loan Type Key] 1 → * Loans[Loan Type Key]
- Date[Date] 1 → * Loans[Approval Date]

Hide all key columns and Loans[Fiscal Year]. Sort Date[Month] by Date[Month Number].

## Measures

`Selected Age` is the age on the axis, or the slicer value. Default 36: the oldest age the newest comparable year (FY2023) has reached.

| Measure | Business meaning | DAX draft |
|---|---|---|
| Loans | paid-out loans | `COUNTROWS(Loans)` |
| Approved Amount | dollars lent | `SUM(Loans[Approved Amount])` |
| Charged Off Amount to Date | dollars written off so far | `SUM(Loans[Charged Off Amount])` |
| Loss Rate to Date (not comparable) | the trap: ignores loan age | `DIVIDE([Charged Off Amount to Date], [Approved Amount])` |
| Selected Age | age at which years are compared | `IF(ISFILTERED('Age'[Age Months]), MAX('Age'[Age Months]), 36)` |
| Loss Rate at Age | share of dollars written off by that age, only for years old enough | see below |
| Comparable Years | how many years have reached that age | see below |
| Usual Loss Rate at Age | average of the years 2010 to 2019 at that age | see below |
| Times Usual | 1.0 = as usual | `DIVIDE([Loss Rate at Age], [Usual Loss Rate at Age])` |
| Gap Worst to Best Year | difference between the worst and the best comparable year | see below |

```dax
Loss Rate at Age =
VAR a = [Selected Age]
VAR OldEnough = FILTER(VALUES(Vintage[Months Observed]), Vintage[Months Observed] >= a)
RETURN DIVIDE(
    CALCULATE(SUM(Loans[Charged Off Amount]), OldEnough, KEEPFILTERS(Loans[Age At Charge Off] <= a)),
    CALCULATE(SUM(Loans[Approved Amount]), OldEnough))

Comparable Years =
VAR a = [Selected Age]
RETURN COUNTROWS(FILTER(VALUES(Vintage[Fiscal Year]),
    CALCULATE(MAX(Vintage[Months Observed])) >= a && NOT ISBLANK([Approved Amount])))

Usual Loss Rate at Age =
AVERAGEX(
    CALCULATETABLE(VALUES(Vintage[Fiscal Year]), REMOVEFILTERS(Vintage), Vintage[Fiscal Year] >= 2010, Vintage[Fiscal Year] <= 2019),
    CALCULATE([Loss Rate at Age], REMOVEFILTERS(Vintage), Vintage[Fiscal Year] = EARLIER(Vintage[Fiscal Year])))

Gap Worst to Best Year =
VAR Years = FILTER(ADDCOLUMNS(VALUES(Vintage[Fiscal Year]), "@rate", [Loss Rate at Age]), NOT ISBLANK([@rate]))
RETURN MAXX(Years, [@rate]) - MINX(Years, [@rate])
```

Watch out:

- `Loans[Age At Charge Off]` is blank for loans without a loss. In DAX a blank counts as 0 in `<= a`, so those rows pass the filter. Their charged-off amount is 0, so rates stay right, but never count rows with that filter.
- A year without a loss by the chosen age must show 0, not blank: check that `DIVIDE` gets 0 and not blank in the numerator (add `+ 0` inside the first argument when the denominator exists).
- `EARLIER` in the benchmark is a draft; a variable inside `AVERAGEX` is easier to read.

`expected.json` holds the correct value of every measure at age 36 and 60, in total and under four filters. A difference above 0.000001 in a rate means the measure is wrong.
