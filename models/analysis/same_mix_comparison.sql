-- Did 2023 simply contain riskier kinds of loans? Its losses are re-weighted to the loan mix of 2010-2019
-- (size, term and programme). If the gap disappears, the mix was the reason.
with cells as (
    select
        loan_size, loan_term, programme,
        sum(approved_amount) filter (fiscal_year < 2023)                                                            as usual_amount,
        sum(approved_amount) filter (fiscal_year = 2023)                                                            as amount_2023,
        coalesce(sum(charged_off_amount) filter (fiscal_year = 2023 and age_at_charge_off <= {{ var('comparison_age') }}), 0) as lost_2023,
        coalesce(sum(charged_off_amount) filter (fiscal_year < 2023 and age_at_charge_off <= {{ var('comparison_age') }}), 0) as lost_usual
    from {{ ref('fct_loan') }}
    where fiscal_year = 2023 or fiscal_year between 2010 and 2019
    group by loan_size, loan_term, programme
)

select
    sum(lost_usual) / sum(usual_amount)                                                                   as loss_rate_2010_2019,
    sum(lost_2023) / sum(amount_2023)                                                                     as loss_rate_2023,
    sum(lost_2023 / amount_2023 * usual_amount) / sum(usual_amount) filter (amount_2023 > 0)              as loss_rate_2023_same_mix,
    sum(usual_amount) filter (amount_2023 > 0) / sum(usual_amount)                                        as share_of_mix_covered
from cells
