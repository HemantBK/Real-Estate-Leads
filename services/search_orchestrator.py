import asyncio
from datetime import datetime
from typing import Dict, List, Optional
from models import (
    SearchRequest, SearchJob, SearchResponse, RealEstateLead,
    DataSourceType, JobStatus, LocationInfo,
)
from connectors.craigslist_connector import CraigslistConnector
from connectors.google_places_connector import GooglePlacesConnector
from services.normalizer import normalize_listing
from services.ai_enrichment import ai_service
from services.geocoding import validate_and_geocode
from database import db_manager
from utils.logger import get_logger

logger = get_logger("orchestrator")

# In-memory job store (sufficient for MVP, move to Firestore for production)
_active_jobs: Dict[str, SearchJob] = {}
_job_leads: Dict[str, List[RealEstateLead]] = {}


def get_job(job_id: str) -> Optional[SearchJob]:
    return _active_jobs.get(job_id)


def get_job_leads(job_id: str) -> List[RealEstateLead]:
    return _job_leads.get(job_id, [])


class SearchOrchestrator:
    def __init__(self):
        self.connectors = {
            DataSourceType.CRAIGSLIST: CraigslistConnector(),
            DataSourceType.GOOGLE_PLACES: GooglePlacesConnector(),
        }

    async def execute_search(self, request: SearchRequest) -> SearchResponse:
        """
        Execute a full search:
        1. Validate location
        2. Fetch from connectors
        3. Normalize
        4. AI enrich
        5. Sort, trim, store
        """
        # Create job
        job = SearchJob(request=request, status=JobStatus.RUNNING)
        job.total_expected = request.quantity
        _active_jobs[job.job_id] = job
        _job_leads[job.job_id] = []

        try:
            # 1. Validate location
            location_info = validate_and_geocode(request.location)
            if not location_info:
                job.status = JobStatus.FAILED
                job.error = f"Could not validate US location: {request.location}"
                job.completed_at = datetime.utcnow()
                return SearchResponse(
                    job_id=job.job_id,
                    status=job.status.value,
                    leads_found=0,
                    message=job.error,
                )

            logger.info(
                f"Search started: {request.lead_type.value} leads in "
                f"{location_info.city}, {location_info.state_abbr} "
                f"(radius: {request.radius_miles}mi, qty: {request.quantity})"
            )

            # 2. Fetch from each requested source
            all_raw: list = []
            per_source = max(request.quantity // len(request.sources), 10)

            for source_type in request.sources:
                connector = self.connectors.get(source_type)
                if not connector:
                    logger.warning(f"No connector for {source_type}")
                    continue

                try:
                    raw_listings = await connector.fetch_listings(
                        city=location_info.city,
                        state=location_info.state_abbr,
                        lead_type=request.lead_type.value,
                        max_results=per_source,
                        radius_miles=request.radius_miles,
                    )
                    all_raw.extend(raw_listings)
                    logger.info(
                        f"{source_type.value}: fetched {len(raw_listings)} raw listings"
                    )
                except Exception as e:
                    logger.error(f"Connector {source_type.value} failed: {e}")

            if not all_raw:
                job.status = JobStatus.COMPLETED
                job.leads_found = 0
                job.completed_at = datetime.utcnow()
                return SearchResponse(
                    job_id=job.job_id,
                    status=job.status.value,
                    leads_found=0,
                    message="No listings found from any source. Try a different location or broader radius.",
                )

            # 3. Normalize all raw listings
            normalized: List[RealEstateLead] = []
            for raw in all_raw:
                try:
                    lead = normalize_listing(raw, job_id=job.job_id)
                    normalized.append(lead)
                except Exception as e:
                    logger.debug(f"Normalization error: {e}")

            logger.info(f"Normalized {len(normalized)} leads from {len(all_raw)} raw listings")

            # 4. AI enrichment
            enriched = ai_service.enrich_leads_batch(normalized)

            # 5. Sort by quality score descending, then trim
            enriched.sort(key=lambda l: l.quality_score, reverse=True)
            final_leads = enriched[:request.quantity]

            # 6. Store in Firestore
            try:
                db_manager.save_leads_batch(final_leads)
            except Exception as e:
                logger.error(f"Firestore save error: {e}")

            # 7. Update job
            job.status = JobStatus.COMPLETED
            job.leads_found = len(final_leads)
            job.completed_at = datetime.utcnow()
            _job_leads[job.job_id] = final_leads

            # Also save job to Firestore
            try:
                db_manager.save_search_job(job)
            except Exception as e:
                logger.error(f"Failed to save job to Firestore: {e}")

            message = None
            if len(final_leads) < request.quantity:
                message = (
                    f"Found {len(final_leads)} leads (requested {request.quantity}). "
                    f"Not enough listings available from current sources in this area."
                )

            return SearchResponse(
                job_id=job.job_id,
                status=job.status.value,
                leads_found=len(final_leads),
                leads=final_leads,
                message=message,
            )

        except Exception as e:
            logger.error(f"Search failed: {e}")
            job.status = JobStatus.FAILED
            job.error = str(e)
            job.completed_at = datetime.utcnow()
            return SearchResponse(
                job_id=job.job_id,
                status=job.status.value,
                leads_found=0,
                message=f"Search failed: {str(e)}",
            )


# Singleton
orchestrator = SearchOrchestrator()
