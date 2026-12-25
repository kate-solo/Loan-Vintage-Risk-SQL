-- Is 2023 worse at every kind of lender? Busy lenders make more small loans, and small loans fail more often,
-- so every lender group is also compared with its own usual losses inside each loan size.
with cells as (
    select
        lender_group,
        loan_size,
        count(*) filter (fiscal_year = 2023)                                                                                  as loans_2023,
        count(*) filter (fiscal_year = 2023 and age_at_charge_off <= {{ var('comparison_age') }})                             as losses_2023,
        coalesce(sum(approved_amount) filter (fiscal_year = 2023), 0)::double                                                 as amount_2023,
        coalesce(sum(charged_off_amount) filter (fiscal_year = 2023 and age_at_charge_off <= {{ var('comparison_age') }}), 0)::double as lost_2023,
        sum(approved_amount) filter (fiscal_year < 2023)::double                                                              as amount_usual,
        coalesce(sum(charged_off_amount) filter (fiscal_year < 2023 and age_at_charge_off <= {{ var('comparison_age') }}), 0)::double as lost_usual
    from {{ ref('fct_loan') }}
    where fiscal_year = 2023 or fiscal_year between 2010 and 2019
    group by lender_group, loan_size
)

select
    lender_group,
    coalesce(loan_size, 'All sizes')                                   as loan_size,
    sum(loans_2023)                                                    as loans_2023,
    sum(losses_2023)                                                   as losses_2023,
    sum(lost_2023) / nullif(sum(amount_2023), 0)                       as loss_rate_2023,
    sum(lost_usual) / sum(amount_usual)                                as loss_rate_2010_2019,
    -- Losses in 2023 divided by the losses the group would have had with its usual rate in each loan size.
    sum(lost_2023) / nullif(sum(amount_2023 * lost_usual / amount_usual), 0)   as times_usual_same_size
from cells
group by grouping sets ((lender_group, loan_size), (lender_group))
