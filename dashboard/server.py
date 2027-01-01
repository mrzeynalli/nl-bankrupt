import argparse
import gzip
import json
import shutil
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "bankruptcies.duckdb"
PAGE_PATH = Path(__file__).with_name("index.html")

QUERY = """
    SELECT
        industry_code,
        industry_name,
        industry_level,
        sector_code,
        strftime(month, '%Y-%m') AS month,
        company_bankruptcies,
        sole_proprietor_bankruptcies,
        businesses,
        is_provisional,
        tuesdays,
        size_1,
        size_2_to_9,
        size_10_to_49,
        size_50_or_more
    FROM analytics.dashboard_monthly_bankruptcies
    ORDER BY sort_order, month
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
        return connection.execute(QUERY).fetchall()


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


def build_payload(rows):
    months = {}
    industries = {}
    for code, name, level, sector, month, companies, sole, businesses, provisional, tuesdays, *sizes in rows:
        months[month] = {"provisional": provisional, "tuesdays": tuesdays}
        item = industries.setdefault(code, {
            "code": code,
            "name": name,
            "level": level,
            "parent": sector if level == "branch" else None,
            "companies": [],
            "sole": [],
            "businesses": [],
            "sizes": [[] for _ in sizes],
        })
        item["companies"].append(companies)
        item["sole"].append(sole)
        item["businesses"].append(businesses)
        for values, value in zip(item["sizes"], sizes):
            values.append(value)
    labels = sorted(months)
    if not labels or any(len(item["companies"]) != len(labels) for item in industries.values()):
        raise ValueError("Some industries are missing months. Run dbt build and check the tests.")
    return {
        "has_rates": any(row[7] is not None for row in rows),
        "months": labels,
        "provisional": [month for month in labels if months[month]["provisional"]],
        "tuesdays": [months[month]["tuesdays"] for month in labels],
        "industries": list(industries.values()),
    }


def load_body():
    with cache_lock:
        version = database_version()
        if cache["body"] is None or cache["version"] != version:
            payload = build_payload(read_rows())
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
                self.reply(500, "application/json", json.dumps({"error": "The data is temporarily unavailable."}).encode())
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
