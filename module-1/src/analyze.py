import duckdb

DB_PATH = "nyc_taxi.duckdb"

# read_only=True mencegah kueri analisis mengubah data mentah secara tidak sengaja
con = duckdb.connect(DB_PATH, read_only=True)

query = """
SELECT
    z.Borough,
    z.Zone AS pickup_zone,
    COUNT(*) AS total_trips,
    ROUND(AVG(t.trip_distance), 2) AS avg_distance_miles,
    ROUND(AVG(t.total_amount), 2) AS avg_total_amount
FROM raw_green_trips_2026_01 AS t
LEFT JOIN raw_taxi_zones AS z
    ON t.PULocationID = z.LocationID
GROUP BY z.Borough, z.Zone
ORDER BY total_trips DESC
LIMIT 10
"""

window_query = """
WITH zone_stats AS (
    SELECT
        z.Borough,
        z.Zone AS pickup_zone,
        COUNT(*) AS total_trips
    FROM raw_green_trips_2026_01 AS t
    LEFT JOIN raw_taxi_zones AS z
        ON t.PULocationID = z.LocationID
    WHERE z.Borough IS NOT NULL
      AND z.Borough NOT IN ('Unknown', 'N/A')
    GROUP BY z.Borough, z.Zone
),
ranked_zones AS (
    SELECT
        Borough,
        pickup_zone,
        total_trips,
        RANK() OVER (
            PARTITION BY Borough
            ORDER BY total_trips DESC
        ) AS rank_in_borough,
        ROUND(
            100.0 * total_trips / SUM(total_trips) OVER (PARTITION BY Borough),
            2
        ) AS pct_of_borough
    FROM zone_stats
)
SELECT *
FROM ranked_zones
WHERE rank_in_borough <= 3
ORDER BY Borough, rank_in_borough
"""

print("\n=== Top 3 Zona per Borough ===")
con.sql(window_query).show()
# .show() bawaan DuckDB langsung mencetak hasil dalam format tabel rapi di terminal
con.sql(query).show()

route_query = """
WITH route_stats AS (
    SELECT
        pu.Zone AS pickup_zone,
        dz.Zone AS dropoff_zone,
        COUNT(*) AS total_trips,
        ROUND(AVG(t.trip_distance), 2) AS avg_distance,
        ROUND(SUM(t.total_amount), 2) AS total_revenue
    FROM raw_green_trips_2026_01 AS t
    LEFT JOIN raw_taxi_zones AS pu
        ON t.PULocationID = pu.LocationID
    LEFT JOIN raw_taxi_zones AS dz
        ON t.DOLocationID = dz.LocationID
    GROUP BY pu.Zone, dz.Zone
)
SELECT
    ROW_NUMBER() OVER (ORDER BY total_trips DESC) AS route_rank,
    pickup_zone,
    dropoff_zone,
    total_trips,
    avg_distance,
    total_revenue
FROM route_stats
ORDER BY route_rank
LIMIT 10
"""

print("\n=== Top 10 Rute (Jemput -> Turun) ===")
con.sql(route_query).show()

daily_query = """
WITH daily_stats AS (
    SELECT
        CAST(lpep_pickup_datetime AS DATE) AS trip_date,
        COUNT(*) AS total_trips,
        ROUND(SUM(trip_distance), 2) AS total_distance,
        ROUND(SUM(total_amount), 2) AS daily_revenue
    FROM raw_green_trips_2026_01
    WHERE lpep_pickup_datetime >= '2026-01-01'
      AND lpep_pickup_datetime < '2026-02-01'
    GROUP BY trip_date
)
SELECT
    trip_date,
    total_trips,
    daily_revenue,
    LAG(daily_revenue) OVER (ORDER BY trip_date) AS prev_day_revenue,
    ROUND(
        daily_revenue - LAG(daily_revenue) OVER (ORDER BY trip_date),
        2
    ) AS revenue_diff,
    ROUND(
        SUM(daily_revenue) OVER (
            ORDER BY trip_date
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ),
        2
    ) AS rolling_7d_revenue
FROM daily_stats
ORDER BY trip_date
LIMIT 10
"""

print("\n=== Tren Pendapatan Harian & Rolling 7 Hari (Januari 2026) ===")
con.sql(daily_query).show()

con.close()