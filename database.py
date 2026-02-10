import firebase_admin
from firebase_admin import credentials, firestore
from typing import List, Optional, Dict, Any
from datetime import datetime
from config import settings
from models import RealEstateLead, SearchJob
from utils.logger import get_logger
import json

logger = get_logger("database")

LEADS_COLLECTION = "real_estate_leads"
JOBS_COLLECTION = "real_estate_search_jobs"


class DatabaseManager:
    def __init__(self):
        self.db = None
        self._initialize_firestore()

    def _initialize_firestore(self):
        """Initialize Firestore connection."""
        try:
            if not firebase_admin._apps:
                cred = credentials.Certificate(settings.firebase_credential_path)
                firebase_admin.initialize_app(cred)
            self.db = firestore.client()
            logger.info("Firestore initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Firestore: {e}")
            self.db = None

    def save_lead(self, lead: RealEstateLead) -> str:
        """Save a lead to Firestore."""
        if not self.db:
            logger.warning("Firestore not available, skipping save")
            return lead.lead_id
        doc_ref = self.db.collection(LEADS_COLLECTION).document(lead.lead_id)
        data = json.loads(lead.model_dump_json())
        doc_ref.set(data)
        return lead.lead_id

    def save_leads_batch(self, leads: List[RealEstateLead]) -> int:
        """Save multiple leads in a batch."""
        if not self.db:
            return 0
        batch = self.db.batch()
        count = 0
        for lead in leads:
            doc_ref = self.db.collection(LEADS_COLLECTION).document(lead.lead_id)
            data = json.loads(lead.model_dump_json())
            batch.set(doc_ref, data)
            count += 1
            # Firestore batch limit is 500
            if count % 450 == 0:
                batch.commit()
                batch = self.db.batch()
        if count % 450 != 0:
            batch.commit()
        logger.info(f"Saved {count} leads to Firestore")
        return count

    def save_search_job(self, job: SearchJob) -> str:
        """Save a search job record."""
        if not self.db:
            return job.job_id
        doc_ref = self.db.collection(JOBS_COLLECTION).document(job.job_id)
        data = json.loads(job.model_dump_json())
        doc_ref.set(data)
        return job.job_id

    def update_search_job(self, job_id: str, updates: Dict[str, Any]):
        """Update fields of a search job."""
        if not self.db:
            return
        doc_ref = self.db.collection(JOBS_COLLECTION).document(job_id)
        doc_ref.update(updates)

    def get_leads_by_job(self, job_id: str, limit: int = 1000) -> List[Dict[str, Any]]:
        """Get all leads for a given search job."""
        if not self.db:
            return []
        query = (
            self.db.collection(LEADS_COLLECTION)
            .where("job_id", "==", job_id)
            .limit(limit)
        )
        results = query.stream()
        return [doc.to_dict() for doc in results]

    def get_lead_by_id(self, lead_id: str) -> Optional[Dict[str, Any]]:
        """Get a single lead by ID."""
        if not self.db:
            return None
        doc = self.db.collection(LEADS_COLLECTION).document(lead_id).get()
        return doc.to_dict() if doc.exists else None

    def get_search_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get a search job by ID."""
        if not self.db:
            return None
        doc = self.db.collection(JOBS_COLLECTION).document(job_id).get()
        return doc.to_dict() if doc.exists else None


# Singleton
db_manager = DatabaseManager()
