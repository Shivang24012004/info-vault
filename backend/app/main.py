from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import json
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
import logging
from app.core.database import Base, engine
from app.core.opensearch import client as opensearch_client
from app.models.Chat import Chat
from app.models.Conversation import Conversation
from app.models.Document import Document
from app.models.DocumentChunk import DocumentChunk
from app.models.Jobs import Jobs
from app.models.Permission import Permission
from app.models.RefreshToken import RefreshToken
from app.models.TenantProvisioning import TenantProvisioning
from app.models.UserPermission import UserPermission
from app.routes.AuthRoute import router as auth_router
from app.routes.ChatRoute import router as chat_router
from app.routes.ConversationRoute import router as conversation_router
from app.routes.DocumentRoute import router as document_router
from app.routes.PermissionRoute import router as permission_router
from app.routes.TenantRoute import router as tenant_router
from app.routes.UserRoute import router as user_router

logger = logging.getLogger(__name__)

def _run_sql(statement: str, *, warning: str | None = None) -> None:
    """Run one statement in its own transaction so a failure cannot roll back others."""
    try:
        with engine.begin() as connection:
            connection.execute(text(statement))
    except SQLAlchemyError as exc:
        if warning:
            logger.info(f"{warning}: {exc}")


def _ensure_schema() -> None:
    """Create tables without letting one optional failure block the rest."""
    # Must commit before create_all: document_chunks needs the vector type.
    _run_sql(
        "CREATE EXTENSION IF NOT EXISTS vector",
        warning="Warning: Could not enable pgvector extension",
    )

    try:
        Base.metadata.create_all(bind=engine)
    except SQLAlchemyError as exc:
        logger.info(f"Warning: Full schema create failed, creating tables individually: {exc}")
        for table in Base.metadata.sorted_tables:
            try:
                table.create(bind=engine, checkfirst=True)
            except SQLAlchemyError as table_exc:
                logger.info(f"Warning: Could not create table '{table.name}': {table_exc}")

    # Migrations only after tables exist, each in its own transaction.
    _run_sql(
        "ALTER TABLE permissions "
        "ALTER COLUMN resource_id TYPE VARCHAR(255) "
        "USING resource_id::text"
    )
    _run_sql(
        "ALTER TABLE chats "
        "ADD COLUMN IF NOT EXISTS source VARCHAR(16) "
        "NOT NULL DEFAULT 'user'",
        warning="Warning: Could not add chats.source column",
    )


def _database_health() -> tuple[bool, str]:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, "up"
    except SQLAlchemyError as exc:
        return False, str(exc.__class__.__name__)

def _ensure_opensearch_schema() -> None:
    try:
        index_name = "document_chunks"
        schema_path = Path(__file__).resolve().parent.parent / "open_search_schema.json"
        with open(schema_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not opensearch_client.indices.exists(index=index_name):
            opensearch_client.indices.create(index=index_name, body=data)
            logger.info(f"Created OpenSearch index '{index_name}'")
    except Exception as e:
        logger.warning(f"Warning: Could not ensure OpenSearch schema: {e}")

@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        _ensure_schema()
        _ensure_opensearch_schema()
    except Exception as e:
        logger.info(f"Warning: Could not initialize DB schema on startup: {e}")
    yield

app = FastAPI(
    title="InfoVault API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(tenant_router, prefix="/api/v1")
app.include_router(user_router, prefix="/api/v1/tenants/{tenant_id}")
app.include_router(permission_router, prefix="/api/v1/tenants/{tenant_id}")
app.include_router(auth_router, prefix="/api/v1/tenants/{tenant_id}")
app.include_router(document_router, prefix="/api/v1/tenants/{tenant_id}")
app.include_router(conversation_router, prefix="/api/v1/tenants/{tenant_id}")
app.include_router(chat_router, prefix="/api/v1/tenants/{tenant_id}")


@app.get("/")
def root():
    healthy, database = _database_health()
    payload = {
        "message": "Welcome to InfoVault API",
        "docs": "/docs",
        "health": "healthy" if healthy else "unhealthy",
        "database": database,
    }
    if not healthy:
        return JSONResponse(status_code=503, content=payload)
    return payload


@app.get("/health")
def health():
    healthy, database = _database_health()
    payload = {
        "status": "healthy" if healthy else "unhealthy",
        "database": database,
    }
    if not healthy:
        return JSONResponse(status_code=503, content=payload)
    return payload
