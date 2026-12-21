
from sqlalchemy.orm import Session

from .models import DataLoad, QualityCheck, Incident
from .knowledge.retrieval import search_documents


def get_load_results(db: Session, load_id: int):
    """Retrieve a load and all its quality-check results."""

    load = (
        db.query(DataLoad)
        .filter(DataLoad.id == load_id)
        .first()
    )

    if not load:
        return {"error": f"Load {load_id} was not found."}

    checks = (
        db.query(QualityCheck)
        .filter(QualityCheck.load_id == load_id)
        .order_by(QualityCheck.id)
        .all()
    )

    return {
        "load_id": load.id,
        "month": load.month,
        "total_rows": load.total_rows,
        "load_status": load.status,
        "total_checks": len(checks),
        "passed_checks": sum(
            1 for check in checks if check.status.upper() == "PASS"
        ),
        "failed_checks": sum(
            1 for check in checks if check.status.upper() == "FAIL"
        ),
        "checks": [
            {
                "rule_name": check.rule_name,
                "status": check.status,
                "failed_records": check.failed_records,
                "severity": check.severity,
                "details": check.details
            }
            for check in checks
        ]
    }


def compare_profiles(
    db: Session,
    load_id: int,
    comparison_load_id: int = None
):
    """
    Compare two explicitly selected loads when comparison_load_id
    is provided. Otherwise compare against the previous available month.
    """

    current_load = (
        db.query(DataLoad)
        .filter(DataLoad.id == load_id)
        .first()
    )

    if not current_load:
        return {"error": f"Load {load_id} was not found."}

    if comparison_load_id is not None:

        previous_load = (
            db.query(DataLoad)
            .filter(DataLoad.id == comparison_load_id)
            .first()
        )

        if not previous_load:
            return {
                "error": (
                    f"Comparison load {comparison_load_id} was not found."
                )
            }

        if previous_load.id == current_load.id:
            return {
                "error": "Cannot compare a load with itself."
            }

    else:

        loads = (
            db.query(DataLoad)
            .order_by(DataLoad.month.asc())
            .all()
        )

        current_index = next(
            (
                index
                for index, load in enumerate(loads)
                if load.id == load_id
            ),
            None
        )

        if current_index is None or current_index == 0:
            return {
                "load_id": load_id,
                "month": current_load.month,
                "current_rows": current_load.total_rows,
                "comparison_available": False,
                "message": "No previous monthly load is available."
            }

        previous_load = loads[current_index - 1]

    previous_rows = previous_load.total_rows or 0
    current_rows = current_load.total_rows or 0

    if previous_rows == 0:
        percentage_change = None
    else:
        percentage_change = (
            (current_rows - previous_rows) / previous_rows
        ) * 100

    return {
        "current_load_id": current_load.id,
        "current_month": current_load.month,
        "current_rows": current_rows,
        "previous_load_id": previous_load.id,
        "previous_month": previous_load.month,
        "previous_rows": previous_rows,
        "comparison_available": True,
        "row_difference": current_rows - previous_rows,
        "percentage_change": (
            round(percentage_change, 2)
            if percentage_change is not None
            else None
        ),
        "exceeds_30_percent_threshold": (
            abs(percentage_change) > 30
            if percentage_change is not None
            else None
        )
    }


def search_docs(question: str):
    """Search DataPulse documentation using RAG retrieval."""

    if not question or not question.strip():
        return {"error": "Search question cannot be empty."}

    documents = search_documents(
        question.strip(),
        top_k=5
    )

    return {
        "question": question,
        "results": [
            {
                "source": document["source"],
                "chunk_index": document["chunk_index"],
                "content": document["content"],
                "distance": round(document["distance"], 4)
            }
            for document in documents
        ]
    }


def draft_incident(
    db: Session,
    load_id: int,
    title: str,
    description: str,
    recommendation: str
):
    """Create a pending incident draft. Human approval is required."""

    load = (
        db.query(DataLoad)
        .filter(DataLoad.id == load_id)
        .first()
    )

    if not load:
        return {
            "error": f"Cannot draft incident: load {load_id} was not found."
        }

    incident = Incident(
        load_id=load_id,
        title=title,
        description=description,
        recommendation=recommendation,
        status="pending"
    )

    db.add(incident)
    db.commit()
    db.refresh(incident)

    return {
        "incident_id": incident.id,
        "load_id": incident.load_id,
        "title": incident.title,
        "description": incident.description,
        "recommendation": incident.recommendation,
        "status": incident.status,
        "message": "Incident draft created. Human approval is required."
    }
