from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut
from typing import Optional
from models import LocationInfo
from utils.location_validator import parse_location
from utils.logger import get_logger

logger = get_logger("geocoding")

_geocoder = Nominatim(user_agent="truleads-real-estate/1.0", timeout=10)


def validate_and_geocode(location_str: str) -> Optional[LocationInfo]:
    """
    Validate and geocode a US location string.
    First tries the static lookup, then falls back to GeoPy.
    """
    # Try static lookup first
    info = parse_location(location_str)
    if info and info.latitude != 0.0:
        return info

    # Fall back to GeoPy for unknown cities or zip codes
    try:
        result = _geocoder.geocode(
            f"{location_str}, United States",
            addressdetails=True,
            exactly_one=True,
        )
        if not result:
            logger.warning(f"GeoPy could not geocode: {location_str}")
            return None

        address = result.raw.get("address", {})
        country_code = address.get("country_code", "")
        if country_code != "us":
            logger.warning(f"Location is not in US: {location_str} -> {country_code}")
            return None

        city = (
            address.get("city")
            or address.get("town")
            or address.get("village")
            or address.get("county", "")
        )
        state = address.get("state", "")
        state_abbr = _get_state_abbr(state)
        postcode = address.get("postcode")

        # Try to find craigslist subdomain
        from utils.location_validator import CRAIGSLIST_SUBDOMAINS
        cl_subdomain = CRAIGSLIST_SUBDOMAINS.get(
            (city.lower(), state_abbr)
        )

        return LocationInfo(
            city=city,
            state=state,
            state_abbr=state_abbr or "",
            zip_code=postcode,
            latitude=result.latitude,
            longitude=result.longitude,
            craigslist_subdomain=cl_subdomain,
        )

    except GeocoderTimedOut:
        logger.error(f"Geocoding timed out for: {location_str}")
        return None
    except Exception as e:
        logger.error(f"Geocoding error for {location_str}: {e}")
        return None


def _get_state_abbr(state_name: str) -> Optional[str]:
    """Convert full state name to abbreviation."""
    from utils.location_validator import STATE_NAME_TO_ABBR
    if len(state_name) == 2:
        return state_name.upper()
    return STATE_NAME_TO_ABBR.get(state_name.lower())
