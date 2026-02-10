from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
import io
from services.search_orchestrator import get_job_leads
from services.export_service import leads_to_csv_bytes
from database import db_manager
from utils.logger import get_logger

logger = get_logger("router.export")

router = APIRouter()


@router.get("/csv")
async def export_csv(
    job_id: str = Query(..., description="Search job ID to export"),
):
    """Export leads as CSV file download."""
    # Try in-memory first
    leads = get_job_leads(job_id)
    if leads:
        lead_dicts = [lead.model_dump() for lead in leads]
    else:
        # Fall back to Firestore
        lead_dicts = db_manager.get_leads_by_job(job_id)

    if not lead_dicts:
        raise HTTPException(
            status_code=404,
            detail=f"No leads found for job {job_id}"
        )

    csv_bytes = leads_to_csv_bytes(lead_dicts)
    filename = f"truleads_real_estate_{job_id}.csv"

    return StreamingResponse(
        io.BytesIO(csv_bytes),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
