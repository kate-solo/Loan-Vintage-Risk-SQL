-- WRONG ON PURPOSE. Divides everything lost so far by everything lent, whatever the age of the loans.
-- Young years look healthy only because their loans have not had time to fail.
select fiscal_year, sum(charged_off_amount) / sum(approved_amount) as loss_rate_so_far
from {{ ref('fct_loan') }}
group by fiscal_year
