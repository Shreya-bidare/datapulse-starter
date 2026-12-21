
from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    ForeignKey,
    Text
)

from .database import Base


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    description = Column(Text)
    source = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)


class DataLoad(Base):
    __tablename__ = "data_loads"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"))
    month = Column(String(20), nullable=False)
    total_rows = Column(Integer, default=0)
    status = Column(String(30), default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)


class QualityCheck(Base):
    __tablename__ = "quality_checks"

    id = Column(Integer, primary_key=True, index=True)
    load_id = Column(Integer, ForeignKey("data_loads.id"))
    rule_name = Column(String(150), nullable=False)
    status = Column(String(30), nullable=False)
    score = Column(Float)
    failed_records = Column(Integer, default=0)
    severity = Column(String(30))
    details = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)
    load_id = Column(Integer, ForeignKey("data_loads.id"))
    title = Column(String(255), nullable=False)
    description = Column(Text)
    status = Column(String(30), default="draft")
    recommendation = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user = Column(String(150))
    action = Column(String(150), nullable=False)
    details = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False)
    hashed_password = Column(Text, nullable=False)
    role = Column(String(30), default="viewer")
    created_at = Column(DateTime, default=datetime.utcnow)


# --------------------------------
# AI Agent Execution Tracking
# --------------------------------

class AgentRun(Base):
    __tablename__ = "agent_runs"

    id = Column(Integer, primary_key=True, index=True)
    user = Column(String(100))
    question = Column(Text, nullable=False)
    status = Column(String(30), default="running")
    final_recommendation = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)


class AgentStep(Base):
    __tablename__ = "agent_steps"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(
        Integer,
        ForeignKey("agent_runs.id"),
        nullable=False,
        index=True
    )
    step_number = Column(Integer, nullable=False)
    tool_name = Column(String(100), nullable=False)
    tool_input = Column(Text)
    tool_output = Column(Text)
    status = Column(String(30), default="success")
    created_at = Column(DateTime, default=datetime.utcnow)
