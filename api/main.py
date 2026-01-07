import os
import sys
from pathlib import Path
from contextlib import asynccontextmanager

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.absolute()))

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
import uvicorn

from api.routes import router, health_router, query_router, documents_router, search_router
from api.dependencies import rag_singleton


# ============== Lifespan Management ==============

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application lifecycle.
    Initialize resources on startup, cleanup on shutdown.
    """
    # Startup: Initialize RAG system in background
    print("🚀 Starting MPower API...")
    print("   Loading RAG components (this may take a moment)...")
    
    try:
        rag_singleton.initialize()
        print("✓ RAG system ready!")
    except Exception as e:
        print(f"⚠️ RAG initialization failed: {e}")
        print("   System will initialize on first request.")
    
    yield
    
    # Shutdown: Cleanup resources
    print("🛑 Shutting down MPower API...")


# ============== FastAPI App ==============

app = FastAPI(
    title="MPower API",
    description="Intelligent Document Q&A System for Telecom Handover Reports",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)


# ============== Middleware ==============

# CORS - configure for domain in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)

# GZip compression for responses > 500 bytes
app.add_middleware(GZipMiddleware, minimum_size=500)


# ============== Error Handlers ==============

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for unhandled errors"""
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "detail": str(exc) if os.getenv("DEBUG") else "An unexpected error occurred",
            "status_code": 500
        }
    )


# ============== Include Routers ==============

app.include_router(health_router)
app.include_router(query_router)
app.include_router(documents_router)
app.include_router(search_router)


# ============== Root Endpoint ==============

@app.get("/")
async def root():
    """API root - basic info"""
    return {
        "name": "MPower API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs"
    }


# ============== Run Server ==============

if __name__ == "__main__":
    # Optimized uvicorn settings for limited hardware
    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=8000,
        workers=1,  # Single worker to limit memory
        loop="uvloop",  # Faster event loop (if available)
        limit_concurrency=10,  # Limit concurrent connections
        limit_max_requests=1000,  # Restart worker after N requests (memory leak prevention)
        timeout_keep_alive=30,  # Close idle connections
        access_log=False,  # Disable for performance (enable in debug)
    )
