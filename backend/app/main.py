"""
Multilingual Invoice Intelligence — FastAPI application entry point.

Stage 1: Foundation
- Health check endpoint
- Bill CRUD endpoints
- Database initialization on startup
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import create_tables
from .config import settings
from .routers import health, bills, upload, ocr


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle application startup and shutdown events."""
    # Startup: create tables if they don't exist
    create_tables()
    yield
    # Shutdown: nothing to clean up yet


app = FastAPI(
    title="Invoice Intelligence API",
    description="Multilingual GST invoice extraction for small shops. Supports English, Hindi and Marathi.",
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS for Vite dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(bills.router)
app.include_router(upload.router)
app.include_router(ocr.router)


@app.get("/", include_in_schema=False)
def root():
    """Root endpoint returning API info."""
    return {"message": "Invoice Intelligence API", "docs": "/docs"}