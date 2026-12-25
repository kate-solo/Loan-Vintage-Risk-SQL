-- Is the newest comparable year worse everywhere, or only in some corners? Losses by the comparison age for 2023 and for 2010-2019.
with long_format as (
    unpivot (
        select l.fiscal_year, l.approved_amount, l.charged_off_amount, l.age_at_charge_off,
               s.sector, l.loan_size, l.loan_term, l.programme, l.lender_group
        from {{ ref('fct_loan') }} as l
        join {{ ref('dim_sector') }} as s on s.sector_id = l.sector_id
        where l.fiscal_year = 2023 or l.fiscal_year between 2010 and 2019
    )
    on sector, loan_size, loan_term, programme, lender_group into name dimension value segment
)

select
    dimension,
    segment,
    count(*) filter (fiscal_year = 2023)                                                                     as loans_2023,
    coalesce(sum(charged_off_amount) filter (fiscal_year = 2023 and age_at_charge_off <= {{ var('comparison_age') }}), 0)
        / sum(approved_amount) filter (fiscal_year = 2023)                                                   as loss_rate_2023,
    coalesce(sum(charged_off_amount) filter (fiscal_year < 2023 and age_at_charge_off <= {{ var('comparison_age') }}), 0)
        / sum(approved_amount) filter (fiscal_year < 2023)                                                   as loss_rate_2010_2019,
    loss_rate_2023 / nullif(loss_rate_2010_2019, 0)                                                          as times_usual
from long_format
group by dimension, segment
having count(*) filter (fiscal_year = 2023) >= {{ var('min_segment_loans') }}
