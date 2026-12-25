-- How much of each year's lending had been written off by the time the loans were 1, 2, 3 ... months old?
with approved as (
    select fiscal_year, sum(approved_amount) as approved_amount, count(*) as loans
    from {{ ref('fct_loan') }}
    group by fiscal_year
),

lost as (
    select fiscal_year, age_at_charge_off as age_months, sum(charged_off_amount) as charged_off_amount, count(*) as loans_charged_off
    from {{ ref('fct_loan') }}
    where age_at_charge_off is not null
    group by fiscal_year, age_at_charge_off
)

select
    v.fiscal_year,
    a.age_months,
    a.age_months <= v.months_observed                                                         as is_fully_observed,
    sum(coalesce(l.charged_off_amount, 0)) over curve / p.approved_amount                     as loss_rate,
    sum(coalesce(l.loans_charged_off, 0)) over curve / p.loans                                as share_of_loans_charged_off
from {{ ref('dim_vintage') }} as v
cross join {{ ref('dim_age') }} as a
join approved as p on p.fiscal_year = v.fiscal_year
left join lost as l on l.fiscal_year = v.fiscal_year and l.age_months = a.age_months
where a.age_months <= v.months_observed + 12          -- a year past the honest limit, kept only to show where the trap starts
window curve as (partition by v.fiscal_year order by a.age_months)
