"""A tiny paginated REST API (standard library only) that serves data/raw/api_sales.json.

GET /sales?page=1&page_size=1000&updated_since=2025-06-01
-> {"page": 1, "page_size": 1000, "total_pages": 37, "total_records": 36000, "data": [...]}
"""
import json
import math
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .config import RAW_DIR


def _load():
    path = RAW_DIR / "api_sales.json"
    return json.loads(path.read_text()) if path.exists() else []


class Handler(BaseHTTPRequestHandler):
    records = None

    def do_GET(self):  # noqa: N802
        url = urlparse(self.path)
        if url.path != "/sales":
            self.send_response(404)
            self.end_headers()
            return
        q = parse_qs(url.query)
        page = max(int(q.get("page", ["1"])[0]), 1)
        size = min(max(int(q.get("page_size", ["1000"])[0]), 1), 5000)
        since = q.get("updated_since", [None])[0]

        rows = Handler.records
        if since:
            # keep rows whose (raw) date string sorts >= since; messy dates are left for the ETL to reject
            rows = [r for r in rows if str(r.get("order_date", "")).replace("/", "-") >= since]

        total = len(rows)
        body = json.dumps({
            "page": page, "page_size": size,
            "total_pages": max(math.ceil(total / size), 1), "total_records": total,
            "data": rows[(page - 1) * size: page * size],
        }).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # keep the console quiet
        pass


def make_server(host="127.0.0.1", port=8000):
    Handler.records = _load()
    return ThreadingHTTPServer((host, port), Handler)


if __name__ == "__main__":
    server = make_server()
    print(f"Mock API serving {len(Handler.records):,} records on http://127.0.0.1:8000/sales")
    server.serve_forever()
