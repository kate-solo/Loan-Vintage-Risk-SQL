-- Inside one year, do the segments that lose money early also lose the most later? A segment is a sector and a loan size.
-- Later losses are counted only after the early window, otherwise the signal would predict itself.
with segments as (
    select
        w.early_months,
        l.fiscal_year,
        l.sector_id,
        l.loan_size,
        coalesce(sum(charged_off_amount) filter (age_at_charge_off <= w.early_months), 0) / sum(approved_amount)  as early_loss,
        coalesce(sum(charged_off_amount) filter (age_at_charge_off > w.early_months
                                             and age_at_charge_off <= {{ var('long_age') }}), 0) / sum(approved_amount) as later_loss
    from {{ ref('fct_loan') }} as l
    join {{ ref('dim_vintage') }} as v on v.fiscal_year = l.fiscal_year and v.months_observed >= {{ var('long_age') }}
    cross join (values (12), (18), (24)) as w(early_months)
    group by w.early_months, l.fiscal_year, l.sector_id, l.loan_size
    having count(*) >= {{ var('min_segment_loans') }}
),

ranked as (
    select *,
           rank() over (partition by early_months, fiscal_year order by early_loss)                                     as early_rank,
           rank() over (partition by early_months, fiscal_year order by later_loss)                                     as later_rank,
           row_number() over (partition by early_months, fiscal_year order by hash(sector_id, loan_size, fiscal_year))  as random_rank
    from segments
),

per_year as (
    select early_months, fiscal_year, count(*) as segments,
           corr(early_rank, later_rank) as rank_correlation, corr(random_rank, later_rank) as random_correlation
    from ranked
    group by early_months, fiscal_year
)

select early_months, count(*) as years, sum(segments)::int as segments,
       avg(rank_correlation) as rank_correlation, min(rank_correlation) as weakest_year, avg(random_correlation) as random_order
from per_year
group by early_months
