import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import AgentRun, AgentStep
from ..dependencies import get_current_user
from ..agent import run_agent

router = APIRouter(prefix="/api/agent", tags=["AI Agent"])


class AgentQuestion(BaseModel):
    question: str = Field(min_length=1, max_length=1000)


def parse_json(value):
    if not value:
        return None
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return value


@router.post("/run")
def execute_agent(
    request: AgentQuestion,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    try:
        return run_agent(db, request.question, current_user.username)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception as error:
        raise HTTPException(status_code=503, detail=str(error))


@router.get("/runs")
def get_agent_runs(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    limit = max(1, min(limit, 100))

    runs = (
        db.query(AgentRun)
        .order_by(AgentRun.created_at.desc())
        .limit(limit)
        .all()
    )

    return [
        {
            "id": run.id,
            "user": run.user,
            "question": run.question,
            "status": run.status,
            "recommendation": run.final_recommendation,
            "created_at": run.created_at,
            "completed_at": run.completed_at
        }
        for run in runs
    ]


@router.get("/runs/{run_id}")
def get_agent_run(
    run_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    run = db.query(AgentRun).filter(
        AgentRun.id == run_id
    ).first()

    if not run:
        raise HTTPException(status_code=404, detail="Agent run not found")

    steps = (
        db.query(AgentStep)
        .filter(AgentStep.run_id == run_id)
        .order_by(AgentStep.step_number)
        .all()
    )

    return {
        "id": run.id,
        "user": run.user,
        "question": run.question,
        "status": run.status,
        "recommendation": run.final_recommendation,
        "created_at": run.created_at,
        "completed_at": run.completed_at,
        "trace": [
            {
                "step": step.step_number,
                "tool": step.tool_name,
                "input": parse_json(step.tool_input),
                "output": parse_json(step.tool_output),
                "status": step.status,
                "created_at": step.created_at
            }
            for step in steps
        ]
    }
