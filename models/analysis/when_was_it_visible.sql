-- From which loan age on was a year clearly worse than the ten years 2010-2019 at the same age, and stayed worse until today?
-- "Clearly" means at least 25% above the average of the other years; ages below 6 months have almost no losses and are skipped.
with compared as (
    select
        c.fiscal_year,
        c.age_months,
        c.loss_rate,
        (select avg(b.loss_rate) from {{ ref('vintage_curve') }} as b
         where b.age_months = c.age_months and b.is_fully_observed and b.fiscal_year between 2010 and 2019
           and b.fiscal_year <> c.fiscal_year)                                     as usual_loss_rate
    from {{ ref('vintage_curve') }} as c
    where c.is_fully_observed and c.age_months between 6 and 84
),

last_quiet_month as (
    select fiscal_year,
           max(age_months)                                                           as oldest_age,
           max(age_months) filter (loss_rate < 1.25 * usual_loss_rate or loss_rate = 0) as last_age_not_clearly_worse
    from compared
    group by fiscal_year
)

select
    q.fiscal_year,
    case when coalesce(q.last_age_not_clearly_worse, 5) < q.oldest_age
         then coalesce(q.last_age_not_clearly_worse, 5) + 1 end                      as visible_from_age,
    q.oldest_age,
    c.loss_rate                                                                      as loss_rate_at_oldest_age,
    c.loss_rate / c.usual_loss_rate                                                  as times_usual
from last_quiet_month as q
join compared as c on c.fiscal_year = q.fiscal_year and c.age_months = q.oldest_age
