-- A cumulative loss curve can only rise.
select *
from (select *, lag(loss_rate) over (partition by fiscal_year order by age_months) as previous from {{ ref('vintage_curve') }})
where loss_rate < previous
