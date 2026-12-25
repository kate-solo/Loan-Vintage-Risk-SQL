-- Industry of the borrower, from the first two digits of the NAICS code.
select dense_rank() over (order by sector) as sector_id, sector
from (select sector from {{ ref('sector') }} union select 'Not stated')
