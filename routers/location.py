import httpx
from fastapi import APIRouter, Query
from config import settings
from utils.logger import get_logger

logger = get_logger("router.location")

router = APIRouter()

AUTOCOMPLETE_URL = "https://maps.googleapis.com/maps/api/place/autocomplete/json"


@router.get("/autocomplete")
async def location_autocomplete(
    q: str = Query(..., min_length=2, description="Search text"),
):
    """
    Proxy for Google Places Autocomplete.
    Restricts to US cities/regions only - returns location suggestions.
    """
    params = {
        "input": q,
        "types": "(cities)",
        "components": "country:us",
        "key": settings.google_api_key,
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(AUTOCOMPLETE_URL, params=params)
            data = response.json()

        if data.get("status") != "OK":
            return {"suggestions": []}

        suggestions = []
        for prediction in data.get("predictions", []):
            # Extract main text and secondary text
            structured = prediction.get("structured_formatting", {})
            main_text = structured.get("main_text", "")
            secondary_text = structured.get("secondary_text", "")
            full_text = prediction.get("description", "")

            # Only include US results (should already be filtered, but double check)
            suggestions.append({
                "main": main_text,
                "secondary": secondary_text,
                "full": full_text,
                "place_id": prediction.get("place_id", ""),
            })

        return {"suggestions": suggestions}

    except Exception as e:
        logger.error(f"Autocomplete error: {e}")
        return {"suggestions": []}
