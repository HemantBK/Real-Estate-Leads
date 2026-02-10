import hashlib
from typing import Dict, Any, Optional
from datetime import datetime
from models import RealEstateLead, LeadType, DataSourceType, PropertyType
from utils.helpers import extract_phone, extract_email, clean_price
from utils.logger import get_logger

logger = get_logger("normalizer")

SOURCE_MAP = {
    "craigslist": DataSourceType.CRAIGSLIST,
    "google_places": DataSourceType.GOOGLE_PLACES,
    "rapidapi_realtor": DataSourceType.RAPIDAPI_REALTOR,
    "fsbo": DataSourceType.FSBO,
    "public_records": DataSourceType.PUBLIC_RECORDS,
}


def generate_lead_id(source: str, url: str, title: str) -> str:
    """Generate a deterministic lead ID from source + url + title."""
    raw = f"{source}:{url}:{title}"
    return hashlib.md5(raw.encode()).hexdigest()[:12]


def detect_property_type(text: str) -> PropertyType:
    """Detect property type from listing text."""
    text_lower = (text or "").lower()
    if any(w in text_lower for w in ["condo", "condominium"]):
        return PropertyType.CONDO
    if any(w in text_lower for w in ["townhouse", "townhome", "town home"]):
        return PropertyType.TOWNHOUSE
    if any(w in text_lower for w in ["multi-family", "multifamily", "duplex", "triplex", "fourplex"]):
        return PropertyType.MULTI_FAMILY
    if any(w in text_lower for w in ["land", "lot", "acre", "vacant"]):
        return PropertyType.LAND
    if any(w in text_lower for w in ["commercial", "office", "retail", "warehouse"]):
        return PropertyType.COMMERCIAL
    if any(w in text_lower for w in ["house", "home", "single family", "sfh", "bedroom", "bath"]):
        return PropertyType.SINGLE_FAMILY
    return PropertyType.UNKNOWN


def normalize_listing(raw: Dict[str, Any], job_id: Optional[str] = None) -> RealEstateLead:
    """Convert a raw listing dict from any connector into a RealEstateLead."""
    source_str = raw.get("source", "craigslist")
    title = raw.get("title", "")
    url = raw.get("url", "")
    description = raw.get("description", title)
    location_str = raw.get("location", "")
    lead_type_str = raw.get("lead_type", "seller")

    # Parse city/state from location
    city, state, zip_code = _parse_location_parts(location_str)

    # Extract contact info from description text
    phone = raw.get("phone") or extract_phone(description)
    email = raw.get("email") or extract_email(description)

    # Extract name (from Google Places it's the business name)
    name = raw.get("name") or title

    # Parse price
    price = clean_price(raw.get("price", ""))

    # Detect property type
    full_text = f"{title} {description}"
    property_type = detect_property_type(full_text)

    return RealEstateLead(
        lead_id=generate_lead_id(source_str, url or title, title),
        lead_type=LeadType(lead_type_str),
        name=name,
        phone=phone,
        email=email,
        property_address=location_str or None,
        city=city,
        state=state,
        zip_code=zip_code,
        property_type=property_type,
        listing_price=price,
        source=SOURCE_MAP.get(source_str, DataSourceType.CRAIGSLIST),
        source_url=url or None,
        description=description,
        raw_listing_text=full_text[:2000],
        date_found=datetime.utcnow(),
        job_id=job_id,
    )


def _parse_location_parts(location: str) -> tuple:
    """Parse location string into (city, state, zip).

    Handles formats like:
    - "Austin, TX"
    - "Austin, TX 78701"
    - "1308 Cedar Ave, Austin, TX 78702, USA"
    """
    if not location:
        return (None, None, None)

    import re
    from utils.location_validator import US_STATES

    parts = [p.strip() for p in location.split(",")]
    city = None
    state = None
    zip_code = None

    # Look for "STATE ZIP" pattern like "TX 78702" in any part
    for i, part in enumerate(parts):
        tokens = part.strip().split()
        for j, token in enumerate(tokens):
            upper = token.upper().rstrip(".")
            if upper in US_STATES:
                state = upper
                # City is the part before the state part
                if i > 0:
                    city = parts[i - 1].strip()
                # Zip is the token after the state abbr
                if j + 1 < len(tokens):
                    candidate = tokens[j + 1]
                    if re.match(r'^\d{5}', candidate):
                        zip_code = candidate[:5]
                break
        if state:
            break

    # Fallback: first part as city
    if not city and parts:
        city = parts[0]

    return (city, state, zip_code)
