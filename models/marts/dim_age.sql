-- The horizontal axis of every curve: loan age in months.
select age::int as age_months, age // 12 as age_years from generate_series(0, 120) as ages(age)
