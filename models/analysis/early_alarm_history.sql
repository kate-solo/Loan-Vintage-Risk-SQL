-- If we had raised an alarm at month 18 whenever a year was 25% worse than usual, how often would it have been right?
-- Usual = average of the years 2010-2019 at the same age.
with usual as (
    select age_months, avg(loss_rate) as usual_loss_rate
    from {{ ref('vintage_curve') }}
    where fiscal_year between 2010 and 2019 and is_fully_observed
    group by age_months
)

select
    c.fiscal_year,
    max(c.loss_rate / u.usual_loss_rate) filter (c.age_months = 18)                         as times_usual_at_18,
    max(c.loss_rate / u.usual_loss_rate) filter (c.age_months = {{ var('long_age') }})      as times_usual_at_60,
    times_usual_at_18 >= 1.25                                                               as alarm_at_18,
    times_usual_at_60 >= 1.25                                                               as really_bad_at_60
from {{ ref('vintage_curve') }} as c
join usual as u on u.age_months = c.age_months
where c.is_fully_observed
group by c.fiscal_year
having times_usual_at_18 is not null
