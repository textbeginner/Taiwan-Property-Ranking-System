"""
5168實價登錄比價王 (houseprice.tw) scraper implementation.

This scraper uses httpx with BeautifulSoup for HTML parsing.
The site aggregates listings from multiple real estate agents.

URL Pattern:
- List: https://buy.houseprice.tw/list/{city}_city/
- Detail: https://buy.houseprice.tw/house/{listing_id}

No significant anti-bot protection detected.
"""

from __future__ import annotations

import json
import re
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any, TYPE_CHECKING
from urllib.parse import urljoin, quote

try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False

try:
    from bs4 import BeautifulSoup
    BS4_AVAILABLE = True
except ImportError:
    BS4_AVAILABLE = False

if TYPE_CHECKING:
    from bs4 import BeautifulSoup

from ..base import (
    BaseScraper, RawListing, ScraperConfig, PLATFORM_RELIABILITY,
    ScrapingError, RateLimitedError, BlockedError, ParseError
)
from ..rate_limiter import RateLimiter, RateLimitConfig

logger = logging.getLogger(__name__)


# =============================================================================
# Constants
# =============================================================================

PLATFORM_NAME = "houseprice"
BASE_URL = "https://buy.houseprice.tw"
LIST_URL = "https://buy.houseprice.tw/list"

# City URL encodings
CITY_CODES = {
    "台北市": "%E5%8F%B0%E5%8C%97%E5%B8%82",
    "新北市": "%E6%96%B0%E5%8C%97%E5%B8%82",
    "桃園市": "%E6%A1%83%E5%9C%92%E5%B8%82",
    "台中市": "%E5%8F%B0%E4%B8%AD%E5%B8%82",
    "台南市": "%E5%8F%B0%E5%8D%97%E5%B8%82",
    "高雄市": "%E9%AB%98%E9%9B%84%E5%B8%82",
    "新竹市": "%E6%96%B0%E7%AB%B9%E5%B8%82",
    "新竹縣": "%E6%96%B0%E7%AB%B9%E7%B8%A3",
}

# Building types mapping
BUILDING_TYPE_MAP = {
    "大樓": "電梯大樓",
    "電梯大樓": "電梯大樓",
    "公寓": "公寓",
    "透天": "透天厝",
    "透天厝": "透天厝",
    "別墅": "別墅",
    "華廈": "電梯大樓",
    "套房": "套房",
    "店面": "其他",
    "辦公": "其他",
    "廠房": "其他",
}


# =============================================================================
# Scraper Implementation
# =============================================================================

class ScraperHouseprice(BaseScraper):
    """
    5168實價登錄比價王 scraper using httpx and BeautifulSoup.

    Features:
    - HTML parsing with BeautifulSoup
    - Automatic rate limiting with jitter
    - Full raw data preservation
    """

    def __init__(self, config: Optional[ScraperConfig] = None):
        """
        Initialize the Houseprice scraper.

        Args:
            config: Scraper configuration (uses defaults if None)
        """
        super().__init__(config)
        self._platform_name = PLATFORM_NAME
        self._reliability = PLATFORM_RELIABILITY.get(PLATFORM_NAME, 0.75)

        # Initialize rate limiter
        self.rate_limiter = RateLimiter(RateLimitConfig())

        # HTTP client
        self._client = None

        if not HTTPX_AVAILABLE:
            raise ScrapingError("httpx is required for Houseprice scraper. Install with: pip install httpx")
        if not BS4_AVAILABLE:
            raise ScrapingError("beautifulsoup4 is required for Houseprice scraper. Install with: pip install beautifulsoup4")

    def _get_client(self):
        """Get or create HTTP client."""
        if self._client is None:
            self._client = httpx.Client(
                timeout=30.0,
                follow_redirects=True,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                    "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
                }
            )
        return self._client

    def _close_client(self):
        """Close HTTP client."""
        if self._client:
            self._client.close()
            self._client = None

    def __del__(self):
        """Cleanup on destruction."""
        try:
            self._close_client()
        except Exception:
            pass

    def search_listings(
        self,
        region: str = "桃園市",
        filters: Optional[Dict[str, Any]] = None,
        max_pages: int = 2
    ) -> List[RawListing]:
        """
        Search for listings in the specified region.

        Args:
            region: Region name (e.g., "桃園市")
            filters: Optional filter parameters
            max_pages: Maximum number of result pages to fetch

        Returns:
            List of RawListing objects
        """
        filters = filters or {}
        listings = []

        # Get city code
        city_code = CITY_CODES.get(region, CITY_CODES["桃園市"])

        client = self._get_client()

        for page_num in range(1, max_pages + 1):
            # Apply rate limiting
            self.rate_limiter.wait(PLATFORM_NAME, "search")

            try:
                # Build URL - houseprice uses p parameter for pagination
                url = f"{LIST_URL}/{city_code}_city/"
                if page_num > 1:
                    url += f"p{page_num}/"

                logger.info(f"Fetching page {page_num} from Houseprice: {url}")

                response = client.get(url)
                response.raise_for_status()

                # Parse HTML
                soup = BeautifulSoup(response.text, "html.parser")

                # Extract listings from page
                page_listings = self._extract_listings_from_html(soup)

                if not page_listings:
                    logger.info(f"No more listings found at page {page_num}")
                    break

                listings.extend(page_listings)
                self.rate_limiter.record_success(PLATFORM_NAME)

                logger.info(f"Page {page_num}: found {len(page_listings)} listings")

            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:
                    logger.warning("Rate limited by Houseprice")
                    self.rate_limiter.record_error(PLATFORM_NAME)
                    break
                elif e.response.status_code == 403:
                    logger.error("Blocked by Houseprice")
                    self.rate_limiter.record_error(PLATFORM_NAME)
                    break
                else:
                    logger.error(f"HTTP error fetching page {page_num}: {e}")
                    self.rate_limiter.record_error(PLATFORM_NAME)
                    break
            except Exception as e:
                logger.error(f"Error fetching page {page_num}: {e}")
                self.rate_limiter.record_error(PLATFORM_NAME)
                break

        logger.info(f"Scraped {len(listings)} total listings from Houseprice")
        return listings

    def _extract_listings_from_html(self, soup: BeautifulSoup) -> List[RawListing]:
        """
        Extract listings from HTML page.

        Args:
            soup: BeautifulSoup parsed HTML

        Returns:
            List of RawListing objects
        """
        listings = []

        # Find all listing cards - they're in links to /house/ URLs
        listing_links = soup.find_all("a", href=re.compile(r"/house/\d+_\d+"))

        # Track seen IDs to avoid duplicates
        seen_ids = set()

        for link in listing_links:
            try:
                # Extract listing ID from URL
                href = link.get("href", "")
                match = re.search(r"/house/(\d+_\d+)", href)
                if not match:
                    continue

                listing_id = match.group(1)
                if listing_id in seen_ids:
                    continue
                seen_ids.add(listing_id)

                # Navigate up to find the li card container which has all the data
                card = link
                for _ in range(5):
                    if card.parent and card.parent.name:
                        card = card.parent
                        if card.name == "li":
                            break

                # Extract text content from the card container
                card_text = card.get_text(separator=" ", strip=True)

                # Extract title
                title_el = card.find(["h5", "h4", "h3"])
                title = title_el.get_text(strip=True) if title_el else ""

                # Parse price (萬) - look for the main price, not unit price
                # Format: "4,080 萬" or discounted "3,988 | 萬"
                price_wan = None
                # First try to find discounted price pattern
                price_match = re.search(r"(\d{1,3}(?:,\d{3})*)\s*\|\s*萬", card_text)
                if price_match:
                    price_wan = float(price_match.group(1).replace(",", ""))
                else:
                    # Try regular price pattern (avoid unit price which has "萬/坪")
                    price_match = re.search(r"(\d{1,3}(?:,\d{3})*)\s*萬(?!\s*/)", card_text)
                    if price_match:
                        price_wan = float(price_match.group(1).replace(",", ""))

                # Parse area (坪) - specifically "建物 XX坪"
                area_ping = None
                area_match = re.search(r"建物\s*([\d.]+)\s*坪", card_text)
                if area_match:
                    area_ping = float(area_match.group(1))
                else:
                    # Fallback to any坪 pattern
                    area_match = re.search(r"([\d.]+)\s*坪", card_text)
                    if area_match:
                        area_ping = float(area_match.group(1))

                # Parse rooms - format: "4房(室)2廳3衛"
                rooms, halls, bathrooms = None, None, None
                layout_match = re.search(r"(\d+)房\(?室?\)?\s*(\d+)\s*廳\s*(\d+)\s*衛", card_text)
                if layout_match:
                    rooms = int(layout_match.group(1))
                    halls = int(layout_match.group(2))
                    bathrooms = int(layout_match.group(3))
                else:
                    # Try simpler pattern
                    layout_match = re.search(r"(\d+)房", card_text)
                    if layout_match:
                        rooms = int(layout_match.group(1))

                # Parse building age - format: "9.8年" but not "房"
                building_age = None
                age_match = re.search(r"(?<!\d)(\d+(?:\.\d+)?)\s*年(?!\s*\d)", card_text)
                if age_match:
                    building_age = int(float(age_match.group(1)))

                # Parse floor
                floor, total_floors = None, None
                floor_match = re.search(r"(\d+)/(\d+)樓", card_text)
                if floor_match:
                    floor = int(floor_match.group(1))
                    total_floors = int(floor_match.group(2))

                # Extract district from address
                district = None
                district_match = re.search(r"(桃園區|中壢區|平鎮區|龍潭區|楊梅區|新屋區|觀音區|龜山區|八德區|大溪區|復興區|大園區|蘆竹區)", card_text)
                if district_match:
                    district = district_match.group(1)

                # Skip if missing critical data
                if not price_wan or not area_ping:
                    continue

                # Build listing URL
                listing_url = f"{BASE_URL}/house/{listing_id}"

                # NEW: Extract cover photo URL
                img_el = card.find("img")
                cover_photo_url = None
                if img_el:
                    cover_photo_url = img_el.get("src") or img_el.get("data-src")

                # NEW: Check for parking info
                has_parking = None
                parking_type = None
                if "車位" in card_text or "停車" in card_text or "車庫" in card_text:
                    has_parking = True
                    if "坡道" in card_text:
                        parking_type = "坡道平面"
                    elif "機械" in card_text:
                        parking_type = "機械式"
                    elif "平面" in card_text:
                        parking_type = "平面式"

                # Create raw data
                raw_data = {
                    "listing_id": listing_id,
                    "title": title,
                    "card_text": card_text[:500],  # Limit text size
                    "price_wan": price_wan,
                    "area_ping": area_ping,
                    "rooms": rooms,
                    "halls": halls,
                    "bathrooms": bathrooms,
                    "building_age": building_age,
                    "floor": floor,
                    "total_floors": total_floors,
                    "district": district,
                    "cover_photo_url": cover_photo_url,
                    "has_parking": has_parking,
                    "parking_type": parking_type,
                }

                listing = RawListing(
                    source_platform=PLATFORM_NAME,
                    source_listing_id=listing_id,
                    raw_address=None,
                    raw_community=title,
                    district=district,
                    asking_price_wan=price_wan,
                    building_area_ping=area_ping,
                    building_age_years=building_age,
                    floor=floor,
                    total_floors=total_floors,
                    rooms=rooms,
                    halls=halls,
                    bathrooms=bathrooms,
                    building_type="其他",  # Would need detail page for this
                    listing_url=listing_url,
                    listing_title=title,  # NEW
                    cover_photo_url=cover_photo_url,  # NEW
                    photos_count=1 if cover_photo_url else 0,
                    agent_name=None,
                    has_parking=has_parking,  # NEW
                    parking_type=parking_type,  # NEW
                    raw_data_json=json.dumps(raw_data, ensure_ascii=False),
                    scraped_at=datetime.now(),
                )

                listings.append(listing)

            except Exception as e:
                logger.warning(f"Failed to parse listing card: {e}")
                continue

        return listings

    def get_detail(self, listing_id: str) -> Optional[RawListing]:
        """
        Get detailed information for a specific listing.

        Args:
            listing_id: Houseprice listing ID (e.g., "32967190_2182345")

        Returns:
            RawListing with full details, or None if not found
        """
        client = self._get_client()

        # Apply rate limiting
        self.rate_limiter.wait(PLATFORM_NAME, "detail")

        try:
            url = f"{BASE_URL}/house/{listing_id}"

            response = client.get(url)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            # Extract detailed information
            detail = {}

            # Title
            title_el = soup.find("h1") or soup.find("h2")
            detail["title"] = title_el.get_text(strip=True) if title_el else ""

            # Price
            price_el = soup.find(string=re.compile(r"[\d,]+萬"))
            if price_el:
                price_match = re.search(r"([\d,]+)\s*萬", price_el)
                if price_match:
                    detail["price_wan"] = float(price_match.group(1).replace(",", ""))

            # Get page text for parsing
            page_text = soup.get_text(separator=" ", strip=True)

            # Address
            addr_match = re.search(r"(桃園市|新北市|台北市|台中市|台南市|高雄市)([^\s]+[區鄉鎮市]?)([^\s]+(?:路|街|巷|弄|號)?)", page_text)
            if addr_match:
                detail["address"] = addr_match.group(0)
                detail["district"] = addr_match.group(2) if addr_match.group(2) else None

            # Building type
            type_match = re.search(r"型態\s*[：:]\s*(大樓|公寓|透天|別墅|華廈|套房|店面)", page_text)
            if type_match:
                detail["building_type"] = type_match.group(1)

            # Layout
            layout_match = re.search(r"格局\s*[：:]?\s*(\d+)\s*房\(?室?\)?\s*(\d+)?\s*廳?\s*(\d+)?\s*衛?", page_text)
            if layout_match:
                detail["rooms"] = int(layout_match.group(1))
                if layout_match.group(2):
                    detail["halls"] = int(layout_match.group(2))
                if layout_match.group(3):
                    detail["bathrooms"] = int(layout_match.group(3))

            # Building area
            area_match = re.search(r"建物\s*[：:]?\s*([\d.]+)\s*坪", page_text)
            if area_match:
                detail["area_ping"] = float(area_match.group(1))

            # Floor
            floor_match = re.search(r"樓層\s*[：:]?\s*(\d+)/(\d+)\s*樓", page_text)
            if floor_match:
                detail["floor"] = int(floor_match.group(1))
                detail["total_floors"] = int(floor_match.group(2))

            # Building age
            age_match = re.search(r"屋齡\s*[：:]?\s*([\d.]+)\s*年", page_text)
            if age_match:
                detail["building_age"] = int(float(age_match.group(1)))

            # Validate required fields
            if not detail.get("price_wan") or not detail.get("area_ping"):
                return None

            building_type = BUILDING_TYPE_MAP.get(detail.get("building_type", ""), "其他")

            self.rate_limiter.record_success(PLATFORM_NAME)

            return RawListing(
                source_platform=PLATFORM_NAME,
                source_listing_id=listing_id,
                raw_address=detail.get("address"),
                raw_community=detail.get("title"),
                district=detail.get("district"),
                asking_price_wan=detail.get("price_wan"),
                building_area_ping=detail.get("area_ping"),
                building_age_years=detail.get("building_age"),
                floor=detail.get("floor"),
                total_floors=detail.get("total_floors"),
                rooms=detail.get("rooms"),
                halls=detail.get("halls"),
                bathrooms=detail.get("bathrooms"),
                building_type=building_type,
                listing_url=url,
                photos_count=1,
                agent_name=None,
                raw_data_json=json.dumps(detail, ensure_ascii=False),
                scraped_at=datetime.now(),
            )

        except Exception as e:
            logger.error(f"Error fetching detail for {listing_id}: {e}")
            self.rate_limiter.record_error(PLATFORM_NAME)
            return None


# =============================================================================
# Convenience Functions
# =============================================================================

def scrape_taoyuan_listings(max_pages: int = 2) -> List[RawListing]:
    """
    Convenience function to scrape Taoyuan listings from Houseprice.

    Args:
        max_pages: Maximum pages to scrape

    Returns:
        List of RawListing objects
    """
    scraper = ScraperHouseprice()
    try:
        return scraper.search_listings(
            region="桃園市",
            max_pages=max_pages
        )
    finally:
        scraper._close_client()


def test_scraper(num_listings: int = 15) -> List[RawListing]:
    """
    Test the Houseprice scraper by fetching a small number of listings.

    Args:
        num_listings: Target number of listings to fetch

    Returns:
        List of RawListing objects
    """
    scraper = ScraperHouseprice()
    try:
        # Each page has about 20 listings
        max_pages = (num_listings // 20) + 1

        listings = scraper.search_listings(
            region="桃園市",
            max_pages=max_pages
        )

        # Return requested number
        return listings[:num_listings]
    finally:
        scraper._close_client()
