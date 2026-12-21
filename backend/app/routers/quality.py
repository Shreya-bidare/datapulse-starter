
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import QualityCheck
from ..schemas import QualityCheckResponse, QualityCheckCreate
from ..dependencies import get_current_user, require_role

router = APIRouter(
    prefix="/api/quality-checks",
    tags=["Quality Checks"]
)


@router.get("/", response_model=list[QualityCheckResponse])
def get_quality_checks(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    checks = db.query(QualityCheck).order_by(QualityCheck.id).all()
    return checks


@router.get("/summary")
def get_quality_summary(
    db: Session = Depends(get_db),
    current_user=Depends(require_role(["admin", "data_engineer"]))
):
    total_checks = db.query(QualityCheck).count()

    passed_checks = db.query(QualityCheck).filter(
        QualityCheck.status == "PASS"
    ).count()

    failed_checks = db.query(QualityCheck).filter(
        QualityCheck.status == "FAIL"
    ).count()

    score = (
        (passed_checks / total_checks) * 100
        if total_checks > 0 else 0
    )

    return {
        "total_checks": total_checks,
        "passed_checks": passed_checks,
        "failed_checks": failed_checks,
        "quality_score": round(score, 2)
    }


@router.post("/", response_model=QualityCheckResponse)
def create_quality_check(
    check: QualityCheckCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    new_check = QualityCheck(**check.model_dump())

    db.add(new_check)
    db.commit()
    db.refresh(new_check)

    return new_check
