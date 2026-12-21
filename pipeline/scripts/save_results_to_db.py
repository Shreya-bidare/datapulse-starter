
import argparse
import json
import re
from pathlib import Path

from app.database import SessionLocal
from app.models import Dataset, DataLoad, QualityCheck

GOLD_DIR = Path("pipeline/data/gold")


def save_results(month):
    report_file = GOLD_DIR / f"yaml_quality_report_{month}.json"

    if not report_file.exists():
        raise FileNotFoundError(
            f"Quality report not found: {report_file}. "
            "Run evaluate_rules.py for this month first."
        )

    with open(report_file, "r") as file:
        report = json.load(file)

    if report.get("month") != month:
        raise ValueError(
            f"Report month mismatch: expected {month}, "
            f"found {report.get('month')}"
        )

    db = SessionLocal()

    try:
        dataset = db.query(Dataset).filter_by(
            name=report["dataset"]
        ).first()

        if not dataset:
            dataset = Dataset(
                name=report["dataset"],
                description="NYC Yellow Taxi trip data",
                source="NYC TLC"
            )
            db.add(dataset)
            db.flush()

        data_load = db.query(DataLoad).filter_by(
            dataset_id=dataset.id,
            month=report["month"]
        ).first()

        if data_load:
            data_load.total_rows = report["total_rows"]
            data_load.status = "completed"

            db.query(QualityCheck).filter_by(
                load_id=data_load.id
            ).delete(synchronize_session=False)

        else:
            data_load = DataLoad(
                dataset_id=dataset.id,
                month=report["month"],
                total_rows=report["total_rows"],
                status="completed"
            )
            db.add(data_load)
            db.flush()

        for rule_name, result in report["results"].items():
            status = result["status"]

            if status == "PASS":
                score = 100
            elif status == "FAIL":
                score = 0
            else:
                score = None

            check = QualityCheck(
                load_id=data_load.id,
                rule_name=rule_name,
                status=status,
                score=score,
                failed_records=result.get("failed_records", 0),
                severity=result.get("severity", "medium"),
                details=result.get(
                    "details",
                    f"Failed records: {result.get('failed_records', 0)}"
                )
            )

            db.add(check)

        db.commit()

        print("\nSuccessfully saved report to PostgreSQL!")
        print("Dataset ID:", dataset.id)
        print("Data Load ID:", data_load.id)
        print("Month:", data_load.month)
        print("Total rows:", f"{data_load.total_rows:,}")
        print("Quality checks inserted:", len(report["results"]))
        print("Passed:", report.get("passed_rules", 0))
        print("Failed:", report.get("failed_rules", 0))
        print("Skipped:", report.get("skipped_rules", 0))
        print("Quality score:", f"{report.get('quality_score', 0)}%")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Save monthly quality results to PostgreSQL."
    )

    parser.add_argument(
        "month",
        help="Dataset month in YYYY-MM format, for example 2025-01"
    )

    args = parser.parse_args()

    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", args.month):
        parser.error(
            "Month must use YYYY-MM format, for example 2025-01"
        )

    save_results(args.month)
