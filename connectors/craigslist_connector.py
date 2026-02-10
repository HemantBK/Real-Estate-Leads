import httpx
from bs4 import BeautifulSoup
from typing import List, Dict, Any
from connectors.base_connector import BaseConnector
from utils.location_validator import CRAIGSLIST_SUBDOMAINS


class CraigslistConnector(BaseConnector):
    """Scrapes Craigslist housing sections for real estate leads."""

    BASE_URL = "https://{subdomain}.craigslist.org"

    # Craigslist search paths
    PATHS = {
        "seller": "/search/rea",    # real estate for sale (includes FSBO)
        "buyer": "/search/hsw",     # housing wanted
    }

    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "en-US,en;q=0.9",
    }

    def __init__(self):
        super().__init__("craigslist", min_interval=3.0)

    def _get_subdomain(self, city: str, state: str) -> str | None:
        """Get the Craigslist subdomain for a city/state pair."""
        key = (city.lower(), state.upper())
        return CRAIGSLIST_SUBDOMAINS.get(key)

    async def fetch_listings(
        self,
        city: str,
        state: str,
        lead_type: str,
        max_results: int,
        radius_miles: int = 25,
        **kwargs,
    ) -> List[Dict[str, Any]]:
        """Fetch real estate listings from Craigslist."""
        subdomain = self._get_subdomain(city, state)
        if not subdomain:
            self.logger.warning(
                f"No Craigslist subdomain found for {city}, {state}. "
                f"Trying city name as subdomain."
            )
            subdomain = city.lower().replace(" ", "")

        path = self.PATHS.get(lead_type, self.PATHS["seller"])
        base_url = self.BASE_URL.format(subdomain=subdomain)

        listings = []
        offset = 0
        per_page = 120  # Craigslist shows up to 120 per page

        async with httpx.AsyncClient(
            headers=self.HEADERS, timeout=30.0, follow_redirects=True
        ) as client:
            while len(listings) < max_results:
                await self.rate_limiter.wait()

                params = {"s": offset}
                url = f"{base_url}{path}"
                self.logger.info(f"Fetching: {url} (offset={offset})")

                try:
                    response = await client.get(url, params=params)
                    if response.status_code != 200:
                        self.logger.error(
                            f"HTTP {response.status_code} from {url}"
                        )
                        break

                    page_listings = self._parse_search_results(
                        response.text, base_url, lead_type
                    )

                    if not page_listings:
                        self.logger.info("No more listings found on page")
                        break

                    listings.extend(page_listings)
                    self.logger.info(
                        f"Found {len(page_listings)} listings (total: {len(listings)})"
                    )

                    offset += per_page

                    # If we got fewer than expected, no more pages
                    if len(page_listings) < 20:
                        break

                except httpx.TimeoutException:
                    self.logger.error(f"Timeout fetching {url}")
                    break
                except Exception as e:
                    self.logger.error(f"Error fetching {url}: {e}")
                    break

        # Now fetch detail pages for individual listings to get descriptions
        enriched = []
        for listing in listings[:max_results]:
            if listing.get("url"):
                await self.rate_limiter.wait()
                detail = await self._fetch_detail(client=None, listing=listing)
                enriched.append(detail)
            else:
                enriched.append(listing)

        return enriched[:max_results]

    def _parse_search_results(
        self, html: str, base_url: str, lead_type: str
    ) -> List[Dict[str, Any]]:
        """Parse Craigslist search results page."""
        soup = BeautifulSoup(html, "lxml")
        results = []

        # Craigslist uses different HTML structures over time
        # Try multiple selectors for robustness
        listing_elements = (
            soup.select("li.cl-static-search-result")
            or soup.select("li.result-row")
            or soup.select(".result-info")
        )

        for item in listing_elements:
            try:
                listing = self._parse_single_result(item, base_url, lead_type)
                if listing:
                    results.append(listing)
            except Exception as e:
                self.logger.debug(f"Error parsing listing: {e}")
                continue

        return results

    def _parse_single_result(
        self, item, base_url: str, lead_type: str
    ) -> Dict[str, Any] | None:
        """Parse a single search result element."""
        # Try different element structures
        link = item.select_one("a.titlestring") or item.select_one("a.result-title") or item.select_one("a")
        if not link:
            return None

        title = link.get_text(strip=True)
        href = link.get("href", "")
        if href and not href.startswith("http"):
            href = base_url + href

        # Price
        price_el = item.select_one(".priceinfo") or item.select_one(".result-price")
        price = price_el.get_text(strip=True) if price_el else None

        # Location / neighborhood
        loc_el = item.select_one(".meta") or item.select_one(".result-hood")
        location = loc_el.get_text(strip=True).strip("() ") if loc_el else ""

        return {
            "title": title,
            "description": title,  # Will be enriched by detail fetch
            "price": price,
            "location": location,
            "url": href,
            "source": "craigslist",
            "lead_type": lead_type,
        }

    async def _fetch_detail(
        self, client, listing: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Fetch individual listing detail page for full description."""
        url = listing.get("url", "")
        if not url:
            return listing

        try:
            async with httpx.AsyncClient(
                headers=self.HEADERS, timeout=20.0, follow_redirects=True
            ) as c:
                response = await c.get(url)
                if response.status_code != 200:
                    return listing

                soup = BeautifulSoup(response.text, "lxml")

                # Get the posting body
                body = soup.select_one("#postingbody")
                if body:
                    # Remove the "QR Code Link" notice
                    for notice in body.select(".print-information"):
                        notice.decompose()
                    listing["description"] = body.get_text(strip=True)

                # Get map coordinates if available
                map_el = soup.select_one("#map")
                if map_el:
                    listing["latitude"] = map_el.get("data-latitude")
                    listing["longitude"] = map_el.get("data-longitude")

                # Get additional attributes
                attrs = soup.select(".mapAndAttrs .attrgroup span")
                attr_texts = [a.get_text(strip=True) for a in attrs]
                listing["attributes"] = attr_texts

        except Exception as e:
            self.logger.debug(f"Error fetching detail {url}: {e}")

        return listing
