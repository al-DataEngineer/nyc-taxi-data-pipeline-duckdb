import requests
import json
from pathlib import Path
import duckdb
import requests

API_URL = "https://jsonplaceholder.typicode.com/posts"
DB_PATH = "nyc_taxi.duckdb"
RAW_JSON_PATH = Path("data/api_posts.json")

API_URL = "https://jsonplaceholder.typicode.com/posts"


def fetch_paginated_posts(limit: int = 25) -> list[dict]:
    
    all_records = []
    page = 1

    while True:
        response = requests.get(
            API_URL,
            params={"_page": page, "_limit": limit},
            timeout=15,
        )
        response.raise_for_status()
        batch = response.json()
        

        # Berhenti jika halaman sudah kosong
        if not batch:
            break

        all_records.extend(batch)
        print(f"[page {page}] Mengambil {len(batch)} data (total: {len(all_records)})")
        page += 1
    return all_records

def save_and_load_to_duckdb(records: list[dict]):
    # 1. Buat folder data/ jika belum ada, lalu simpan JSON mentah
    RAW_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(RAW_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)

    # 2. Muat JSON ke DuckDB berdampingan dengan tabel taksi
    con = duckdb.connect(DB_PATH)
    con.execute(f"""
        CREATE OR REPLACE TABLE raw_api_posts AS
        SELECT * FROM read_json_auto('{RAW_JSON_PATH.as_posix()}')
    """)

    print("\n=== Daftar Tabel di nyc_taxi.duckdb ===")
    con.sql("SHOW TABLES").show()

    print("\n=== Contoh Data raw_api_posts ===")
    con.sql("""
        SELECT id, userId, LEFT(title, 35) AS short_title
        FROM raw_api_posts
        LIMIT 5
    """).show()
    con.close()


if __name__ == "__main__":
    posts = fetch_paginated_posts(limit=25)
    print(f"\nSelesai menarik API! Total terkumpul: {len(posts)} baris.")
    save_and_load_to_duckdb(posts)