import duckdb
import os

# paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_FILE = os.path.join(BASE_DIR, "nasa.duckdb")
CSV_FILE = os.path.join(BASE_DIR, "datasets", "asteroid data.csv")


def get_connection():
    return duckdb.connect(DB_FILE)


def setup_database():
    conn = get_connection()

    # lodding the CSV into a DuckDB table
    conn.execute(f"""
        CREATE OR REPLACE TABLE asteroids AS
        SELECT
            name,
            CAST(absolute_magnitude AS DOUBLE) AS absolute_magnitude,
            is_potentially_hazardous,
            CAST(diameter_min_m AS DOUBLE) AS diameter_min_m,
            CAST(diameter_max_m AS DOUBLE) AS diameter_max_m,
            CAST(close_approach_date AS DATE) AS close_approach_date,
            CAST(miss_distance_km AS DOUBLE) AS miss_distance_km,
            CAST(relative_velocity_kps AS DOUBLE) AS relative_velocity_kps
        FROM read_csv_auto('{CSV_FILE}')
    """)

    conn.close()


def run_query(sql, params=None):
    conn = get_connection()
    if params:
        result = conn.execute(sql, params).fetchall()
    else:
        result = conn.execute(sql).fetchall()
    conn.close()
    return result
