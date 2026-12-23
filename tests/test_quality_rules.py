import json
from datetime import datetime, timedelta

import duckdb
import pytest
import yaml

from pipeline.scripts import evaluate_rules as evaluator


RULES = [
    {
        "name": "null_pickup",
        "type": "not_null",
        "column": "tpep_pickup_datetime",
        "severity": "critical",
    },
    {
        "name": "null_dropoff",
        "type": "not_null",
        "column": "tpep_dropoff_datetime",
        "severity": "critical",
    },
    {
        "name": "null_fare",
        "type": "not_null",
        "column": "fare_amount",
        "severity": "high",
    },
    {
        "name": "null_distance",
        "type": "not_null",
        "column": "trip_distance",
        "severity": "high",
    },
    {
        "name": "negative_fares",
        "type": "min",
        "column": "fare_amount",
        "value": 0,
        "severity": "critical",
    },
    {
        "name": "negative_distances",
        "type": "min",
        "column": "trip_distance",
        "value": 0,
        "severity": "critical",
    },
    {
        "name": "negative_total_amount",
        "type": "min",
        "column": "total_amount",
        "value": 0,
        "severity": "critical",
    },
    {
        "name": "invalid_timestamps",
        "type": "expression",
        "expression": "tpep_dropoff_datetime >= tpep_pickup_datetime",
        "severity": "critical",
    },
    {
        "name": "duplicate_records",
        "type": "unique",
        "severity": "high",
    },
]


def create_dataset(path, rule_name, should_fail):
    connection = duckdb.connect()

    pickup = datetime(2025, 1, 1, 10, 0)
    dropoff = pickup + timedelta(minutes=20)

    first = [
        pickup,
        dropoff,
        20.0,
        5.0,
        25.0,
    ]

    second = [
        pickup + timedelta(hours=1),
        dropoff + timedelta(hours=1),
        30.0,
        7.0,
        35.0,
    ]

    if should_fail:
        if rule_name == "null_pickup":
            first[0] = None
        elif rule_name == "null_dropoff":
            first[1] = None
        elif rule_name == "null_fare":
            first[2] = None
        elif rule_name == "null_distance":
            first[3] = None
        elif rule_name == "negative_fares":
            first[2] = -10.0
        elif rule_name == "negative_distances":
            first[3] = -5.0
        elif rule_name == "negative_total_amount":
            first[4] = -20.0
        elif rule_name == "invalid_timestamps":
            first[1] = pickup - timedelta(minutes=10)
        elif rule_name == "duplicate_records":
            second = first.copy()

    connection.execute("""
        CREATE TABLE taxi (
            tpep_pickup_datetime TIMESTAMP,
            tpep_dropoff_datetime TIMESTAMP,
            fare_amount DOUBLE,
            trip_distance DOUBLE,
            total_amount DOUBLE
        )
    """)

    connection.executemany(
        "INSERT INTO taxi VALUES (?, ?, ?, ?, ?)",
        [first, second],
    )

    safe_path = str(path).replace("'", "''")

    connection.execute(
        f"COPY taxi TO '{safe_path}' (FORMAT PARQUET)"
    )

    connection.close()


@pytest.mark.parametrize("rule", RULES, ids=lambda rule: rule["name"])
@pytest.mark.parametrize("should_fail", [False, True], ids=["pass", "fail"])
def test_quality_rule(tmp_path, monkeypatch, rule, should_fail):
    bronze_dir = tmp_path / "bronze"
    gold_dir = tmp_path / "gold"

    bronze_dir.mkdir()

    parquet_file = bronze_dir / "yellow_tripdata_2025-01.parquet"

    create_dataset(parquet_file, rule["name"], should_fail)

    rules_file = tmp_path / "quality_rules.yaml"

    with open(rules_file, "w") as file:
        yaml.safe_dump({
            "dataset": "NYC Yellow Taxi Test",
            "rules": [rule],
        }, file)

    monkeypatch.setattr(evaluator, "BRONZE_DIR", bronze_dir)
    monkeypatch.setattr(evaluator, "GOLD_DIR", gold_dir)
    monkeypatch.setattr(evaluator, "RULES_FILE", rules_file)

    evaluator.evaluate_rules("2025-01")

    report_file = gold_dir / "yaml_quality_report_2025-01.json"

    assert report_file.exists()

    with open(report_file) as file:
        report = json.load(file)

    result = report["results"][rule["name"]]

    expected_status = "FAIL" if should_fail else "PASS"
    expected_failed_records = 1 if should_fail else 0

    assert result["status"] == expected_status
    assert result["failed_records"] == expected_failed_records
    assert report["total_rules"] == 1
    assert report["total_rows"] == 2
@pytest.mark.parametrize(
    "age_days, expected_status",
    [
        (1, "PASS"),
        (45, "FAIL"),
    ],
)
def test_ingestion_freshness(
    tmp_path, monkeypatch, age_days, expected_status
):
    bronze_dir = tmp_path / "bronze"
    gold_dir = tmp_path / "gold"
    bronze_dir.mkdir()
    gold_dir.mkdir()

    parquet_file = bronze_dir / "yellow_tripdata_2025-01.parquet"

    create_dataset(parquet_file, "null_pickup", False)

    old_time = (
        datetime.now().timestamp() - age_days * 86400
    )
    import os
    os.utime(parquet_file, (old_time, old_time))

    rules_file = tmp_path / "quality_rules.yaml"
    with open(rules_file, "w") as file:
        yaml.safe_dump({
            "dataset": "Test",
            "rules": [{
                "name": "ingestion_freshness",
                "type": "freshness",
                "max_age_days": 30,
                "severity": "high",
            }],
        }, file)

    monkeypatch.setattr(evaluator, "BRONZE_DIR", bronze_dir)
    monkeypatch.setattr(evaluator, "GOLD_DIR", gold_dir)
    monkeypatch.setattr(evaluator, "RULES_FILE", rules_file)

    evaluator.evaluate_rules("2025-01")

    with open(gold_dir / "yaml_quality_report_2025-01.json") as file:
        report = json.load(file)

    assert report["results"]["ingestion_freshness"]["status"] == expected_status


@pytest.mark.parametrize(
    "previous_rows, current_rows, expected_status",
    [
        (100, 120, "PASS"),
        (100, 150, "FAIL"),
    ],
)
def test_row_count_change(
    tmp_path, monkeypatch,
    previous_rows, current_rows, expected_status
):
    bronze_dir = tmp_path / "bronze"
    gold_dir = tmp_path / "gold"
    bronze_dir.mkdir()
    gold_dir.mkdir()

    def create_parquet(path, rows):
        connection = duckdb.connect()
        connection.execute("""
            CREATE TABLE taxi (
                tpep_pickup_datetime TIMESTAMP,
                tpep_dropoff_datetime TIMESTAMP,
                fare_amount DOUBLE,
                trip_distance DOUBLE,
                total_amount DOUBLE
            )
        """)
        connection.execute(
            """
            INSERT INTO taxi
            SELECT
                TIMESTAMP '2025-01-01 10:00:00',
                TIMESTAMP '2025-01-01 10:20:00',
                20.0, 5.0, 25.0
            FROM range(?)
            """,
            [rows],
        )
        connection.execute(
            f"COPY taxi TO '{str(path)}' (FORMAT PARQUET)"
        )
        connection.close()

    create_parquet(
        bronze_dir / "yellow_tripdata_2025-01.parquet",
        previous_rows,
    )
    create_parquet(
        bronze_dir / "yellow_tripdata_2025-02.parquet",
        current_rows,
    )

    rules_file = tmp_path / "quality_rules.yaml"
    with open(rules_file, "w") as file:
        yaml.safe_dump({
            "dataset": "Test",
            "rules": [{
                "name": "row_count_change",
                "type": "row_count_change",
                "max_change_percent": 30,
                "severity": "high",
            }],
        }, file)

    monkeypatch.setattr(evaluator, "BRONZE_DIR", bronze_dir)
    monkeypatch.setattr(evaluator, "GOLD_DIR", gold_dir)
    monkeypatch.setattr(evaluator, "RULES_FILE", rules_file)

    evaluator.evaluate_rules("2025-02")

    with open(gold_dir / "yaml_quality_report_2025-02.json") as file:
        report = json.load(file)

    assert report["results"]["row_count_change"]["status"] == expected_status
