import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(__file__))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from routers import search, leads, export, location
from utils.logger import get_logger

logger = get_logger("main")

app = FastAPI(
    title="TruLeads Real Estate Lead Generator",
    description="AI-powered real estate buyer/seller lead generation from public US data sources",
    version="1.0.0",
)

# CORS - allow all origins for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Routers
app.include_router(search.router, prefix="/api/v1/search", tags=["Search"])
app.include_router(leads.router, prefix="/api/v1/leads", tags=["Leads"])
app.include_router(export.router, prefix="/api/v1/export", tags=["Export"])
app.include_router(location.router, prefix="/api/v1/location", tags=["Location"])


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "TruLeads Real Estate"}


# Serve frontend static files (must be last - catches all remaining routes)
static_dir = os.path.join(os.path.dirname(__file__), "static")
app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

logger.info("TruLeads Real Estate API initialized")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)
