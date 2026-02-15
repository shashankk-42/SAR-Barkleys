"""
SAR Narrative Generator - FastAPI Application

Main entry point for the backend API server.

Architecture:
  ┌─────────────┐     ┌──────────────┐     ┌───────────────┐
  │  Streamlit   │────▶│   FastAPI     │────▶│  PostgreSQL   │
  │  Frontend    │     │   Backend     │     │  / SQLite     │
  └─────────────┘     └──────┬───────┘     └───────────────┘
                             │
                    ┌────────┼────────┐
                    ▼        ▼        ▼
              ┌─────────┐ ┌──────┐ ┌────────┐
              │ LLM     │ │ChromaDB│ │ Audit  │
              │ (Ollama/ │ │ (RAG)  │ │ Trail  │
              │ OpenAI)  │ │        │ │        │
              └─────────┘ └──────┘ └────────┘
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from config.settings import get_settings
from database.connection import init_db
from database.seed_data import seed_database
from rag.vector_store import get_vector_store
from api.middleware.domain_isolation import DomainIsolationMiddleware
from api.routes import auth_routes, sar_routes, case_routes, audit_routes, alert_routes
from api.routes import sar_routes_v2

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    # ── STARTUP ──
    logger.info(f"Starting {settings.app_name} ({settings.app_env})")

    # Initialize database
    init_db()
    logger.info("Database initialized")

    # Seed sample data (dev only)
    if settings.app_env == "development":
        seed_database()

    # Initialize vector store with default data
    try:
        vs = get_vector_store()
        vs.seed_default_data()
        logger.info("Vector store initialized and seeded")
    except Exception as e:
        logger.warning(f"Vector store init failed (non-fatal): {e}")

    logger.info(f"LLM Provider: {settings.llm_provider}")
    logger.info(f"API running on {settings.api_host}:{settings.api_port}")

    yield

    # ── SHUTDOWN ──
    logger.info("Shutting down SAR Narrative Generator")


# ── Create FastAPI App ──
app = FastAPI(
    title=settings.app_name,
    description=(
        "AI-powered SAR Narrative Generator with complete audit trail. "
        "Generates regulatory-compliant Suspicious Activity Report narratives "
        "from transaction alerts and customer data."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# ── Middleware ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(DomainIsolationMiddleware)

# ── Routes ──
app.include_router(auth_routes.router)
app.include_router(sar_routes.router)
app.include_router(case_routes.router)
app.include_router(audit_routes.router)
app.include_router(alert_routes.router)

# v2 Multi-Agent routes
if settings.enable_multi_agent:
    app.include_router(sar_routes_v2.router)
    logger.info("Multi-agent v2 routes enabled")


@app.get("/api/health")
def health_check():
    """Health check endpoint for load balancers and monitoring."""
    return {
        "status": "healthy",
        "service": settings.app_name,
        "environment": settings.app_env,
        "llm_provider": settings.llm_provider,
    }


@app.get("/api/config")
def get_app_config():
    """Public configuration (no secrets)."""
    return {
        "app_name": settings.app_name,
        "app_env": settings.app_env,
        "llm_provider": settings.llm_provider,
        "embedding_provider": settings.embedding_provider,
        "multi_agent_enabled": settings.enable_multi_agent,
        "g1_filing_threshold": settings.g1_filing_threshold,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=(settings.app_env == "development"),
        log_level=settings.log_level.lower(),
    )
