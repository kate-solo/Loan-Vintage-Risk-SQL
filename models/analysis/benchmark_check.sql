-- The COVID instalment relief also covered older loans that were still being repaid in 2020 and 2021, so losses of
-- 2017-2019 at 36 months are a little too low. Does the answer change with a benchmark that never overlaps the relief?
-- Loans of 2010-2016 were 36 months old before March 2020.
select
    max(loss_rate) filter (fiscal_year = 2023) / avg(loss_rate) filter (fiscal_year between 2010 and 2019)   as times_usual_2010_2019,
    max(loss_rate) filter (fiscal_year = 2023) / avg(loss_rate) filter (fiscal_year between 2010 and 2016)   as times_usual_2010_2016
from {{ ref('loss_by_year_same_age') }}
where age_months = {{ var('comparison_age') }}
