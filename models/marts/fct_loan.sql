-- The central table: one row per loan that was paid out, with what we knew on day one and what was lost later.
with lender_year as (
    -- The file has no bank size, so lenders are grouped by how many 7(a) loans they approved in the same year.
    select lender_id, fiscal_year, count(*) as loans_that_year
    from {{ ref('stg_loans') }}
    group by lender_id, fiscal_year
)

select
    l.loan_id,
    l.fiscal_year,
    l.approval_date,
    s.sector_id,
    l.programme,
    case when y.loans_that_year < 10   then '1. Under 10 loans a year'
         when y.loans_that_year < 100  then '2. 10 to 99'
         when y.loans_that_year < 1000 then '3. 100 to 999'
         else '4. 1,000 and more' end                            as lender_group,
    case when l.gross_approval <= 50000   then '1. Up to 50K'
         when l.gross_approval <= 350000  then '2. 50K to 350K'
         when l.gross_approval <= 1000000 then '3. 350K to 1M'
         else '4. Over 1M' end                                   as loan_size,
    case when l.term_months <= 84  then '1. Up to 7 years'
         when l.term_months <= 120 then '2. 7 to 10 years'
         else '3. Over 10 years' end                             as loan_term,
    l.gross_approval                                             as approved_amount,
    case when l.age_at_charge_off is not null then l.charge_off_amount else 0 end as charged_off_amount,
    l.age_at_charge_off
from {{ ref('stg_loans') }} as l
join lender_year as y on y.lender_id = l.lender_id and y.fiscal_year = l.fiscal_year
left join {{ ref('sector') }} as n on n.naics2 = l.naics2
join {{ ref('dim_sector') }}  as s on s.sector = coalesce(n.sector, 'Not stated')
where l.is_paid_out
