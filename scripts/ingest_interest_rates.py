from datetime import date
from pathlib import Path

import duckdb
import httpx

BASE_URL = "https://data-api.ecb.europa.eu/service/data"
DATA_DIR = Path(__file__).resolve().parents[1] / "data"
RAW_DIR = DATA_DIR / "raw" / "ECB"
DB_PATH = DATA_DIR / "bankruptcies.duckdb"
START_MONTH = "2005-01"

SERIES = {
    "euribor_3_months": "FM/M.U2.EUR.RT.MM.EURIBOR3MD_.HSTA",
    "business_loan_rate": "MIR/M.NL.B.A2A.A.R.A.2240.EUR.N",
}


def download(client, name, key, folder):
    path = folder / f"{name}.csv"
    response = client.get(f"{BASE_URL}/{key}", params={"format": "csvdata", "startPeriod": START_MONTH})
    response.raise_for_status()
    if "TIME_PERIOD" not in response.text.partition("\n")[0]:
        raise RuntimeError(f"ECB returned no data for {key}")
    path.write_text(response.text, encoding="utf-8")
    print(f"Downloaded {name}")
    return path


def load(paths):
    with duckdb.connect(str(DB_PATH)) as connection:
        connection.begin()
        connection.execute("""
            CREATE OR REPLACE TABLE interest_rates (
                series_key VARCHAR,
                rate_name VARCHAR,
                month DATE,
                rate DOUBLE
            )
        """)
        for name, path in paths.items():
            connection.execute(
                """
                INSERT INTO interest_rates
                SELECT KEY, ?, CAST(TIME_PERIOD || '-01' AS DATE), CAST(OBS_VALUE AS DOUBLE)
                FROM read_csv(?, header = true, all_varchar = true)
                WHERE OBS_VALUE IS NOT NULL
                """,
                [name, str(path)],
            )
        summary = connection.execute("""
            SELECT rate_name, count(*), min(month), max(month)
            FROM interest_rates
            GROUP BY rate_name
            ORDER BY rate_name
        """).fetchall()
        if {row[0] for row in summary} != set(SERIES):
            raise RuntimeError("Some interest rates have no values")
        connection.commit()
    for name, count, first, last in summary:
        print(f"Loaded {name}: {count:,} rows, {first:%Y-%m} to {last:%Y-%m}")


def main():
    folder = RAW_DIR / date.today().isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    with httpx.Client(timeout=60, follow_redirects=True) as client:
        paths = {name: download(client, name, key, folder) for name, key in SERIES.items()}
    load(paths)
    print(f"Database ready: {DB_PATH}")


if __name__ == "__main__":
    main()
