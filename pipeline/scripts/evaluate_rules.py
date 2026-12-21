
import argparse
import json
from pathlib import Path
from datetime import datetime, timezone

import duckdb
import yaml


BRONZE_DIR = Path("pipeline/data/bronze")
GOLD_DIR = Path("pipeline/data/gold")
RULES_FILE = Path("pipeline/rules/quality_rules.yaml")


def get_previous_month(month):
    year, month_number = map(int, month.split("-"))

    if month_number == 1:
        return f"{year - 1}-12"

    return f"{year}-{month_number - 1:02d}"


def evaluate_rules(month):
    bronze_path = BRONZE_DIR / f"yellow_tripdata_{month}.parquet"

    if not bronze_path.exists():
        raise FileNotFoundError(f"Bronze file not found: {bronze_path}")

    with open(RULES_FILE, "r") as file:
        config = yaml.safe_load(file)

    rules = config.get("rules", [])

    connection = duckdb.connect()

    total_rows = connection.execute(
        f"SELECT COUNT(*) FROM read_parquet('{bronze_path}')"
    ).fetchone()[0]

    results = {}

    for rule in rules:
        name = rule["name"]
        rule_type = rule["type"]
        severity = rule.get("severity", "medium")

        failed_records = 0
        details = ""

        try:
            if rule_type == "not_null":
                column = rule["column"]

                failed_records = connection.execute(
                    f"""
                    SELECT COUNT(*)
                    FROM read_parquet('{bronze_path}')
                    WHERE "{column}" IS NULL
                    """
                ).fetchone()[0]

            elif rule_type == "min":
                column = rule["column"]
                value = rule["value"]

                failed_records = connection.execute(
                    f"""
                    SELECT COUNT(*)
                    FROM read_parquet('{bronze_path}')
                    WHERE "{column}" < {value}
                    """
                ).fetchone()[0]

            elif rule_type == "expression":
                expression = rule["expression"]

                failed_records = connection.execute(
                    f"""
                    SELECT COUNT(*)
                    FROM read_parquet('{bronze_path}')
                    WHERE NOT ({expression})
                    """
                ).fetchone()[0]

            elif rule_type == "unique":
                failed_records = connection.execute(
                    f"""
                    SELECT COUNT(*)
                    FROM (
                        SELECT *
                        FROM read_parquet('{bronze_path}')
                        GROUP BY ALL
                        HAVING COUNT(*) > 1
                    ) AS duplicates
                    """
                ).fetchone()[0]

            elif rule_type == "freshness":
                max_age_days = float(rule.get("max_age_days", 30))

                modified_time = datetime.fromtimestamp(
                    bronze_path.stat().st_mtime,
                    tz=timezone.utc
                )

                current_time = datetime.now(timezone.utc)
                age_days = (
                    current_time - modified_time
                ).total_seconds() / 86400

                failed_records = 1 if age_days > max_age_days else 0

                details = (
                    f"File age: {age_days:.2f} days; "
                    f"maximum allowed age: {max_age_days} days."
                )

            elif rule_type == "row_count_change":
                max_change = float(
                    rule.get("max_change_percent", 30)
                )

                previous_month = get_previous_month(month)

                previous_path = (
                    BRONZE_DIR /
                    f"yellow_tripdata_{previous_month}.parquet"
                )

                if not previous_path.exists():
                    results[name] = {
                        "failed_records": 0,
                        "status": "SKIP",
                        "severity": severity,
                        "details": (
                            f"Cannot compare {month} with "
                            f"{previous_month}: previous month's "
                            "Bronze file is unavailable."
                        )
                    }
                    continue

                previous_rows = connection.execute(
                    f"""
                    SELECT COUNT(*)
                    FROM read_parquet('{previous_path}')
                    """
                ).fetchone()[0]

                if previous_rows == 0:
                    results[name] = {
                        "failed_records": 0,
                        "status": "SKIP",
                        "severity": severity,
                        "details": (
                            f"Cannot calculate monthly change because "
                            f"{previous_month} contains zero rows."
                        )
                    }
                    continue

                change_percent = (
                    abs(total_rows - previous_rows)
                    / previous_rows
                ) * 100

                failed_records = (
                    1 if change_percent > max_change else 0
                )

                details = (
                    f"Previous month: {previous_month} "
                    f"({previous_rows} rows); "
                    f"current month: {month} ({total_rows} rows); "
                    f"change: {change_percent:.2f}%; "
                    f"maximum allowed: {max_change}%."
                )

            else:
                raise ValueError(
                    f"Unsupported rule type: {rule_type}"
                )

            status = "FAIL" if failed_records > 0 else "PASS"

            results[name] = {
                "failed_records": failed_records,
                "status": status,
                "severity": severity,
                "details": details or (
                    f"Failed records: {failed_records}"
                )
            }

        except Exception as error:
            connection.close()
            raise RuntimeError(
                f"Error evaluating rule '{name}': {error}"
            ) from error

    connection.close()

    passed_rules = sum(
        1 for result in results.values()
        if result["status"] == "PASS"
    )

    failed_rules = sum(
        1 for result in results.values()
        if result["status"] == "FAIL"
    )

    skipped_rules = sum(
        1 for result in results.values()
        if result["status"] == "SKIP"
    )

    evaluated_rules = passed_rules + failed_rules

    quality_score = (
        round((passed_rules / evaluated_rules) * 100, 2)
        if evaluated_rules > 0 else 0
    )

    report = {
        "dataset": config.get("dataset", "Unknown"),
        "month": month,
        "total_rows": total_rows,
        "total_rules": len(results),
        "evaluated_rules": evaluated_rules,
        "passed_rules": passed_rules,
        "failed_rules": failed_rules,
        "skipped_rules": skipped_rules,
        "quality_score": quality_score,
        "results": results,
        "generated_at": datetime.now(timezone.utc).isoformat()
    }

    GOLD_DIR.mkdir(parents=True, exist_ok=True)

    output_path = GOLD_DIR / f"yaml_quality_report_{month}.json"

    with open(output_path, "w") as file:
        json.dump(report, file, indent=4)

    print(f"\nQuality evaluation completed for {month}")
    print(f"Total rows: {total_rows}")
    print(f"Passed: {passed_rules}")
    print(f"Failed: {failed_rules}")
    print(f"Skipped: {skipped_rules}")
    print(f"Quality score: {quality_score}%")
    print(f"Report saved to: {output_path}")

    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--month", required=True)

    args = parser.parse_args()
    evaluate_rules(args.month)
