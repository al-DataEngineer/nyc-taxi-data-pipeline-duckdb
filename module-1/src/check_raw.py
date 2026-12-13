import duckdb

DB_PATH = "nyc_taxi.duckdb"
TABLE = "raw_green_trips_2026_01"

con = duckdb.connect(DB_PATH, read_only=True)

# 1. Cek jumlah baris & duplikat baris identik
total_rows, distinct_rows = con.execute(f"""
    SELECT
        (SELECT COUNT(*) FROM {TABLE}),
        (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM {TABLE}))
""").fetchall()[0]
print(f"=== 1. Row Count & Duplicates ({TABLE}) ===")
print(f"Total baris   : {total_rows:,}")
print(f"Baris unik    : {distinct_rows:,}")
print(f"Duplikat persis: {total_rows - distinct_rows:,}")

# 2. Cek skema (nama kolom & tipe data)
print("\n=== 2. Schema (5 kolom pertama) ===")
con.sql(f"DESCRIBE {TABLE}").limit(5).show()

# 3. Cek nilai NULL pada kolom penting
print("=== 3. Null Checks ===")
con.sql(f"""
    SELECT
        COUNT(*) FILTER (WHERE lpep_pickup_datetime IS NULL) AS null_pickup,
        COUNT(*) FILTER (WHERE PULocationID IS NULL) AS null_pu_zone,
        COUNT(*) FILTER (WHERE DOLocationID IS NULL) AS null_do_zone,
        COUNT(*) FILTER (WHERE passenger_count IS NULL) AS null_passenger,
        COUNT(*) FILTER (WHERE total_amount IS NULL) AS null_total
    FROM {TABLE}
""").show()

# 4. Cek rentang tanggal & anomali di luar Januari 2026
print("=== 4. Date Range Check ===")
con.sql(f"""
    SELECT
        MIN(lpep_pickup_datetime) AS min_pickup,
        MAX(lpep_pickup_datetime) AS max_pickup,
        COUNT(*) FILTER (
            WHERE lpep_pickup_datetime < '2026-01-01'
               OR lpep_pickup_datetime >= '2026-02-01'
        ) AS out_of_range_rows
    FROM {TABLE}
""").show()

# 5. Validasi otomatis (fail-fast untuk aturan kritis)
print("\n=== 5. Automated Quality Checks ===")
null_pickup, null_total, null_passenger, out_of_range = con.execute(f"""
    SELECT
        COUNT(*) FILTER (WHERE lpep_pickup_datetime IS NULL),
        COUNT(*) FILTER (WHERE total_amount IS NULL),
        COUNT(*) FILTER (WHERE passenger_count IS NULL),
        COUNT(*) FILTER (
            WHERE lpep_pickup_datetime < '2026-01-01'
               OR lpep_pickup_datetime >= '2026-02-01'
        )
    FROM {TABLE}
""").fetchall()[0]

# Aturan wajib (jika gagal, hentikan pipeline)
assert total_rows > 0, "Tabel kosong!"
assert total_rows == distinct_rows, f"Ditemukan {total_rows - distinct_rows} baris duplikat!"
assert null_pickup == 0, f"Ada {null_pickup} baris dengan pickup datetime NULL!"
assert null_total == 0, f"Ada {null_total} baris dengan total_amount NULL!"
print("[PASS] Semua validasi kritis lolos.")

# Peringatan lunak (tidak menghentikan pipeline, jadi catatan pembersihan)
if null_passenger > 0:
    print(f"[WARN] {null_passenger:,} baris memiliki passenger_count NULL.")
if out_of_range > 0:
    print(f"[WARN] {out_of_range:,} baris di luar Januari 2026 (perlu difilter saat transformasi).")

    # 6. Cek rentang nilai valid (jarak perjalanan & tarif)
print("\n=== 6. Value Range Checks (trip_distance & fare_amount) ===")
con.sql(f"""
    SELECT
        MIN(trip_distance) AS min_dist,
        MAX(trip_distance) AS max_dist,
        COUNT(*) FILTER (WHERE trip_distance <= 0) AS non_positive_dist,
        MIN(fare_amount) AS min_fare,
        MAX(fare_amount) AS max_fare,
        COUNT(*) FILTER (WHERE fare_amount < 0) AS negative_fare
    FROM {TABLE}
""").show()

non_positive_dist, negative_fare = con.execute(f"""
    SELECT
        COUNT(*) FILTER (WHERE trip_distance <= 0),
        COUNT(*) FILTER (WHERE fare_amount < 0)
    FROM {TABLE}
""").fetchall()[0]

if non_positive_dist > 0:
    print(f"[WARN] {non_positive_dist:,} baris memiliki trip_distance <= 0.")
if negative_fare > 0:
    print(f"[WARN] {negative_fare:,} baris memiliki fare_amount negatif (kemungkinan refund/void).")

# 7. Verifikasi perkiraan jumlah baris per partisi/bulan
print("\n=== 7. Monthly Partition Row Count Checks ===")
monthly_tables = [
    "raw_green_trips_2026_01",
    "raw_green_trips_2026_02",
]
MIN_EXPECTED_ROWS = 10_000

for tbl in monthly_tables:
    row_count = con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchall()[0][0]
    assert row_count >= MIN_EXPECTED_ROWS, (
        f"{tbl} hanya memiliki {row_count:,} baris (di bawah batas {MIN_EXPECTED_ROWS:,})!"
    )
    print(f"[PASS] {tbl}: {row_count:,} baris (>= {MIN_EXPECTED_ROWS:,})")

con.close()