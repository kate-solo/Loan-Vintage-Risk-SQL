-- RIGHT. Every year is measured at the same loan age, and years that have not reached that age are left out.
select
    c.fiscal_year,
    c.age_months,
    c.loss_rate,
    rank() over (partition by c.age_months order by c.loss_rate desc)   as worst_rank,
    count(*) over (partition by c.age_months)                           as years_compared,
    v.has_covid_relief
from {{ ref('vintage_curve') }} as c
join {{ ref('dim_vintage') }}   as v on v.fiscal_year = c.fiscal_year
where c.is_fully_observed and c.age_months in ({{ var('comparison_age') }}, {{ var('long_age') }})
