
import argparse
import duckdb
from pathlib import Path

BRONZE_DIR = Path("pipeline/data/bronze")
SILVER_DIR = Path("pipeline/data/silver")


def clean_data(month):
    bronze_file = BRONZE_DIR / f"yellow_tripdata_{month}.parquet"
    silver_file = SILVER_DIR / f"yellow_tripdata_{month}_cleaned.parquet"

    if not bronze_file.exists():
        raise FileNotFoundError(
            f"Bronze file not found: {bronze_file}"
        )

    SILVER_DIR.mkdir(parents=True, exist_ok=True)

    connection = duckdb.connect()

    try:
        # Read the original Bronze data
        connection.execute(
            """
            CREATE OR REPLACE TEMP TABLE raw_taxi AS
            SELECT * FROM read_parquet(?)
            """,
            [str(bronze_file)]
        )

        original_count = connection.execute(
            "SELECT COUNT(*) FROM raw_taxi"
        ).fetchone()[0]

        # Clean and standardize the data
        connection.execute(
            """
            COPY (
                SELECT
                    VendorID AS vendor_id,
                    tpep_pickup_datetime AS pickup_datetime,
                    tpep_dropoff_datetime AS dropoff_datetime,
                    passenger_count,
                    trip_distance,
                    RatecodeID AS rate_code_id,
                    store_and_fwd_flag,
                    PULocationID AS pickup_location_id,
                    DOLocationID AS dropoff_location_id,
                    payment_type,
                    fare_amount,
                    extra,
                    mta_tax,
                    tip_amount,
                    tolls_amount,
                    improvement_surcharge,
                    total_amount,
                    congestion_surcharge,
                    Airport_fee AS airport_fee,
                    cbd_congestion_fee
                FROM raw_taxi
                WHERE
                    tpep_pickup_datetime IS NOT NULL
                    AND tpep_dropoff_datetime IS NOT NULL
                    AND tpep_dropoff_datetime >= tpep_pickup_datetime
                    AND trip_distance >= 0
                    AND fare_amount >= 0
                    AND total_amount >= 0
            )
            TO ?
            (FORMAT PARQUET)
            """,
            [str(silver_file)]
        )

        cleaned_count = connection.execute(
            "SELECT COUNT(*) FROM read_parquet(?)",
            [str(silver_file)]
        ).fetchone()[0]

        print("\n========== BRONZE TO SILVER RESULTS ==========")
        print("Month:", month)
        print(f"Original records: {original_count:,}")
        print(f"Cleaned records: {cleaned_count:,}")
        print(f"Records removed: {original_count - cleaned_count:,}")
        print("Silver file:", silver_file)

        print("\n========== CLEANED DATA SAMPLE ==========")
        sample = connection.execute(
            "SELECT * FROM read_parquet(?) LIMIT 5",
            [str(silver_file)]
        ).fetchall()

        for row in sample:
            print(row)

    finally:
        connection.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Clean a monthly NYC Yellow Taxi dataset."
    )

    parser.add_argument(
        "month",
        help="Dataset month in YYYY-MM format, for example 2025-01"
    )

    args = parser.parse_args()

    clean_data(args.month)
