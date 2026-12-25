-- For years older than ten years nothing is compared here; for the others the last point of the curve must equal all losses so far.
select c.fiscal_year, c.loss_rate, w.loss_rate_so_far
from {{ ref('vintage_curve') }} as c
join {{ ref('loss_by_year_wrong') }} as w on w.fiscal_year = c.fiscal_year
join {{ ref('dim_vintage') }} as v on v.fiscal_year = c.fiscal_year
where v.months_observed <= 108 and c.age_months = v.months_observed + 12 and abs(c.loss_rate - w.loss_rate_so_far) > 1e-9
