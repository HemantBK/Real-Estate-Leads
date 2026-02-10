from fastapi import APIRouter, BackgroundTasks, HTTPException
from models import SearchRequest, SearchResponse, JobStatus
from services.search_orchestrator import orchestrator, get_job, get_job_leads
from utils.logger import get_logger

logger = get_logger("router.search")

router = APIRouter()


@router.post("/start", response_model=SearchResponse)
async def start_search(request: SearchRequest, background_tasks: BackgroundTasks):
    """
    Start a new lead search.
    For requests <= 50 leads, runs synchronously and returns results.
    For larger requests, starts a background job and returns job_id for polling.
    """
    logger.info(
        f"Search request: {request.lead_type.value} in {request.location} "
        f"(radius={request.radius_miles}mi, qty={request.quantity})"
    )

    if request.quantity <= 50:
        # Run synchronously
        result = await orchestrator.execute_search(request)
        return result
    else:
        # Run in background
        from models import SearchJob
        job = SearchJob(request=request, status=JobStatus.PENDING)
        from services.search_orchestrator import _active_jobs
        _active_jobs[job.job_id] = job

        background_tasks.add_task(_run_background_search, request, job.job_id)

        return SearchResponse(
            job_id=job.job_id,
            status="running",
            leads_found=0,
            message=f"Search started in background. Poll GET /api/v1/search/{job.job_id} for status.",
        )


async def _run_background_search(request: SearchRequest, job_id: str):
    """Background task for large searches."""
    try:
        await orchestrator.execute_search(request)
    except Exception as e:
        logger.error(f"Background search {job_id} failed: {e}")


@router.get("/{job_id}", response_model=SearchResponse)
async def get_search_status(job_id: str):
    """Get the status and results of a search job."""
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    leads = get_job_leads(job_id) if job.status == JobStatus.COMPLETED else []

    return SearchResponse(
        job_id=job.job_id,
        status=job.status.value,
        leads_found=job.leads_found,
        leads=leads,
        message=job.error if job.status == JobStatus.FAILED else None,
    )
