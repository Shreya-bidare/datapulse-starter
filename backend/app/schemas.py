
from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class QualityCheckResponse(BaseModel):
    id: int
    load_id: Optional[int] = None
    rule_name: str
    status: str
    score: Optional[float] = None
    failed_records: int = 0
    severity: Optional[str] = None
    details: Optional[str] = None

    class Config:
        from_attributes = True


class DataLoadResponse(BaseModel):
    id: int
    dataset_id: Optional[int] = None
    month: str
    total_rows: int
    status: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class IncidentResponse(BaseModel):
    id: int
    load_id: Optional[int] = None
    title: str
    description: Optional[str] = None
    status: str
    recommendation: Optional[str] = None
    created_at: Optional[datetime] = None

class Config:
        from_attributes = True
class QualityCheckCreate(BaseModel):
    load_id: int
    rule_name: str
    status: str
    score: Optional[float] = None
    failed_records: int = 0
    severity: Optional[str] = None
    details: Optional[str] = None


class IncidentCreate(BaseModel):
    load_id: int
    title: str
    description: Optional[str] = None
    recommendation: Optional[str] = None


class IncidentApproval(BaseModel):
    status: str

class UserCreate(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"