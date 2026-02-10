import re
from typing import Optional
from models import LocationInfo
from utils.logger import get_logger

logger = get_logger("location_validator")

US_STATES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas",
    "CA": "California", "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware",
    "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho",
    "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
    "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland",
    "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi",
    "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
    "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
    "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma",
    "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina",
    "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas", "UT": "Utah",
    "VT": "Vermont", "VA": "Virginia", "WA": "Washington", "WV": "West Virginia",
    "WI": "Wisconsin", "WY": "Wyoming", "DC": "District of Columbia"
}

STATE_NAME_TO_ABBR = {v.lower(): k for k, v in US_STATES.items()}

# Craigslist subdomain mapping for major US metros
CRAIGSLIST_SUBDOMAINS = {
    ("atlanta", "GA"): "atlanta",
    ("austin", "TX"): "austin",
    ("baltimore", "MD"): "baltimore",
    ("boston", "MA"): "boston",
    ("charlotte", "NC"): "charlotte",
    ("chicago", "IL"): "chicago",
    ("cincinnati", "OH"): "cincinnati",
    ("cleveland", "OH"): "cleveland",
    ("columbus", "OH"): "columbus",
    ("dallas", "TX"): "dallas",
    ("denver", "CO"): "denver",
    ("detroit", "MI"): "detroit",
    ("el paso", "TX"): "elpaso",
    ("fort worth", "TX"): "fortworth",
    ("houston", "TX"): "houston",
    ("indianapolis", "IN"): "indianapolis",
    ("jacksonville", "FL"): "jacksonville",
    ("kansas city", "MO"): "kansascity",
    ("las vegas", "NV"): "lasvegas",
    ("los angeles", "CA"): "losangeles",
    ("louisville", "KY"): "louisville",
    ("memphis", "TN"): "memphis",
    ("miami", "FL"): "miami",
    ("milwaukee", "WI"): "milwaukee",
    ("minneapolis", "MN"): "minneapolis",
    ("nashville", "TN"): "nashville",
    ("new orleans", "LA"): "neworleans",
    ("new york", "NY"): "newyork",
    ("norfolk", "VA"): "norfolk",
    ("oklahoma city", "OK"): "oklahomacity",
    ("omaha", "NE"): "omaha",
    ("orlando", "FL"): "orlando",
    ("philadelphia", "PA"): "philadelphia",
    ("phoenix", "AZ"): "phoenix",
    ("pittsburgh", "PA"): "pittsburgh",
    ("portland", "OR"): "portland",
    ("raleigh", "NC"): "raleigh",
    ("richmond", "VA"): "richmond",
    ("sacramento", "CA"): "sacramento",
    ("salt lake city", "UT"): "saltlakecity",
    ("san antonio", "TX"): "sanantonio",
    ("san diego", "CA"): "sandiego",
    ("san francisco", "CA"): "sfbay",
    ("san jose", "CA"): "sfbay",
    ("seattle", "WA"): "seattle",
    ("st louis", "MO"): "stlouis",
    ("tampa", "FL"): "tampa",
    ("tucson", "AZ"): "tucson",
    ("washington", "DC"): "washingtondc",
    ("virginia beach", "VA"): "norfolk",
    ("albuquerque", "NM"): "albuquerque",
    ("boise", "ID"): "boise",
    ("des moines", "IA"): "desmoines",
    ("hartford", "CT"): "hartford",
    ("honolulu", "HI"): "honolulu",
    ("little rock", "AR"): "littlerock",
    ("reno", "NV"): "reno",
    ("savannah", "GA"): "savannah",
    ("charleston", "SC"): "charleston",
    ("knoxville", "TN"): "knoxville",
    ("birmingham", "AL"): "bham",
    ("buffalo", "NY"): "buffalo",
    ("rochester", "NY"): "rochester",
}

# Approximate lat/lon for major US cities
CITY_COORDS = {
    ("atlanta", "GA"): (33.749, -84.388),
    ("austin", "TX"): (30.267, -97.743),
    ("baltimore", "MD"): (39.290, -76.612),
    ("boston", "MA"): (42.360, -71.058),
    ("charlotte", "NC"): (35.227, -80.843),
    ("chicago", "IL"): (41.878, -87.630),
    ("cincinnati", "OH"): (39.103, -84.512),
    ("cleveland", "OH"): (41.500, -81.694),
    ("columbus", "OH"): (39.961, -82.999),
    ("dallas", "TX"): (32.777, -96.797),
    ("denver", "CO"): (39.739, -104.990),
    ("detroit", "MI"): (42.331, -83.046),
    ("houston", "TX"): (29.760, -95.370),
    ("indianapolis", "IN"): (39.768, -86.158),
    ("jacksonville", "FL"): (30.332, -81.656),
    ("kansas city", "MO"): (39.100, -94.578),
    ("las vegas", "NV"): (36.169, -115.140),
    ("los angeles", "CA"): (34.052, -118.244),
    ("louisville", "KY"): (38.253, -85.759),
    ("memphis", "TN"): (35.150, -90.049),
    ("miami", "FL"): (25.762, -80.192),
    ("milwaukee", "WI"): (43.039, -87.907),
    ("minneapolis", "MN"): (44.978, -93.265),
    ("nashville", "TN"): (36.163, -86.781),
    ("new orleans", "LA"): (29.951, -90.072),
    ("new york", "NY"): (40.713, -74.006),
    ("oklahoma city", "OK"): (35.468, -97.516),
    ("omaha", "NE"): (41.257, -95.995),
    ("orlando", "FL"): (28.538, -81.379),
    ("philadelphia", "PA"): (39.953, -75.164),
    ("phoenix", "AZ"): (33.449, -112.074),
    ("pittsburgh", "PA"): (40.441, -79.996),
    ("portland", "OR"): (45.505, -122.675),
    ("raleigh", "NC"): (35.780, -78.639),
    ("richmond", "VA"): (37.541, -77.436),
    ("sacramento", "CA"): (38.582, -121.494),
    ("salt lake city", "UT"): (40.761, -111.891),
    ("san antonio", "TX"): (29.425, -98.494),
    ("san diego", "CA"): (32.716, -117.161),
    ("san francisco", "CA"): (37.775, -122.419),
    ("seattle", "WA"): (47.606, -122.332),
    ("st louis", "MO"): (38.627, -90.199),
    ("tampa", "FL"): (27.951, -82.457),
    ("tucson", "AZ"): (32.222, -110.975),
    ("washington", "DC"): (38.907, -77.037),
    ("albuquerque", "NM"): (35.084, -106.651),
    ("boise", "ID"): (43.615, -116.202),
    ("des moines", "IA"): (41.586, -93.625),
    ("honolulu", "HI"): (21.307, -157.858),
    ("reno", "NV"): (39.530, -119.814),
    ("charleston", "SC"): (32.776, -79.931),
    ("knoxville", "TN"): (35.961, -83.921),
    ("birmingham", "AL"): (33.521, -86.802),
}


def parse_location(location: str) -> Optional[LocationInfo]:
    """
    Parse a US location string like 'Austin, TX' or 'Austin, Texas' or '78701'.
    Returns LocationInfo or None if invalid.
    """
    location = location.strip()

    # Check if it's a zip code
    zip_match = re.match(r'^(\d{5})(-\d{4})?$', location)
    if zip_match:
        # For zip codes, we'd need a lookup table. For now, return None
        # and let GeoPy handle it in the geocoding service.
        logger.warning(f"Zip code lookup not yet supported: {location}")
        return None

    # Try to parse "City, State" format
    parts = [p.strip() for p in location.split(",")]
    if len(parts) < 2:
        # Try "City State" format
        parts = location.rsplit(" ", 1)

    if len(parts) < 2:
        logger.warning(f"Cannot parse location: {location}")
        return None

    city = parts[0].strip()
    state_input = parts[1].strip().rstrip(".")

    # Resolve state abbreviation
    state_abbr = state_input.upper() if len(state_input) == 2 else None
    if not state_abbr:
        state_abbr = STATE_NAME_TO_ABBR.get(state_input.lower())

    if not state_abbr or state_abbr not in US_STATES:
        logger.warning(f"Invalid US state: {state_input}")
        return None

    city_lower = city.lower()
    state_name = US_STATES[state_abbr]

    # Look up coordinates
    coords = CITY_COORDS.get((city_lower, state_abbr))
    lat = coords[0] if coords else 0.0
    lon = coords[1] if coords else 0.0

    # Look up Craigslist subdomain
    cl_subdomain = CRAIGSLIST_SUBDOMAINS.get((city_lower, state_abbr))

    return LocationInfo(
        city=city.title(),
        state=state_name,
        state_abbr=state_abbr,
        latitude=lat,
        longitude=lon,
        craigslist_subdomain=cl_subdomain,
    )
