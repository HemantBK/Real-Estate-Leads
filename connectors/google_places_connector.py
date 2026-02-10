import httpx
from typing import List, Dict, Any
from connectors.base_connector import BaseConnector
from config import settings


class GooglePlacesConnector(BaseConnector):
    """Uses Google Places API to find real estate agents and property listings."""

    TEXT_SEARCH_URL = "https://maps.googleapis.com/maps/api/place/textsearch/json"
    DETAIL_URL = "https://maps.googleapis.com/maps/api/place/details/json"

    def __init__(self):
        super().__init__("google_places", min_interval=0.5)

    async def fetch_listings(
        self,
        city: str,
        state: str,
        lead_type: str,
        max_results: int,
        radius_miles: int = 25,
        **kwargs,
    ) -> List[Dict[str, Any]]:
        """Find real estate agents/listings via Google Places Text Search."""
        # Build search queries based on lead type
        if lead_type == "seller":
            queries = [
                f"homes for sale by owner in {city} {state}",
                f"real estate agent selling homes in {city} {state}",
                f"property for sale in {city} {state}",
            ]
        else:
            queries = [
                f"real estate buyer agent in {city} {state}",
                f"real estate agent in {city} {state}",
                f"property buyer agent {city} {state}",
            ]

        radius_meters = int(radius_miles * 1609.34)
        listings = []

        async with httpx.AsyncClient(timeout=30.0) as client:
            for query in queries:
                if len(listings) >= max_results:
                    break

                await self.rate_limiter.wait()
                page_results = await self._text_search(
                    client, query, radius_meters
                )
                listings.extend(page_results)
                self.logger.info(
                    f"Google Places: '{query}' returned {len(page_results)} results"
                )

            # Fetch details for each place to get phone numbers
            enriched = []
            for place in listings[:max_results]:
                if place.get("place_id"):
                    await self.rate_limiter.wait()
                    detail = await self._get_place_details(
                        client, place["place_id"], place, lead_type
                    )
                    enriched.append(detail)
                else:
                    enriched.append(place)

        return enriched[:max_results]

    async def _text_search(
        self, client: httpx.AsyncClient, query: str, radius_meters: int
    ) -> List[Dict[str, Any]]:
        """Perform a Google Places text search."""
        params = {
            "query": query,
            "radius": min(radius_meters, 50000),
            "key": settings.google_api_key,
            "type": "real_estate_agency",
        }

        try:
            response = await client.get(self.TEXT_SEARCH_URL, params=params)
            data = response.json()

            if data.get("status") != "OK":
                self.logger.warning(
                    f"Places API status: {data.get('status')} - {data.get('error_message', '')}"
                )
                return []

            results = []
            for place in data.get("results", []):
                results.append({
                    "title": place.get("name", ""),
                    "description": place.get("name", ""),
                    "price": None,
                    "location": place.get("formatted_address", ""),
                    "url": None,
                    "source": "google_places",
                    "place_id": place.get("place_id"),
                    "rating": place.get("rating"),
                    "user_ratings_total": place.get("user_ratings_total"),
                    "business_status": place.get("business_status"),
                })

            return results

        except Exception as e:
            self.logger.error(f"Google Places search error: {e}")
            return []

    async def _get_place_details(
        self,
        client: httpx.AsyncClient,
        place_id: str,
        base_data: Dict[str, Any],
        lead_type: str,
    ) -> Dict[str, Any]:
        """Get detailed info (phone, website) for a place."""
        params = {
            "place_id": place_id,
            "fields": "name,formatted_phone_number,formatted_address,website,url,opening_hours,reviews",
            "key": settings.google_api_key,
        }

        try:
            response = await client.get(self.DETAIL_URL, params=params)
            data = response.json()

            if data.get("status") == "OK":
                result = data.get("result", {})
                base_data["phone"] = result.get("formatted_phone_number")
                base_data["website"] = result.get("website")
                base_data["url"] = result.get("url")
                base_data["location"] = result.get(
                    "formatted_address", base_data.get("location", "")
                )
                base_data["lead_type"] = lead_type

                # Use first review as additional description if available
                reviews = result.get("reviews", [])
                if reviews:
                    base_data["description"] = (
                        f"{base_data['title']} - "
                        f"{reviews[0].get('text', '')[:200]}"
                    )

        except Exception as e:
            self.logger.debug(f"Place details error for {place_id}: {e}")

        return base_data
