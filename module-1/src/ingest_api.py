import duckdb
import requests

API_URL = "https://jsonplaceholder.typicode.com/users"
DB_PATH = "nyc_taxi.duckdb"


def fetch_paginated_users(limit: int = 4) -> list[dict]:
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

        if not batch:
            break

        all_records.extend(batch)
        print(f"[page {page}] Mengambil {len(batch)} user (total: {len(all_records)})")
        page += 1

    return all_records


def normalize_users(records: list[dict]) -> list[tuple]:
    rows = []
    for item in records:
        address = item.get("address", {})
        geo = address.get("geo", {})
        company = item.get("company", {})

        rows.append((
            item["id"],
            item["name"],
            item["email"],
            address.get("city"),
            float(geo["lat"]) if geo.get("lat") else None,
            float(geo["lng"]) if geo.get("lng") else None,
            company.get("name"),
        ))
    return rows


def load_users_idempotent(rows: list[tuple]):
    con = duckdb.connect(DB_PATH)

    # Skema eksplisit dengan PRIMARY KEY untuk mencegah duplikat
    con.execute("""
        CREATE TABLE IF NOT EXISTS raw_api_users (
            user_id INTEGER PRIMARY KEY,
            name VARCHAR NOT NULL,
            email VARCHAR,
            city VARCHAR,
            latitude DOUBLE,
            longitude DOUBLE,
            company_name VARCHAR,
            ingested_at TIMESTAMP
        )
    """)

    # Pemuatan idempoten (upsert): aman dijalankan berulang kali
    con.executemany("""
        INSERT OR REPLACE INTO raw_api_users
        VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    """, rows)

    total = con.execute("SELECT COUNT(*) FROM raw_api_users").fetchall()[0][0]
    print(f"\nTotal baris di raw_api_users: {total}")
    con.sql("""
        SELECT user_id, name, city, latitude, company_name
        FROM raw_api_users
        ORDER BY user_id
        LIMIT 5
    """).show()
    con.close()


if __name__ == "__main__":
    raw_users = fetch_paginated_users(limit=4)
    normalized_rows = normalize_users(raw_users)
    load_users_idempotent(normalized_rows)