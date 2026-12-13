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

con.close()