# made by murari ambati
"""ScreenRoute — FastAPI Application Entry Point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.v1.router import api_router
from backend.app.config import settings
from backend.app.core.middleware import RequestLoggingMiddleware
from backend.app.websocket.simulation_stream import router as ws_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown events."""
    # Startup
    yield
    # Shutdown


app = FastAPI(
    title="ScreenRoute",
    description=(
        "Open Personalized Breast Cancer Screening Policy Simulator. "
        "Compares screening routes across benefit-harm frontiers using "
        "public data, longitudinal screening state, and access context."
    ),
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom middleware
app.add_middleware(RequestLoggingMiddleware)

# API routes
app.include_router(api_router, prefix="/api/v1")

# WebSocket routes
app.include_router(ws_router, prefix="/ws")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "screenroute"}
