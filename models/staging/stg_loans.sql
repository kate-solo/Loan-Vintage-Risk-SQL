-- One row per approved SBA 7(a) loan, with the age at charge-off counted in months from approval.
select
    row_number() over (order by approval_date, lender_id, gross_approval, naics2, project_state, term_months, processing_method, loan_status) as loan_id,
    as_of_date,
    lender_id,
    approval_date,
    approval_fy                                                    as fiscal_year,
    gross_approval,
    term_months,
    coalesce(naics2, 'n/a')                                        as naics2,
    is_revolver,
    case when processing_method like 'SBA Express%' then 'SBA Express'
         when processing_method like 'Preferred Lenders%' then 'Preferred lenders'
         when processing_method = '7a General' then 'Standard 7(a)'
         else 'Other programmes' end                               as programme,
    loan_status not in ('CANCLD', 'COMMIT')                        as is_paid_out,   -- cancelled and never disbursed loans cannot lose money
    loan_status = 'CHGOFF'                                         as is_charged_off,
    charge_off_date,
    datediff('month', approval_date, charge_off_date)              as age_at_charge_off,
    coalesce(charge_off_amount, 0)                                 as charge_off_amount
from read_parquet('{{ var("loans_path") }}')
