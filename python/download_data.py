"""Download New Orleans 311 service requests (2024-2025) from the city's open data portal.

Source: City of New Orleans, "311 OPCD Calls (2012-Present)", dataset 2jgv-pqrq on
data.nola.gov (public domain, CC0). No sign-in or API key is needed.

Usage:  python3 python/download_data.py
Output: data/raw/nola311_2024_2025.csv   (about 189,000 rows, about 46 MB)
"""
import csv
import os
import urllib.parse
import urllib.request

COLUMNS = [
    "service_request", "request_type", "request_reason", "date_created",
    "case_close_date", "request_status", "responsible_agency", "final_address",
    "address_councildis", "status", "contractor", "contractor_action",
    "latitude", "longitude",
]
WHERE = "date_created between '2024-01-01T00:00:00' and '2025-12-31T23:59:59'"
BASE = "https://data.nola.gov/resource/2jgv-pqrq.csv"


def main() -> None:
    params = {
        "$select": ",".join(COLUMNS),
        "$where": WHERE,
        "$order": "service_request",
        "$limit": "500000",
    }
    url = BASE + "?" + urllib.parse.urlencode(params)
    out_dir = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "nola311_2024_2025.csv")
    print("Downloading ... (this can take a minute)")
    with urllib.request.urlopen(url, timeout=300) as resp, open(out_path, "wb") as f:
        while chunk := resp.read(1 << 20):
            f.write(chunk)
    with open(out_path, encoding="utf-8", newline="") as f:
        rows = sum(1 for _ in csv.reader(f)) - 1
    print(f"Saved {rows:,} rows to {os.path.normpath(out_path)}")


if __name__ == "__main__":
    main()
