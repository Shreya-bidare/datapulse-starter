from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Incident
from ..schemas import IncidentCreate, IncidentApproval, IncidentResponse
from ..dependencies import get_current_user, require_role
from ..audit import log_action

router = APIRouter(
    prefix="/api/incidents",
    tags=["Incidents"]
)


@router.get("/", response_model=list[IncidentResponse])
def get_incidents(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    return (
        db.query(Incident)
        .order_by(Incident.created_at.desc())
        .all()
    )


@router.get("/{incident_id}", response_model=IncidentResponse)
def get_incident(
    incident_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    return incident


@router.post("/draft", response_model=IncidentResponse)
def draft_incident(
    incident: IncidentCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    new_incident = Incident(
        load_id=incident.load_id,
        title=incident.title,
        description=incident.description,
        status="pending",
        recommendation=incident.recommendation
    )

    db.add(new_incident)
    db.commit()
    db.refresh(new_incident)

    return new_incident


@router.patch("/{incident_id}/approve", response_model=IncidentResponse)
def approve_incident(
    incident_id: int,
    decision: IncidentApproval,
    db: Session = Depends(get_db),
    current_user=Depends(require_role(["admin"]))
):
    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )

    if decision.status not in ["approved", "rejected"]:
        raise HTTPException(
            status_code=400,
            detail="Status must be approved or rejected"
        )

    if incident.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="Only pending incidents can be approved or rejected"
        )

    incident.status = decision.status

    log_action(
        db,
        current_user.username,
        "incident_approval",
        f"Incident {incident_id} was {decision.status}"
    )

    db.commit()
    db.refresh(incident)

    return incident
