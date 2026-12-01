import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from backend.app.db import init_db
from backend.app.api.scans import router as scans_router
from backend.app.api.findings import router as findings_router
from backend.app.api.exports import router as exports_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Personal Data Exposure Scanner (PDES) API",
    description="Deterministic Pattern Matching and NER-Based PII Exposure Detection REST API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Enable CORS for React frontend (Phase 5, Section 4.1)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["System"])
def health_check():
    """Healthcheck endpoint for orchestrator and container probes."""
    return {"status": "ok", "service": "pdes-backend", "version": "1.0.0"}


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Centralized exception handler to guarantee JSON responses (Section 4.2)."""
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error occurred", "error": str(exc)}
    )


# Register API routers with /api prefix
app.include_router(scans_router, prefix="/api")
app.include_router(findings_router, prefix="/api")
app.include_router(exports_router, prefix="/api")


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=port, reload=True)
