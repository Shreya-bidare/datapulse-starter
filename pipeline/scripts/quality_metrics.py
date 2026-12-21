
import duckdb
import json
import os
from datetime import datetime, timezone

SILVER_FILE = "pipeline/data/silver/yellow_tripdata_2025-01_cleaned.parquet"
BRONZE_FILE = "pipeline/data/bronze/yellow_tripdata_2025-01.parquet"
GOLD_DIR = "pipeline/data/gold"

os.makedirs(GOLD_DIR, exist_ok=True)

connection = duckdb.connect()

# Total cleaned records
total_rows = connection.execute(f"""
    SELECT COUNT(*) FROM read_parquet('{SILVER_FILE}')
""").fetchone()[0]

null_checks = connection.execute(f"""
    SELECT
        COUNT(*) FILTER (WHERE tpep_pickup_datetime IS NULL) AS null_pickup,
        COUNT(*) FILTER (WHERE tpep_dropoff_datetime IS NULL) AS null_dropoff,
        COUNT(*) FILTER (WHERE fare_amount IS NULL) AS null_fare,
        COUNT(*) FILTER (WHERE trip_distance IS NULL) AS null_distance
    FROM read_parquet('{BRONZE_FILE}')
""").fetchone()

invalid_checks = connection.execute(f"""
    SELECT
        COUNT(*) FILTER (WHERE fare_amount < 0) AS negative_fares,
        COUNT(*) FILTER (WHERE trip_distance < 0) AS negative_distances,
        COUNT(*) FILTER (
            WHERE tpep_dropoff_datetime < tpep_pickup_datetime
        ) AS invalid_timestamps
    FROM read_parquet('{BRONZE_FILE}')
""").fetchone()
# Duplicate check: identical complete records
duplicate_count = connection.execute(f"""
    SELECT COALESCE(SUM(record_count - 1), 0)
    FROM (
        SELECT *, COUNT(*) AS record_count
        FROM read_parquet('{SILVER_FILE}')
        GROUP BY ALL
        HAVING COUNT(*) > 1
    )
""").fetchone()[0]


# Build quality results
checks = {
    "null_pickup": null_checks[0],
    "null_dropoff": null_checks[1],
    "null_fare": null_checks[2],
    "null_distance": null_checks[3],
    "negative_fares": invalid_checks[0],
    "negative_distances": invalid_checks[1],
    "invalid_timestamps": invalid_checks[2],
    "duplicate_records": duplicate_count
}

# Each check passes if no failing records are found.
passed_checks = sum(value == 0 for value in checks.values())
total_checks = len(checks)
quality_score = round((passed_checks / total_checks) * 100, 2)

report = {
    "dataset": "NYC Yellow Taxi",
    "month": "2025-01",
    "total_rows": total_rows,
    "quality_score": quality_score,
    "passed_checks": passed_checks,
    "total_checks": total_checks,
    "checks": checks,
    "generated_at": datetime.now(timezone.utc).isoformat()
}

# Save Gold report
report_path = f"{GOLD_DIR}/quality_report_2025-01.json"

with open(report_path, "w") as file:
    json.dump(report, file, indent=4)

print("\n========== GOLD QUALITY REPORT ==========")
print(json.dumps(report, indent=4))
print("\nReport saved to:", report_path)
