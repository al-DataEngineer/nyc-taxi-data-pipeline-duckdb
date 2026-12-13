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

con.close()