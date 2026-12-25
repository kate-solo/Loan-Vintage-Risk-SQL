-- One row per approval year. months_observed is the age that EVERY loan of the year has reached; curves are only
-- comparable up to that age.
select
    fiscal_year,
    'FY' || fiscal_year                                                                          as vintage,
    make_date(fiscal_year, 9, 30)                                                                as last_approval_day,
    greatest(datediff('month', make_date(fiscal_year, 9, 30), max(as_of_date)), 0)               as months_observed,
    fiscal_year in (2020, 2021)                                                                  as has_covid_relief
from {{ ref('stg_loans') }}
group by fiscal_year
