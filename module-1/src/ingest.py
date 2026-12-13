import duckdb
import argparse
import duckdb

DB_PATH = "nyc_taxi.duckdb"
ZONE_URL = "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv"


def ingest_zones(con):
    con.execute(f"""
        CREATE OR REPLACE TABLE raw_taxi_zones AS
        SELECT * FROM read_csv_auto('{ZONE_URL}')
    """)
    total = con.execute("SELECT COUNT(*) FROM raw_taxi_zones").fetchone()[0]
    print(f"[zones] Berhasil memuat {total:,} baris ke raw_taxi_zones.")


def ingest_trips(con, service: str, year: int, month: int):
    url = (
        f"https://d37ci6vzurychx.cloudfront.net/trip-data/"
        f"{service}_tripdata_{year}-{month:02d}.parquet"
    )
    table_name = f"raw_{service}_trips_{year}_{month:02d}"

    print(f"[trips] Mengunduh & memuat {url} ...")
    con.execute(f"""
        CREATE OR REPLACE TABLE {table_name} AS
        SELECT * FROM read_parquet('{url}')
    """)

    total = con.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
    cols = [row[0] for row in con.execute(f"DESCRIBE {table_name}").fetchall()]
    print(f"[trips] Berhasil memuat {total:,} baris ke {table_name}.")
    print(f"[trips] Kolom ({len(cols)}): {cols}")


def parse_args():
    parser = argparse.ArgumentParser(description="Ingest NYC Taxi data ke DuckDB")
    parser.add_argument("--service", choices=["green", "yellow"], default="green")
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--month", type=int, default=1)
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    con = duckdb.connect(DB_PATH)
    ingest_zones(con)
    ingest_trips(con, service=args.service, year=args.year, month=args.month)
    con.close()