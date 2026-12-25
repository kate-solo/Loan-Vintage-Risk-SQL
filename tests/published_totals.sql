{{ config(tags=['full_data']) }}
-- Loans and dollars approved per fiscal year must equal SBA's own yearly activity report, 2010 to 2025.
select p.fiscal_year, p.approved_loans, count(l.ApprovalKey) as loans, p.approved_dollars, sum(l.gross_approval) as dollars
from {{ ref('sba_published_totals') }} as p
left join (select approval_fy, gross_approval, 1 as ApprovalKey from read_parquet('{{ var("loans_path") }}')) as l
  on l.approval_fy = p.fiscal_year
group by p.fiscal_year, p.approved_loans, p.approved_dollars
having count(l.ApprovalKey) <> p.approved_loans or abs(sum(l.gross_approval) - p.approved_dollars) > 1
