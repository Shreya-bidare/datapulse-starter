
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import DataLoad
from ..schemas import DataLoadResponse
from ..dependencies import get_current_user

router = APIRouter(
    prefix="/api/data-loads",
    tags=["Data Loads"]
)


@router.get("/", response_model=list[DataLoadResponse])
def get_data_loads(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    loads = db.query(DataLoad).order_by(DataLoad.id).all()
    return loads
