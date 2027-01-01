import gzip
import json
import shutil
from pathlib import Path

import duckdb
import httpx

BASE_URL = "https://datasets.cbs.nl/odata/v1/CBS"
DATA_DIR = Path(__file__).resolve().parents[1] / "data"
RAW_DIR = DATA_DIR / "raw"
DB_PATH = DATA_DIR / "bankruptcies.duckdb"

INDUSTRY = "BedrijfstakkenBranchesSBI2008"
ALL_INDUSTRIES = "T001081"

SOURCES = {
    "80590ned": {
        "measures": {"M004210": "unemployment_rate"},
        "filters": {"Geslacht": "T001038", "Leeftijd": "52052"},
    },
    "83693NED": {
        "measures": {"M001093": "consumer_confidence"},
    },
    "86144NED": {
        "measures": {"M001500": "inflation"},
        "filters": {"Bestedingscategorieen": "T001112"},
    },
    "85806NED": {
        "measures": {"M001557_2": "turnover_index", "M001557_6": "turnover_yearly_change"},
        "by_industry": True,
    },
    "85809NED": {
        "measures": {"M002987": "turnover_index", "M004926": "turnover_yearly_change"},
        "filters": {"Bedrijfsgrootte": "WP19077"},
        "by_industry": True,
    },
    "85828NED": {
        "measures": {"A042501_1": "turnover_index", "A042501_2": "turnover_yearly_change"},
        "by_industry": True,
    },
}


def fetch_release_date(client, table):
    response = client.get(f"{BASE_URL}/{table}/Properties")
    response.raise_for_status()
    return response.json()["Modified"][:10]


def fetch_rows(client, url, params=None):
    rows = []
    while url:
        response = client.get(url, params=params)
        response.raise_for_status()
        page = response.json()
        rows.extend(page["value"])
        url, params = page.get("@odata.nextLink"), None
    return rows


def build_filter(source):
    measures = " or ".join(f"Measure eq '{code}'" for code in source["measures"])
    filters = [f"{column} eq '{code}'" for column, code in source.get("filters", {}).items()]
    return " and ".join([f"({measures})", *filters])


def save_rows(path, rows):
    if not rows:
        raise RuntimeError(f"CBS returned no rows for {path}")
    with gzip.open(path, "wt", encoding="utf-8") as file:
        file.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)


def download(client, table, source):
    release_date = fetch_release_date(client, table)
    release_dir = RAW_DIR / table / release_date
    if release_dir.exists():
        print(f"{table}: release {release_date} already saved, skipping download")
        return release_dir
    partial_dir = release_dir.with_name(f"{release_dir.name}.partial")
    shutil.rmtree(partial_dir, ignore_errors=True)
    partial_dir.mkdir(parents=True)
    observations = fetch_rows(client, f"{BASE_URL}/{table}/Observations", {"$filter": build_filter(source)})
    save_rows(partial_dir / "observations.json.gz", observations)
    save_rows(partial_dir / "periods.json.gz", fetch_rows(client, f"{BASE_URL}/{table}/PeriodenCodes"))
    partial_dir.rename(release_dir)
    print(f"{table}: downloaded release {release_date}, {len(observations):,} rows")
    return release_dir


def insert_table(connection, table, source, release_dir):
    industry = f"trim({INDUSTRY})" if source.get("by_industry") else f"'{ALL_INDUSTRIES}'"
    for code, indicator in source["measures"].items():
        connection.execute(
            f"""
            INSERT INTO economic_indicators
            SELECT
                ? AS source_table,
                ? AS indicator,
                {industry} AS industry_code,
                trim(observations.Perioden) AS period_code,
                periods.Status AS status,
                CAST(observations.Value AS DOUBLE) AS value
            FROM read_json(?, format = 'newline_delimited', sample_size = -1) AS observations
            LEFT JOIN read_json(?, format = 'newline_delimited', sample_size = -1) AS periods
                ON trim(observations.Perioden) = trim(periods.Identifier)
            WHERE trim(observations.Measure) = ? AND observations.Value IS NOT NULL
            """,
            [table, indicator, str(release_dir / "observations.json.gz"), str(release_dir / "periods.json.gz"), code],
        )


def load(release_dirs):
    with duckdb.connect(str(DB_PATH)) as connection:
        connection.begin()
        connection.execute("""
            CREATE OR REPLACE TABLE economic_indicators (
                source_table VARCHAR,
                indicator VARCHAR,
                industry_code VARCHAR,
                period_code VARCHAR,
                status VARCHAR,
                value DOUBLE
            )
        """)
        for table, release_dir in release_dirs.items():
            insert_table(connection, table, SOURCES[table], release_dir)
        summary = connection.execute("""
            SELECT source_table, indicator, count(*), min(period_code), max(period_code)
            FROM economic_indicators
            GROUP BY ALL
            ORDER BY ALL
        """).fetchall()
        loaded = {(table, indicator) for table, indicator, *_ in summary}
        expected = {(table, name) for table, source in SOURCES.items() for name in source["measures"].values()}
        if loaded != expected:
            raise RuntimeError(f"No values found for {sorted(expected - loaded)}")
        connection.commit()
    for table, indicator, count, first, last in summary:
        print(f"Loaded {table} {indicator}: {count:,} rows, {first} to {last}")


def main():
    with httpx.Client(timeout=120, follow_redirects=True) as client:
        release_dirs = {table: download(client, table, source) for table, source in SOURCES.items()}
    load(release_dirs)
    print(f"Database ready: {DB_PATH}")


if __name__ == "__main__":
    main()
