"""Stream the SBA 7(a) loan files straight into one small Parquet file.

The raw CSV files are never written to disk. Borrower names, addresses and every other column that could
identify a person are left out while reading.
"""
import pathlib
import subprocess
import sys

BASE = "https://data.sba.gov/sites/default/files/"
FILES = ["uploaded_resources/FOIA_7a_FY2010_FY2019_asof_260930.csv", "uploaded_resources/FOIA_7a_FY2020_Present_asof_260930.csv"]
ROOT = pathlib.Path(__file__).resolve().parents[1]
COLUMNS = ["AsOfDate", "Program", "LocationID", "BorrName", "BorrStreet", "BorrCity", "BorrState", "BorrZip", "BankName",
           "BankFDICNumber", "BankNCUANumber", "BankStreet", "BankCity", "BankState", "BankZip", "GrossApproval",
           "SBAGuaranteedApproval", "ApprovalDate", "ApprovalFY", "FirstDisbursementDate", "ProcessingMethod",
           "InitialInterestRate", "FixedorVariableInterestInd", "TermInMonths", "NaicsCode", "NaicsDescription", "FranchiseCode",
           "FranchiseName", "ProjectCounty", "ProjectState", "SBADistrictOffice", "CongressionalDistrict", "BusinessType",
           "BusinessAge", "LoanStatus", "PaidInFullDate", "ChargeOffDate", "GrossChargeOffAmount", "RevolverStatus",
           "JobsSupported", "CollateralInd", "SoldSecMrktInd"]


def convert(source, target):
    """Read one CSV (a pipe or a file), keep the columns the analysis needs, write Parquet."""
    import duckdb

    con = duckdb.connect()
    con.execute("set memory_limit='1500MB'")
    con.execute("set temp_directory=''")      # nothing of the raw file may spill to disk
    con.execute(f"""
        copy (
            select AsOfDate::date                     as as_of_date,
                   LocationID                         as lender_id,
                   ApprovalDate::date                 as approval_date,
                   ApprovalFY::int                    as approval_fy,
                   GrossApproval::decimal(14,2)       as gross_approval,
                   TermInMonths::double::int          as term_months,
                   left(NaicsCode, 2)                 as naics2,
                   ProcessingMethod                   as processing_method,
                   RevolverStatus = 'Y'               as is_revolver,
                   ProjectState                       as project_state,
                   LoanStatus                         as loan_status,
                   PaidInFullDate::date               as paid_in_full_date,
                   ChargeOffDate::date                as charge_off_date,
                   GrossChargeOffAmount::decimal(14,2) as charge_off_amount
            from read_csv('{source}', header=true, delim=',', quote='"', escape='"', auto_detect=false,
                          columns={dict.fromkeys(COLUMNS, 'VARCHAR')})
        ) to '{target}' (compression zstd)""")


def main():
    if len(sys.argv) == 3:                       # child process: convert what arrives on standard input
        convert(sys.argv[1], sys.argv[2])
        return
    for number, file in enumerate(FILES, 1):
        curl = subprocess.Popen(["curl", "-fsSL", "-A", "Mozilla/5.0", BASE + file], stdout=subprocess.PIPE)
        subprocess.run([sys.executable, __file__, "/dev/stdin", str(ROOT / "data" / f"part{number}.parquet")],
                       stdin=curl.stdout, check=True)
        if curl.wait() != 0:
            raise SystemExit(f"download failed: {file}")


if __name__ == "__main__":
    main()
