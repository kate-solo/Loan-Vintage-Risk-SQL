# Loan vintage risk in SQL

**Business question:** which years of US small business loans went bad, and how early could a lender have seen it?

## Answer: at the same loan age, 2023 is the worst year, 0.55 points above the best

36 months after approval, 0.68% of the dollars lent in fiscal year 2023 were written off, against 0.13% for 2020. A simple "losses divided by lending" report hides this and makes 2023 look like one of the safest years. 2020 had help: the government paid [several months of instalments](https://www.law.cornell.edu/uscode/text/15/9011) during COVID. Without 2020 and 2021 the best year is 2011 (0.27%), and 2023 is still 2.5 times worse.

![Share of lent dollars written off by loan age](docs/curves.png)

## What I would recommend

1. **Report losses by loan age, never by calendar total.** The total rewards whoever lent most recently.
2. **Review the 2023 loans now.** They are 1.9 to 2.3 times worse than 2010-2019 in every loan size, so a different mix of loans is not the reason. **Start with the busiest lenders.** Those approving 1,000 or more of these loans a year lost 1.23% against their usual 0.56%, and 2.0 to 2.6 times their usual rate inside every loan size. Lenders with fewer than 10 loans a year did better than usual (0.18% against 0.36%), although that rests on only 19 losses.
3. **Use early losses to pick segments, not to judge a year.** Losses in the first 18 months rank sectors and loan sizes well, but as an alarm for a whole year they were wrong each time we can check.

## The trap, side by side

```sql
-- WRONG: young loans have not had time to fail
select fiscal_year, sum(charged_off_amount) / sum(approved_amount)
from fct_loan group by fiscal_year;

-- RIGHT: same age for every year, and only years that have reached it
select fiscal_year,
       sum(charged_off_amount) filter (age_at_charge_off <= 36) / sum(approved_amount)
from fct_loan join dim_vintage using (fiscal_year)
where months_observed >= 36 group by fiscal_year;
```

| Approval year | Wrong: lost so far | Right: lost by month 36 |
|---|---|---|
| 2010 | 4.74% | 0.43% |
| 2016 | 2.89% | 0.51% |
| **2023** | **0.97%** (looks good) | **0.68%** (worst of 14) |
| 2024 | 0.30% (looks best) | too young to say |

## How early was it visible?

- **2023:** clearly worse than usual (25% or more above the 2010-2019 average) from month 12, and ever since.
- **2010:** the worst year at month 60 (1.51%), but clearly worse without a break only from month 59. At month 18 it stayed just under the alarm line (1.23 times usual).
- **False alarms:** at month 18 the same rule flagged 3 older years. By month 60, 0 of them were really bad. So 2023 is a strong warning (1.7 times usual at month 18), not a certainty.
- **Segments:** inside a year, the ranking of segments (sector and loan size) by losses in the first 18 months matches the ranking of later losses with a correlation of 0.75 (weakest year 0.58).

## Data model

```
stg_loans ─► fct_loan        one row per loan that was paid out
             ├─ dim_vintage  approval year and how many months ALL its loans have been observed
             ├─ dim_sector   industry
             └─ dim_age      loan age 0 to 120 months, the axis of every curve
```

Queries worth opening: [`vintage_curve.sql`](models/analysis/vintage_curve.sql) (cumulative loss by age), [`when_was_it_visible.sql`](models/analysis/when_was_it_visible.sql), [`early_signal_by_segment.sql`](models/analysis/early_signal_by_segment.sql).

## Power BI report

[![First page of the Power BI report at different loan ages; by month 36 fiscal year 2023 is the worst year](docs/powerbi-demo.gif)](docs/powerbi-1.png)

Open `powerbi/report/LoanVintageRisk.pbix` in Power BI Desktop: the data is inside. To use the project version, open `powerbi/report/LoanVintageRisk.pbip`, set the `DataFolder` parameter to your local `powerbi/data/` folder and refresh.

More pages: [segments](docs/powerbi-2.png), [early signs](docs/powerbi-3.png). Model, measures and checks: [`powerbi/`](powerbi/MODEL.md), [notes](powerbi/REPORT_NOTES.md).

## How it was checked

| Check | Result |
|---|---|
| Loans and dollars per year against [SBA's own yearly report](https://data.sba.gov/dataset/7a-504-activity-reports-fy2025-year-end), 2010 to 2025 | identical in all 16 years |
| 1% of loans repeated on purpose | the totals test fails, as it should (`scripts/negative_control.sh`) |
| Segments in random order instead of ranked by early losses | correlation falls from 0.75 to -0.02 |
| 2023 re-weighted to the loan mix of 2010-2019 (size, term, programme) | 0.79% instead of 0.68%; usual level 0.39% |
| Same question at 60 months (12 years) | 2010 worst with 1.51%, 2021 best with 0.67% |

## Limits

- A loan counts as lost on the day it was charged off, which can be long after the first missed payment. The file has no payment history.
- The COVID relief [also paid for older loans](https://www.law.cornell.edu/uscode/text/15/9011) still being repaid, so 2017-2019 and the 2010-2019 benchmark look slightly too good. Against 2010-2016 only, 2023 is 1.85 times usual instead of 1.78.
- Charge-offs may be reported late, so the youngest years can still get worse.
- Recoveries after a charge-off are not in the file, and the share guaranteed by the government is not taken out. This is the total loss, not the bank's own loss.
- The file has no bank size. Lenders are grouped by how many of these loans they approved in the year.
- 21 charged-off loans have no date and are missing from the curves.

## Run it

```bash
pip install -r requirements.txt
python scripts/download.py && dbt build --profiles-dir .
python scripts/report.py && python scripts/export_powerbi.py
```

The download streams 440 MB and keeps 7 MB. Borrower names and addresses are dropped while reading.

## Data and licence

[SBA 7(a) & 504 FOIA](https://data.sba.gov/dataset/7a-504-foia), U.S. Small Business Administration, as of 30 September 2026, U.S. Government Works. 949,395 approved loans worth 419 billion USD, of which 808,187 were paid out. Fiscal years run from October to September. Code: MIT.

Independent portfolio project. It does not use any employer's data or systems.
