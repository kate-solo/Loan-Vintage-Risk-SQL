"""Cut a 3% sample of the loans so the pipeline can run in CI without the download. Lender ids are replaced."""
import pathlib

import duckdb

DATA = pathlib.Path(__file__).resolve().parents[1] / "data"
duckdb.connect().execute(f"""
    copy (
        select * replace (hash(lender_id, 'sample') % 100000 as lender_id)
        from read_parquet('{DATA}/part*.parquet')
        where hash(lender_id, approval_date, gross_approval, naics2, project_state) % 100 < 3
        order by all
    ) to '{DATA}/sample/loans.parquet' (compression zstd)""")
