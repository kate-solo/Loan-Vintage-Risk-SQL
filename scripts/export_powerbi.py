"""Write the small star schema for the Power BI report and the values every DAX measure has to reproduce."""
import json
import pathlib

import duckdb

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "powerbi" / "data"
OUT.mkdir(parents=True, exist_ok=True)
con = duckdb.connect(str(ROOT / "vintage.duckdb"), read_only=True)

LOAN_TYPE = """select dense_rank() over (order by loan_size, loan_term, programme, lender_group)::int as "Loan Type Key",
                      loan_size as "Loan Size", loan_term as "Loan Term", programme as "Programme", lender_group as "Lender Group"
               from (select distinct loan_size, loan_term, programme, lender_group from fct_loan)"""
TABLES = {
    "Loan Type": LOAN_TYPE + " order by 1",
    "Sector": 'select sector_id::int as "Sector Key", sector as "Sector" from dim_sector order by 1',
    "Vintage": """select fiscal_year as "Fiscal Year", vintage as "Vintage", months_observed::int as "Months Observed",
                         has_covid_relief as "Has Covid Relief" from dim_vintage order by 1""",
    "Age": 'select age_months as "Age Months", age_years as "Age Years" from dim_age order by 1',
    "Date": """select day::date as "Date", year(day)::int as "Calendar Year", month(day)::int as "Month Number", strftime(day, '%b') as "Month",
                      year(day + interval 3 month)::int as "Fiscal Year Of Date", quarter(day + interval 3 month)::int as "Fiscal Quarter"
               from generate_series(date '2009-10-01', date '2026-09-30', interval 1 day) as d(day)""",
    "Loans": f"""select l.loan_id::int as "Loan Key", l.fiscal_year as "Fiscal Year", l.approval_date as "Approval Date",
                        l.sector_id::int as "Sector Key", t."Loan Type Key", l.approved_amount::double as "Approved Amount",
                        l.charged_off_amount::double as "Charged Off Amount", l.age_at_charge_off::int as "Age At Charge Off"
                 from fct_loan as l join ({LOAN_TYPE}) as t
                   on (t."Loan Size", t."Loan Term", t."Programme", t."Lender Group") = (l.loan_size, l.loan_term, l.programme, l.lender_group)
                 order by 2, 5, 4, 3""",
}
for name, sql in TABLES.items():
    con.execute(f"copy ({sql}) to '{OUT / (name + '.parquet')}' (compression zstd)")

FILTERS = {
    "total": "true",
    "Vintage = FY2023": "fiscal_year = 2023",
    "Loan Size = 1. Up to 50K": "loan_size = '1. Up to 50K'",
    "Sector = Transport and warehousing": "sector = 'Transport and warehousing'",
    "Vintage = FY2010 and Programme = SBA Express": "fiscal_year = 2010 and programme = 'SBA Express'",
}


def measures(where, age):
    # The benchmark ignores the year filter, so a single year can be compared with 2010-2019.
    where_any_year = " and ".join(part for part in where.split(" and ") if not part.startswith("fiscal_year")) or "true"
    base = "fct_loan join dim_sector using (sector_id) join dim_vintage using (fiscal_year)"
    row = con.execute(f"""
        with yearly as (
            select fiscal_year,
                   coalesce(sum(charged_off_amount) filter (age_at_charge_off <= {age}), 0) / sum(approved_amount) as rate
            from {base} where {where} and months_observed >= {age} group by fiscal_year),
        usual as (
            select coalesce(sum(charged_off_amount) filter (age_at_charge_off <= {age}), 0) / sum(approved_amount) as rate
            from {base} where {where_any_year} and fiscal_year between 2010 and 2019 group by fiscal_year)
        select count(*)                                                                         as "Loans",
               sum(approved_amount)::double                                                     as "Approved Amount",
               sum(charged_off_amount)::double                                                  as "Charged Off Amount to Date",
               (sum(charged_off_amount) / sum(approved_amount))::double                         as "Loss Rate to Date (not comparable)",
               (coalesce(sum(charged_off_amount) filter (age_at_charge_off <= {age} and months_observed >= {age}), 0)
                 / sum(approved_amount) filter (months_observed >= {age}))::double              as "Loss Rate at Age",
               (select count(*) from yearly)                                                    as "Comparable Years",
               (select max(rate) - min(rate) from yearly)::double                               as "Gap Worst to Best Year",
               (select avg(rate) from usual)::double                                            as "Usual Loss Rate at Age"
        from {base} where {where}""")
    return dict(zip([d[0] for d in row.description], row.fetchone()))


expected = {f"Age Months = {age}": {label: measures(where, age) for label, where in FILTERS.items()} for age in (36, 60)}
(ROOT / "powerbi" / "expected.json").write_text(json.dumps(expected, indent=2) + "\n")
print(sum(f.stat().st_size for f in OUT.iterdir()) / 1e6, "MB")
print(json.dumps(expected["Age Months = 36"], indent=1)[:2600])
