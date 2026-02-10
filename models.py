from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum
from datetime import datetime
import uuid


class LeadType(str, Enum):
    BUYER = "buyer"
    SELLER = "seller"


class IntentSignal(str, Enum):
    FSBO = "fsbo"
    PRE_FORECLOSURE = "pre_foreclosure"
    EXPIRED_LISTING = "expired_listing"
    PRICE_REDUCED = "price_reduced"
    MOTIVATED_SELLER = "motivated_seller"
    RELOCATING = "relocating"
    FIRST_TIME_BUYER = "first_time_buyer"
    INVESTOR = "investor"
    DOWNSIZING = "downsizing"
    UPGRADING = "upgrading"
    GENERAL = "general"


class PropertyType(str, Enum):
    SINGLE_FAMILY = "single_family"
    CONDO = "condo"
    TOWNHOUSE = "townhouse"
    MULTI_FAMILY = "multi_family"
    LAND = "land"
    COMMERCIAL = "commercial"
    UNKNOWN = "unknown"


class DataSourceType(str, Enum):
    CRAIGSLIST = "craigslist"
    GOOGLE_PLACES = "google_places"
    RAPIDAPI_REALTOR = "rapidapi_realtor"
    FSBO = "fsbo"
    PUBLIC_RECORDS = "public_records"


class UrgencyLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


# --- Core Lead Model ---

class RealEstateLead(BaseModel):
    lead_id: str = Field(default_factory=lambda: str(uuid.uuid4())[:12])
    lead_type: LeadType
    name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    property_address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    property_type: PropertyType = PropertyType.UNKNOWN
    listing_price: Optional[float] = None
    estimated_value: Optional[float] = None
    intent_signal: IntentSignal = IntentSignal.GENERAL
    urgency: UrgencyLevel = UrgencyLevel.MEDIUM
    urgency_score: int = Field(default=50, ge=0, le=100)
    quality_score: int = Field(default=50, ge=0, le=100)
    timeline: Optional[str] = None
    source: DataSourceType
    source_url: Optional[str] = None
    description: Optional[str] = None
    date_found: datetime = Field(default_factory=datetime.utcnow)
    ai_summary: Optional[str] = None
    raw_listing_text: Optional[str] = None
    job_id: Optional[str] = None


# --- Search Request / Response ---

class SearchRequest(BaseModel):
    lead_type: LeadType
    location: str = Field(..., description="US city/state or zip code, e.g. 'Austin, TX' or '78701'")
    radius_miles: int = Field(default=25, ge=5, le=100)
    quantity: int = Field(default=30, ge=10, le=1000)
    sources: List[DataSourceType] = Field(
        default=[DataSourceType.CRAIGSLIST, DataSourceType.GOOGLE_PLACES]
    )


class SearchJob(BaseModel):
    job_id: str = Field(default_factory=lambda: str(uuid.uuid4())[:12])
    status: JobStatus = JobStatus.PENDING
    request: SearchRequest
    leads_found: int = 0
    total_expected: int = 0
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    error: Optional[str] = None


class SearchResponse(BaseModel):
    job_id: str
    status: str
    leads_found: int
    leads: List[RealEstateLead] = []
    message: Optional[str] = None


class LocationInfo(BaseModel):
    city: str
    state: str
    state_abbr: str
    zip_code: Optional[str] = None
    latitude: float
    longitude: float
    craigslist_subdomain: Optional[str] = None
