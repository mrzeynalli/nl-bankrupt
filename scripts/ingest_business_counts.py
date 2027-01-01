import gzip
import json
import shutil
from pathlib import Path

import duckdb
import httpx

TABLE = "81589NED"
BASE_URL = f"https://datasets.cbs.nl/odata/v1/CBS/{TABLE}"
DATA_DIR = Path(__file__).resolve().parents[1] / "data"
RAW_DIR = DATA_DIR / "raw" / TABLE
DB_PATH = DATA_DIR / "bankruptcies.duckdb"

ENDPOINTS = {
    "business_counts": "Observations",
    "business_industries": "BedrijfstakkenBranchesSBI2008Codes",
    "business_measures": "MeasureCodes",
    "business_periods": "PeriodenCodes",
}

QUERIES = {
    "business_counts": """
        SELECT
            trim(BedrijfstakkenBranchesSBI2008) AS industry_code,
            trim(Measure) AS measure_code,
            trim(Perioden) AS period_code,
            CAST(Value AS INTEGER) AS businesses
        FROM read_json(?, format = 'newline_delimited')
    """,
    "business_industries": """
        SELECT
            trim(Identifier) AS industry_code,
            trim(Title) AS industry_name,
            "Index" AS sort_order
        FROM read_json(?, format = 'newline_delimited')
    """,
    "business_measures": """
        SELECT
            trim(Identifier) AS measure_code,
            trim(Title) AS measure_name,
            "Index" AS sort_order
        FROM read_json(?, format = 'newline_delimited')
    """,
    "business_periods": """
        SELECT
            trim(Identifier) AS period_code,
            trim(Title) AS period_name,
            Status AS status
        FROM read_json(?, format = 'newline_delimited')
    """,
}


def fetch_release_date(client):
    response = client.get(f"{BASE_URL}/Properties")
    response.raise_for_status()
    return response.json()["Modified"][:10]


def fetch_pages(client, endpoint):
    url = f"{BASE_URL}/{endpoint}"
    while url:
        response = client.get(url)
        response.raise_for_status()
        page = response.json()
        yield page["value"]
        url = page.get("@odata.nextLink")


def download(client, release_dir):
    partial_dir = release_dir.with_name(f"{release_dir.name}.partial")
    shutil.rmtree(partial_dir, ignore_errors=True)
    partial_dir.mkdir(parents=True)
    for name, endpoint in ENDPOINTS.items():
        count = 0
        with gzip.open(partial_dir / f"{name}.json.gz", "wt", encoding="utf-8", compresslevel=6) as file:
            for rows in fetch_pages(client, endpoint):
                file.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
                count += len(rows)
                print(f"Downloading {name}: {count:,} rows", flush=True)
        if count == 0:
            raise RuntimeError(f"CBS returned no rows for {endpoint}")
    partial_dir.rename(release_dir)


def load(release_dir):
    with duckdb.connect(str(DB_PATH)) as connection:
        connection.begin()
        for name, query in QUERIES.items():
            source = str(release_dir / f"{name}.json.gz")
            connection.execute(f"CREATE OR REPLACE TABLE {name} AS {query}", [source])
            count = connection.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
            print(f"Loaded {name}: {count:,} rows")
        connection.commit()


def main():
    with httpx.Client(timeout=120, follow_redirects=True) as client:
        release_date = fetch_release_date(client)
        release_dir = RAW_DIR / release_date
        print(f"CBS release: {release_date}")
        if release_dir.exists():
            print("Raw files already saved, skipping download")
        else:
            download(client, release_dir)
    load(release_dir)
    print(f"Database ready: {DB_PATH}")


if __name__ == "__main__":
    main()
