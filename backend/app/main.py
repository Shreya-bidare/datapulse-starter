from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routers.quality import router as quality_router
from .routers.loads import router as loads_router
from .routers.incidents import router as incidents_router
from .routers.auth import router as auth_router
from .routers.audit import router as audit_router
from .routers.knowledge import router as knowledge_router
from .routers.agent import router as agent_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="DataPulse API",
    description="Automated Data Quality Monitoring Platform",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(quality_router)
app.include_router(loads_router)
app.include_router(incidents_router)
app.include_router(auth_router)
app.include_router(audit_router)
app.include_router(knowledge_router)
app.include_router(agent_router)


@app.get("/")
def root():
    return {"message": "DataPulse API is running"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/health/db")
def database_health():
    from sqlalchemy import text

    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    return {"database": "connected"}
