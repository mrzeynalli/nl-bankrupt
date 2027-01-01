import argparse
import gzip
import json
import re
import shutil
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "bankruptcies.duckdb"
PAGE_PATH = Path(__file__).with_name("index.html")
NAMES_PATH = Path(__file__).with_name("industry_names.json")

TOTAL_INDUSTRY = "T001081"
COMPANIES = "A047597"
SOLE_PROPRIETORS = "A028820"

QUERY = """
    SELECT
        facts.industry_code,
        facts.industry_name,
        industries.sort_order,
        strftime(month, '%Y-%m') AS month,
        max(status) AS status,
        sum(bankruptcies) FILTER (entity_type_code = ?) AS companies,
        sum(bankruptcies) FILTER (entity_type_code = ?) AS sole_proprietors
    FROM analytics.monthly_bankruptcies AS facts
    JOIN main.industries USING (industry_code)
    WHERE facts.industry_code = ?
       OR regexp_matches(facts.industry_name, '^([A-Z]|[0-9]{2}) ')
    GROUP BY ALL
    ORDER BY sort_order, month
"""

BUSINESS_QUERY = """
    SELECT
        industry_code,
        strftime(quarter_start, '%Y-%m') AS quarter,
        businesses
    FROM analytics.quarterly_business_counts
    WHERE industry_code = ?
       OR regexp_matches(industry_name, '^([A-Z]|[0-9]{2}) ')
"""

cache = {"version": None, "body": None}
cache_lock = Lock()


def database_files():
    wal_path = DB_PATH.with_name(f"{DB_PATH.name}.wal")
    return [path for path in (DB_PATH, wal_path) if path.exists()]


def database_version():
    return tuple((path.name, path.stat().st_mtime_ns, path.stat().st_size) for path in database_files())


def run_query(path):
    with duckdb.connect(str(path), read_only=True) as connection:
        rows = connection.execute(QUERY, [COMPANIES, SOLE_PROPRIETORS, TOTAL_INDUSTRY]).fetchall()
        try:
            business_rows = connection.execute(BUSINESS_QUERY, [TOTAL_INDUSTRY]).fetchall()
        except duckdb.CatalogException:
            business_rows = []
        return rows, business_rows


def read_rows():
    if not DB_PATH.exists():
        raise FileNotFoundError(f"{DB_PATH} does not exist. Run scripts/ingest_bankruptcies.py first.")
    try:
        return run_query(DB_PATH)
    except duckdb.IOException:
        with tempfile.TemporaryDirectory() as folder:
            for path in database_files():
                shutil.copy2(path, folder)
            return run_query(Path(folder) / DB_PATH.name)


def quarter_of(month):
    year, number = month.split("-")
    return f"{year}-{(int(number) - 1) // 3 * 3 + 1:02d}"


def build_payload(rows, business_rows):
    names = json.loads(NAMES_PATH.read_text(encoding="utf-8"))
    statuses = {}
    industries = {}
    sector = None
    for code, dutch_name, _, month, status, companies, sole_proprietors in rows:
        statuses[month] = status
        if code not in industries:
            label = names.get(code, dutch_name)
            level = "total" if code == TOTAL_INDUSTRY else "branch" if re.match(r"\d", dutch_name) else "sector"
            if level == "sector":
                sector = code
            industries[code] = {
                "code": code,
                "name": label,
                "level": level,
                "parent": sector if level == "branch" else None,
                "companies": [],
                "sole": [],
            }
        industries[code]["companies"].append(companies or 0)
        industries[code]["sole"].append(sole_proprietors or 0)
    months = sorted(statuses)
    if not months or any(len(item["companies"]) != len(months) for item in industries.values()):
        raise ValueError("Some industries are missing months. Run dbt build and check the tests.")
    businesses = {(code, quarter): count for code, quarter, count in business_rows}
    for code, item in industries.items():
        item["businesses"] = [businesses.get((code, quarter_of(month))) for month in months]
    return {
        "has_rates": bool(business_rows),
        "months": months,
        "provisional": [month for month in months if statuses[month] != "Definitief"],
        "industries": list(industries.values()),
    }


def load_body():
    with cache_lock:
        version = database_version()
        if cache["body"] is None or cache["version"] != version:
            payload = build_payload(*read_rows())
            cache["body"] = json.dumps(payload, separators=(",", ":")).encode()
            cache["version"] = version
        return cache["body"]


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self.reply(200, "text/html; charset=utf-8", PAGE_PATH.read_bytes())
        elif self.path == "/api/data":
            try:
                self.reply(200, "application/json", load_body())
            except (OSError, ValueError, duckdb.Error) as error:
                print(f"Could not load data: {error}", flush=True)
                self.reply(500, "application/json", json.dumps({"error": str(error)}).encode())
        else:
            self.reply(404, "text/plain; charset=utf-8", b"Not found")

    def reply(self, status, content_type, body):
        compressed = "gzip" in self.headers.get("Accept-Encoding", "")
        if compressed:
            body = gzip.compress(body)
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if compressed:
            self.send_header("Content-Encoding", "gzip")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *arguments):
        return


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8050)
    port = parser.parse_args().port
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Dashboard running at http://localhost:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    main()
