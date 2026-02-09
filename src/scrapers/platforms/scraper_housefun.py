"""
好房網 (housefun.com.tw) scraper implementation.

This scraper uses httpx with BeautifulSoup for HTML parsing.
HouseFun aggregates listings from various real estate agencies.

URL Pattern:
- List: https://buy.housefun.com.tw/region/{city}/
- Detail: https://buy.housefun.com.tw/buy/house/{listing_id}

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

PLATFORM_NAME = "housefun"
BASE_URL = "https://buy.housefun.com.tw"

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
}


# =============================================================================
# Scraper Implementation
# =============================================================================

class ScraperHousefun(BaseScraper):
    """
    好房網 scraper using httpx and BeautifulSoup.

    Features:
    - HTML parsing with BeautifulSoup
    - Automatic rate limiting with jitter
    - Full raw data preservation
    """

    def __init__(self, config: Optional[ScraperConfig] = None):
        """
        Initialize the HouseFun scraper.

        Args:
            config: Scraper configuration (uses defaults if None)
        """
        super().__init__(config)
        self._platform_name = PLATFORM_NAME
        self._reliability = PLATFORM_RELIABILITY.get(PLATFORM_NAME, 0.70)

        # Initialize rate limiter
        self.rate_limiter = RateLimiter(RateLimitConfig())

        # HTTP client
        self._client = None

        if not HTTPX_AVAILABLE:
            raise ScrapingError("httpx is required for HouseFun scraper. Install with: pip install httpx")
        if not BS4_AVAILABLE:
            raise ScrapingError("beautifulsoup4 is required for HouseFun scraper. Install with: pip install beautifulsoup4")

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
                # Build URL - HouseFun uses pg parameter for pagination
                url = f"{BASE_URL}/region/{city_code}/"
                if page_num > 1:
                    url = f"{BASE_URL}/region/{city_code}/pg{page_num}/"

                logger.info(f"Fetching page {page_num} from HouseFun: {url}")

                response = client.get(url)
                response.raise_for_status()

                # Parse HTML
                soup = BeautifulSoup(response.text, "html.parser")

                # Extract listings from page
                page_listings = self._extract_listings_from_html(soup, region)

                if not page_listings:
                    logger.info(f"No more listings found at page {page_num}")
                    break

                listings.extend(page_listings)
                self.rate_limiter.record_success(PLATFORM_NAME)

                logger.info(f"Page {page_num}: found {len(page_listings)} listings")

            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:
                    logger.warning("Rate limited by HouseFun")
                    self.rate_limiter.record_error(PLATFORM_NAME)
                    break
                elif e.response.status_code == 403:
                    logger.error("Blocked by HouseFun")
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

        logger.info(f"Scraped {len(listings)} total listings from HouseFun")
        return listings

    def _extract_listings_from_html(self, soup: BeautifulSoup, region: str = "桃園市") -> List[RawListing]:
        """
        Extract listings from HTML page.

        Args:
            soup: BeautifulSoup parsed HTML
            region: The region being scraped

        Returns:
            List of RawListing objects
        """
        listings = []

        # Find the m-list container and its section children
        m_list = soup.find("div", class_="m-list")
        if not m_list:
            logger.warning("Could not find m-list container")
            return listings

        # Each section is a listing item
        items = m_list.find_all("section")

        for item in items:
            try:
                # Find listing link
                link = item.find("a", href=re.compile(r"/buy/house/\d+"))
                if not link:
                    continue

                href = link.get("href", "")
                match = re.search(r"/buy/house/(\d+)", href)
                if not match:
                    continue

                listing_id = match.group(1)

                # Extract text content
                item_text = item.get_text(separator=" | ", strip=True)

                # Extract title (usually in h2 or h3)
                title_el = item.find(["h2", "h3", "h4"])
                title = title_el.get_text(strip=True) if title_el else ""

                # If no title from heading, try to extract from beginning of text
                # Pattern: "Title | 黃金曝光 | Address..."
                if not title:
                    parts = item_text.split(" | ")
                    if parts and "曝光" not in parts[0] and len(parts[0]) < 100:
                        # First part before any "曝光" markers is usually the title
                        title = parts[0].strip()

                # Parse price (萬)
                price_wan = None
                # Pattern: "1,480 | 萬" or "1,480萬"
                price_match = re.search(r"(\d{1,3}(?:,\d{3})*)\s*\|?\s*萬(?!\s*/)", item_text)
                if price_match:
                    price_wan = float(price_match.group(1).replace(",", ""))

                # Parse area (坪)
                area_ping = None
                area_match = re.search(r"([\d.]+)\s*\|?\s*坪", item_text)
                if area_match:
                    area_ping = float(area_match.group(1))

                # Parse rooms - "3房(室)2廳2衛"
                rooms, halls, bathrooms = None, None, None
                layout_match = re.search(r"(\d+)房\(?室?\)?\s*(\d+)\s*廳\s*(\d+)\s*衛", item_text)
                if layout_match:
                    rooms = int(layout_match.group(1))
                    halls = int(layout_match.group(2))
                    bathrooms = int(layout_match.group(3))
                else:
                    # Try simpler pattern
                    room_match = re.search(r"(\d+)房", item_text)
                    if room_match:
                        rooms = int(room_match.group(1))

                # Parse floor - "3/4樓"
                floor, total_floors = None, None
                floor_match = re.search(r"(\d+)/(\d+)\s*\|?\s*樓", item_text)
                if floor_match:
                    floor = int(floor_match.group(1))
                    total_floors = int(floor_match.group(2))

                # Parse building age - look for "年" not followed by other patterns
                building_age = None
                age_match = re.search(r"(?<!\d)(\d+(?:\.\d+)?)\s*年(?!\s*\d)", item_text)
                if age_match and "分鐘" not in item_text[max(0, age_match.start()-5):age_match.end()+5]:
                    building_age = int(float(age_match.group(1)))

                # Extract district from address
                district = None
                # Pattern: "台北市大同區重慶北路一段"
                district_patterns = [
                    r"桃園市([^\s區]+區)",
                    r"台北市([^\s區]+區)",
                    r"新北市([^\s區]+區)",
                    r"台中市([^\s區]+區)",
                    r"高雄市([^\s區]+區)",
                ]
                for pattern in district_patterns:
                    district_match = re.search(pattern, item_text)
                    if district_match:
                        district = district_match.group(1)
                        break

                # Extract address
                address = None
                addr_match = re.search(r"((?:台北市|新北市|桃園市|台中市|台南市|高雄市)[^\|]+(?:路|街|巷|弄|號)[^\|]*)", item_text)
                if addr_match:
                    address = addr_match.group(1).strip()

                # Skip if missing critical data
                if not price_wan or not area_ping:
                    continue

                # Build listing URL
                listing_url = f"{BASE_URL}{href}"

                # NEW: Extract cover photo URL
                cover_photo_url = None
                img_el = item.find("img")
                if img_el:
                    cover_photo_url = img_el.get("src") or img_el.get("data-src") or img_el.get("data-original")
                    if cover_photo_url and not cover_photo_url.startswith("http"):
                        cover_photo_url = urljoin(BASE_URL, cover_photo_url)

                # NEW: Check for parking info
                has_parking = None
                parking_type = None
                if "車位" in item_text or "停車" in item_text or "車庫" in item_text:
                    has_parking = True
                    # Try to detect parking type
                    if "坡道平面" in item_text:
                        parking_type = "坡道平面"
                    elif "機械" in item_text:
                        parking_type = "機械式"
                    elif "平面" in item_text:
                        parking_type = "平面"
                    elif "塔式" in item_text:
                        parking_type = "塔式"

                # NEW: Extract agent/company info (from listing card if available)
                agent_name = None
                agent_company = None
                # Look for agent info - pattern like "永慶不動產" or "信義房屋"
                agent_patterns = [
                    r"(永慶不動產|信義房屋|中信房屋|住商不動產|東森房屋|台灣房屋|21世紀不動產|有巢氏房屋|太平洋房屋|大家房屋)",
                ]
                for pattern in agent_patterns:
                    agent_match = re.search(pattern, item_text)
                    if agent_match:
                        agent_company = agent_match.group(1)
                        break

                # Create raw data
                raw_data = {
                    "listing_id": listing_id,
                    "title": title,
                    "item_text": item_text[:500],
                    "price_wan": price_wan,
                    "area_ping": area_ping,
                    "rooms": rooms,
                    "halls": halls,
                    "bathrooms": bathrooms,
                    "building_age": building_age,
                    "floor": floor,
                    "total_floors": total_floors,
                    "district": district,
                    "address": address,
                    "cover_photo_url": cover_photo_url,
                    "has_parking": has_parking,
                    "parking_type": parking_type,
                    "agent_company": agent_company,
                }

                listing = RawListing(
                    source_platform=PLATFORM_NAME,
                    source_listing_id=listing_id,
                    raw_address=address,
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
                    building_type="其他",  # Would need detail page
                    listing_url=listing_url,
                    listing_title=title,
                    cover_photo_url=cover_photo_url,
                    has_parking=has_parking,
                    parking_type=parking_type,
                    agent_name=agent_name,
                    agent_company=agent_company,
                    photos_count=1,
                    raw_data_json=json.dumps(raw_data, ensure_ascii=False),
                    scraped_at=datetime.now(),
                )

                listings.append(listing)

            except Exception as e:
                logger.warning(f"Failed to parse listing item: {e}")
                continue

        return listings

    def get_detail(self, listing_id: str) -> Optional[RawListing]:
        """
        Get detailed information for a specific listing.

        Args:
            listing_id: HouseFun listing ID

        Returns:
            RawListing with full details, or None if not found
        """
        client = self._get_client()

        # Apply rate limiting
        self.rate_limiter.wait(PLATFORM_NAME, "detail")

        try:
            url = f"{BASE_URL}/buy/house/{listing_id}"

            response = client.get(url)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            # Extract detailed information from page
            page_text = soup.get_text(separator=" ", strip=True)

            detail = {}

            # Title
            title_el = soup.find("h1")
            detail["title"] = title_el.get_text(strip=True) if title_el else ""

            # Price
            price_match = re.search(r"總價[：:\s]*([\d,]+)\s*萬", page_text)
            if price_match:
                detail["price_wan"] = float(price_match.group(1).replace(",", ""))

            # Area
            area_match = re.search(r"坪數[：:\s]*([\d.]+)\s*坪", page_text)
            if area_match:
                detail["area_ping"] = float(area_match.group(1))

            # Building type
            type_match = re.search(r"型態[：:\s]*(大樓|公寓|透天|別墅|華廈|套房|店面)", page_text)
            if type_match:
                detail["building_type"] = type_match.group(1)

            # Floor
            floor_match = re.search(r"樓層[：:\s]*(\d+)/(\d+)", page_text)
            if floor_match:
                detail["floor"] = int(floor_match.group(1))
                detail["total_floors"] = int(floor_match.group(2))

            # Room layout
            layout_match = re.search(r"格局[：:\s]*(\d+)\s*房\s*(\d+)?\s*廳?\s*(\d+)?\s*衛?", page_text)
            if layout_match:
                detail["rooms"] = int(layout_match.group(1))
                if layout_match.group(2):
                    detail["halls"] = int(layout_match.group(2))
                if layout_match.group(3):
                    detail["bathrooms"] = int(layout_match.group(3))

            # Building age
            age_match = re.search(r"屋齡[：:\s]*([\d.]+)\s*年", page_text)
            if age_match:
                detail["building_age"] = int(float(age_match.group(1)))

            # NEW: Extract cover photo URL
            cover_photo_url = None
            og_image = soup.find("meta", property="og:image")
            if og_image:
                cover_photo_url = og_image.get("content")
            if not cover_photo_url:
                main_img = soup.find("img", class_=re.compile(r"main|photo|cover", re.I))
                if main_img:
                    cover_photo_url = main_img.get("src") or main_img.get("data-src")
            detail["cover_photo_url"] = cover_photo_url

            # NEW: Check for parking info
            has_parking = None
            parking_type = None
            if "車位" in page_text or "停車" in page_text:
                has_parking = True
                if "坡道平面" in page_text:
                    parking_type = "坡道平面"
                elif "機械" in page_text:
                    parking_type = "機械式"
                elif "平面" in page_text:
                    parking_type = "平面"
                elif "塔式" in page_text:
                    parking_type = "塔式"
            detail["has_parking"] = has_parking
            detail["parking_type"] = parking_type

            # NEW: Extract agent/company info
            agent_name = None
            agent_company = None
            agent_phone = None
            agent_brokerage = None
            agent_branch = None

            # Look for agent info sections
            agent_section = soup.find(class_=re.compile(r"agent|broker|contact", re.I))
            if agent_section:
                agent_text = agent_section.get_text(separator=" ", strip=True)
                # Extract agent name
                name_match = re.search(r"經紀人[：:\s]*([^\s|]+)", agent_text)
                if name_match:
                    agent_name = name_match.group(1)
                # Extract phone
                phone_match = re.search(r"(09\d{2}[-\s]?\d{3}[-\s]?\d{3})", agent_text)
                if phone_match:
                    agent_phone = phone_match.group(1).replace("-", "").replace(" ", "")

            # Look for company patterns
            company_patterns = [
                r"(永慶不動產|信義房屋|中信房屋|住商不動產|東森房屋|台灣房屋|21世紀不動產|有巢氏房屋|太平洋房屋|大家房屋)",
            ]
            for pattern in company_patterns:
                company_match = re.search(pattern, page_text)
                if company_match:
                    agent_company = company_match.group(1)
                    break

            # Look for brokerage info
            brokerage_match = re.search(r"經紀業[：:\s]*([^\s|]+)", page_text)
            if brokerage_match:
                agent_brokerage = brokerage_match.group(1)

            detail["agent_name"] = agent_name
            detail["agent_company"] = agent_company
            detail["agent_phone"] = agent_phone
            detail["agent_brokerage"] = agent_brokerage

            # NEW: Extract property description
            property_description = None
            desc_section = soup.find(class_=re.compile(r"desc|intro|feature", re.I))
            if desc_section:
                property_description = desc_section.get_text(separator="\n", strip=True)[:2000]
            detail["property_description"] = property_description

            # Validate required fields
            if not detail.get("price_wan") or not detail.get("area_ping"):
                return None

            building_type = BUILDING_TYPE_MAP.get(detail.get("building_type", ""), "其他")

            self.rate_limiter.record_success(PLATFORM_NAME)

            return RawListing(
                source_platform=PLATFORM_NAME,
                source_listing_id=listing_id,
                raw_address=None,
                raw_community=detail.get("title"),
                district=None,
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
                listing_title=detail.get("title"),
                cover_photo_url=cover_photo_url,
                has_parking=has_parking,
                parking_type=parking_type,
                agent_name=agent_name,
                agent_company=agent_company,
                agent_brokerage=agent_brokerage,
                agent_branch=agent_branch,
                agent_phone=agent_phone,
                property_description=property_description,
                photos_count=1,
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
    Convenience function to scrape Taoyuan listings from HouseFun.

    Args:
        max_pages: Maximum pages to scrape

    Returns:
        List of RawListing objects
    """
    scraper = ScraperHousefun()
    try:
        return scraper.search_listings(
            region="桃園市",
            max_pages=max_pages
        )
    finally:
        scraper._close_client()


def test_scraper(num_listings: int = 15) -> List[RawListing]:
    """
    Test the HouseFun scraper by fetching a small number of listings.

    Args:
        num_listings: Target number of listings to fetch

    Returns:
        List of RawListing objects
    """
    scraper = ScraperHousefun()
    try:
        # Each page has about 30 listings
        max_pages = (num_listings // 30) + 1

        listings = scraper.search_listings(
            region="桃園市",
            max_pages=max_pages
        )

        # Return requested number
        return listings[:num_listings]
    finally:
        scraper._close_client()
