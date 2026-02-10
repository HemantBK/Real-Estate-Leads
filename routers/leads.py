from fastapi import APIRouter, HTTPException, Query
from typing import List, Dict, Any, Optional
from services.search_orchestrator import get_job_leads
from database import db_manager
from utils.logger import get_logger

logger = get_logger("router.leads")

router = APIRouter()


@router.get("")
async def get_leads(
    job_id: Optional[str] = Query(None, description="Filter by search job ID"),
    limit: int = Query(100, ge=1, le=1000),
) -> Dict[str, Any]:
    """Get leads, optionally filtered by job_id."""
    if job_id:
        # First try in-memory
        leads = get_job_leads(job_id)
        if leads:
            lead_dicts = [lead.model_dump() for lead in leads[:limit]]
            return {"count": len(lead_dicts), "leads": lead_dicts}

        # Fall back to Firestore
        leads_data = db_manager.get_leads_by_job(job_id, limit=limit)
        return {"count": len(leads_data), "leads": leads_data}

    return {"count": 0, "leads": [], "message": "Provide a job_id parameter"}


@router.get("/{lead_id}")
async def get_lead(lead_id: str) -> Dict[str, Any]:
    """Get a single lead by ID."""
    lead = db_manager.get_lead_by_id(lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail=f"Lead {lead_id} not found")
    return lead
