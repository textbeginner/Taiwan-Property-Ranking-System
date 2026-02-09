"""
591房屋 (sale.591.com.tw) scraper implementation.

This is the PRIMARY platform for the Taiwan Property Ranking System.
Uses the 591 BFF API with TLS fingerprint impersonation via curl_cffi.

API Endpoints:
- Search: https://bff-house.591.com.tw/v1/web/sale/list
- Detail: https://bff.591.com.tw/v1/house/sale/detail

Rate Limiting:
- Search: 3.0 seconds base delay
- Detail: 5.0 seconds base delay
- Jitter: ±20%
"""

import json
import re
import time
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
from urllib.parse import urljoin, urlencode

try:
    from curl_cffi import requests as curl_requests
    CURL_CFFI_AVAILABLE = True
except ImportError:
    CURL_CFFI_AVAILABLE = False
    import requests as fallback_requests

from ..base import (
    BaseScraper, RawListing, ScraperConfig, PLATFORM_RELIABILITY,
    ScrapingError, RateLimitedError, BlockedError, ParseError
)
from ..rate_limiter import RateLimiter, RateLimitConfig

logger = logging.getLogger(__name__)


# =============================================================================
# Constants
# =============================================================================

PLATFORM_NAME = "591"
BASE_URL = "https://sale.591.com.tw"
BFF_SEARCH_URL = "https://bff-house.591.com.tw/v1/web/sale/list"
BFF_DETAIL_URL = "https://bff.591.com.tw/v1/house/sale/detail"

# Region IDs for Taoyuan districts
TAOYUAN_REGION_ID = 6
TAOYUAN_DISTRICTS = {
    "桃園區": 48,
    "中壢區": 49,
    "平鎮區": 50,
    "八德區": 51,
    "楊梅區": 52,
    "龜山區": 53,
    "蘆竹區": 54,
    "龍潭區": 55,
    "大溪區": 56,
    "大園區": 57,
    "觀音區": 58,
    "新屋區": 59,
    "復興區": 60,
}

# Building types mapping
BUILDING_TYPE_MAP = {
    1: "電梯大樓",
    2: "公寓",
    3: "透天厝",
    4: "別墅",
    5: "套房",
}


# =============================================================================
# Scraper Implementation
# =============================================================================

class Scraper591(BaseScraper):
    """
    591房屋 scraper using BFF API with TLS fingerprinting.

    Features:
    - TLS fingerprint impersonation via curl_cffi
    - Automatic rate limiting with jitter
    - Robust error handling and retries
    - Full raw data preservation
    """

    def __init__(self, config: Optional[ScraperConfig] = None):
        """
        Initialize the 591 scraper.

        Args:
            config: Scraper configuration (uses defaults if None)
        """
        super().__init__(config)
        self._platform_name = PLATFORM_NAME
        self._reliability = PLATFORM_RELIABILITY.get(PLATFORM_NAME, 0.90)

        # Initialize rate limiter
        self.rate_limiter = RateLimiter(RateLimitConfig())

        # Session setup
        self._session = None
        self._cookies = {}

        # Browser impersonation settings
        self._impersonate = "chrome120"

    def _get_session(self):
        """Get or create a session with proper headers."""
        if self._session is None:
            if CURL_CFFI_AVAILABLE:
                self._session = curl_requests.Session(impersonate=self._impersonate)
            else:
                logger.warning("curl_cffi not available, using fallback requests")
                self._session = fallback_requests.Session()

            # Set common headers
            self._session.headers.update({
                "Accept": "application/json, text/plain, */*",
                "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
                "Origin": BASE_URL,
                "Referer": f"{BASE_URL}/",
            })

        return self._session

    def _init_cookies(self) -> None:
        """Initialize cookies by visiting the main page."""
        session = self._get_session()
        try:
            # Visit main page to get cookies
            response = session.get(
                f"{BASE_URL}/?regionid={TAOYUAN_REGION_ID}",
                timeout=self.config.timeout
            )
            response.raise_for_status()
            self._cookies = dict(session.cookies)
            logger.debug(f"Initialized cookies: {list(self._cookies.keys())}")
        except Exception as e:
            logger.warning(f"Failed to initialize cookies: {e}")

    def search_listings(
        self,
        region: str = "桃園市",
        filters: Optional[Dict[str, Any]] = None,
        max_pages: int = 10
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

        # Initialize session and cookies
        if not self._cookies:
            self._init_cookies()

        session = self._get_session()

        # Build search parameters (discovered from network inspection)
        # The 591 API requires these specific parameters to return listings
        params = {
            "type": 2,                      # Required: type of search
            "shType": "list",               # Required: shape type
            "regionid": TAOYUAN_REGION_ID,
            "recom_community": 1,           # Required: show recommended communities
            "category": 1,                  # Required: category of listings
            "timestamp": int(time.time() * 1000),  # Required: current timestamp in ms
            "firstRow": 0,
            "totalRows": 0,
        }

        # Apply district filter if specified
        if "district" in filters and filters["district"] in TAOYUAN_DISTRICTS:
            params["section"] = TAOYUAN_DISTRICTS[filters["district"]]

        # Apply price filters
        if "min_price" in filters:
            params["price_min"] = filters["min_price"]
        if "max_price" in filters:
            params["price_max"] = filters["max_price"]

        # Apply area filters
        if "min_area" in filters:
            params["area_min"] = filters["min_area"]
        if "max_area" in filters:
            params["area_max"] = filters["max_area"]

        # Paginate through results
        page = 0
        per_page = 30  # 591 returns 30 items per page

        while page < max_pages:
            params["firstRow"] = page * per_page
            params["timestamp"] = int(time.time() * 1000)  # Refresh timestamp

            # Apply rate limiting
            self.rate_limiter.wait(PLATFORM_NAME, "search")

            try:
                logger.info(f"Fetching page {page + 1} of {region} listings...")

                response = session.get(
                    BFF_SEARCH_URL,
                    params=params,
                    cookies=self._cookies,
                    timeout=self.config.timeout
                )

                if response.status_code == 429:
                    self.rate_limiter.record_error(PLATFORM_NAME)
                    raise RateLimitedError(retry_after=60)

                if response.status_code == 403:
                    self.rate_limiter.record_error(PLATFORM_NAME)
                    raise BlockedError("Request blocked by 591")

                response.raise_for_status()
                self.rate_limiter.record_success(PLATFORM_NAME)

                data = response.json()

                # Debug: log response structure
                if page == 0:
                    logger.debug(f"API Response keys: {data.keys()}")
                    if "data" in data:
                        logger.debug(f"Data keys: {data['data'].keys() if isinstance(data['data'], dict) else type(data['data'])}")

                if data.get("status") != 1:
                    logger.warning(f"API returned non-success status: {data.get('status')}, message: {data.get('msg', 'no message')}")
                    break

                # Extract listings from response
                items = data.get("data", {}).get("house_list", [])

                if not items:
                    logger.info(f"No more listings found at page {page + 1}")
                    break

                # Parse each listing
                for item in items:
                    try:
                        listing = self._parse_search_item(item)
                        if listing:
                            listings.append(listing)
                    except Exception as e:
                        logger.warning(f"Failed to parse listing: {e}")

                # Check if we've reached the end
                total_raw = data.get("data", {}).get("total", 0)
                try:
                    total = int(total_raw) if total_raw else 0
                except (ValueError, TypeError):
                    total = 0

                logger.debug(f"Page {page + 1}: found {len(items)} items, total={total}")

                if (page + 1) * per_page >= total:
                    break

                page += 1

            except (RateLimitedError, BlockedError):
                raise
            except Exception as e:
                logger.error(f"Error fetching page {page + 1}: {e}")
                self.rate_limiter.record_error(PLATFORM_NAME)
                break

        logger.info(f"Scraped {len(listings)} listings from {region}")
        return listings

    def get_detail(self, listing_id: str) -> Optional[RawListing]:
        """
        Get detailed information for a specific listing.

        Args:
            listing_id: 591 listing ID

        Returns:
            RawListing with full details, or None if not found
        """
        if not self._cookies:
            self._init_cookies()

        session = self._get_session()

        # Apply rate limiting
        self.rate_limiter.wait(PLATFORM_NAME, "detail")

        try:
            params = {"id": listing_id}

            response = session.get(
                BFF_DETAIL_URL,
                params=params,
                cookies=self._cookies,
                timeout=self.config.timeout
            )

            if response.status_code == 429:
                self.rate_limiter.record_error(PLATFORM_NAME)
                raise RateLimitedError(retry_after=60)

            if response.status_code == 403:
                self.rate_limiter.record_error(PLATFORM_NAME)
                raise BlockedError("Request blocked by 591")

            if response.status_code == 404:
                logger.warning(f"Listing {listing_id} not found")
                return None

            response.raise_for_status()
            self.rate_limiter.record_success(PLATFORM_NAME)

            data = response.json()

            if data.get("status") != 1:
                logger.warning(f"API returned non-success for listing {listing_id}")
                return None

            return self._parse_detail(listing_id, data.get("data", {}))

        except (RateLimitedError, BlockedError):
            raise
        except Exception as e:
            logger.error(f"Error fetching detail for {listing_id}: {e}")
            self.rate_limiter.record_error(PLATFORM_NAME)
            return None

    def _parse_search_item(self, item: Dict[str, Any]) -> Optional[RawListing]:
        """
        Parse a search result item into a RawListing.

        Args:
            item: Raw item from search API response

        Returns:
            RawListing or None if parsing fails
        """
        try:
            # API uses 'houseid' instead of 'id'
            listing_id = str(item.get("houseid", ""))
            if not listing_id:
                return None

            # Extract price (in 萬)
            price_str = str(item.get("price", "0"))
            try:
                # Handle price ranges like "1,200~1,500"
                price_str = price_str.replace(",", "")
                if "~" in price_str:
                    price_str = price_str.split("~")[0]
                price_wan = float(price_str)
            except ValueError:
                price_wan = 0

            # Extract area (in 坪) - API returns numeric value
            area_raw = item.get("area", 0)
            try:
                if isinstance(area_raw, str):
                    area_raw = area_raw.replace(",", "").replace("坪", "")
                area_ping = float(area_raw)
            except (ValueError, TypeError):
                area_ping = 0

            if price_wan <= 0 or area_ping <= 0:
                return None

            # Extract rooms from 'room' field (e.g., "3房2廳2衛", "2~3房", or just room count)
            room_raw = item.get("room", "")
            if isinstance(room_raw, int):
                rooms = room_raw
                halls, bathrooms = None, None
            else:
                room_str = str(room_raw)
                # Handle range format like "2~3房" - take the first number
                if "~" in room_str:
                    room_str = room_str.split("~")[0]
                rooms, halls, bathrooms = self._parse_pattern(room_str)
                # If pattern parsing failed, try just extracting first number
                if rooms is None:
                    match = re.search(r"(\d+)", room_str)
                    if match:
                        rooms = int(match.group(1))

            # Extract building age from 'houseage' (in years)
            age_raw = item.get("houseage", "")
            building_age = self._parse_age(str(age_raw)) if age_raw else None

            # Building type from 'shape_name' field (primary) or 'build_purpose' (fallback)
            shape_name = item.get("shape_name", "")
            build_purpose = item.get("build_purpose", "")
            kind_name = item.get("kind_name", "")
            building_type = "其他"

            # Priority 1: shape_name (most reliable)
            type_source = shape_name or build_purpose or kind_name
            if type_source:
                if "電梯" in type_source or "大樓" in type_source or "華廈" in type_source:
                    building_type = "電梯大樓"
                elif "公寓" in type_source:
                    building_type = "公寓"
                elif "透天" in type_source:
                    building_type = "透天厝"
                elif "別墅" in type_source:
                    building_type = "別墅"
                elif "套房" in type_source:
                    building_type = "套房"
                elif "店面" in type_source or "店舖" in type_source:
                    building_type = "店面"

            # Fallback to tags if still unknown
            if building_type == "其他":
                tags = item.get("tag", [])
                for tag in tags:
                    if isinstance(tag, str):
                        if tag in ["電梯大樓", "公寓", "透天厝", "別墅", "套房"]:
                            building_type = tag
                            break
                    elif isinstance(tag, dict):
                        tag_name = tag.get("name", "")
                        if tag_name in ["電梯大樓", "公寓", "透天厝", "別墅", "套房"]:
                            building_type = tag_name
                            break

            # Extract address from street_name and position_name
            street_name = item.get("street_name") or ""
            position_name = item.get("position_name") or ""

            # Build address - street_name is like "文中路二段21號"
            # position_name is like "麗寶南列車頭站第一排A"
            address_parts = []
            if street_name:
                address_parts.append(street_name)
            # position_name is usually a description, use it if no street_name
            if not street_name and position_name:
                address_parts.append(position_name)

            # Extract region info
            region_name = item.get("region_name") or ""  # e.g., "桃園市"
            section = item.get("section_name") or ""  # e.g., "觀音區"

            # Full address with district
            if section and address_parts:
                full_address = f"{region_name}{section}{''.join(address_parts)}" if region_name else f"{section}{''.join(address_parts)}"
            elif address_parts:
                full_address = "".join(address_parts)
            else:
                full_address = None

            # Build listing URL
            listing_url = f"{BASE_URL}/home/{listing_id}"

            # Extract title (廣告標題)
            title = item.get("title", "")

            # Extract cover photo URL
            cover_photo_url = item.get("photo_url") or item.get("cover_photo")

            # Extract agent company info
            agent_company = item.get("company")  # 公司品牌
            agent_name_raw = item.get("agent_name") or item.get("seller_name")

            # Extract parking info from has_carport and cartmodel fields
            has_parking = None
            parking_type = None

            # Check has_carport field (primary indicator)
            has_carport = item.get("has_carport") or item.get("is_carport")
            if has_carport and int(has_carport) > 0:
                has_parking = True

            # Get parking type from cartmodel (most reliable)
            cartmodel = item.get("cartmodel", "")
            if cartmodel:
                has_parking = True
                # Normalize parking type
                if "坡道" in cartmodel:
                    parking_type = "坡道平面"
                elif "機械" in cartmodel:
                    parking_type = "機械式"
                elif "平面" in cartmodel:
                    parking_type = "平面式"
                else:
                    parking_type = cartmodel  # Use raw value

            # Fallback to tags
            if not has_parking:
                tags = item.get("tag", [])
                for tag in tags:
                    tag_name = tag.get("name", "") if isinstance(tag, dict) else str(tag)
                    if "車位" in tag_name or "停車" in tag_name:
                        has_parking = True
                        if "坡道" in tag_name:
                            parking_type = "坡道平面"
                        elif "機械" in tag_name:
                            parking_type = "機械式"
                        elif "平面" in tag_name:
                            parking_type = "平面式"
                        break

            # Create RawListing
            raw_json = json.dumps(item, ensure_ascii=False)

            return RawListing(
                source_platform=PLATFORM_NAME,
                source_listing_id=listing_id,
                raw_address=full_address if full_address else None,
                raw_community=title if title else None,  # Title often contains community name
                district=section if section else None,
                asking_price_wan=price_wan,
                building_area_ping=area_ping,
                building_age_years=building_age,
                floor=None,  # Not available in search results
                total_floors=None,  # Not available in search results
                rooms=rooms,
                halls=halls,
                bathrooms=bathrooms,
                building_type=building_type,
                listing_url=listing_url,
                listing_title=title if title else None,
                cover_photo_url=cover_photo_url,
                photos_count=1 if cover_photo_url else 0,
                agent_name=agent_name_raw if agent_name_raw else agent_company,
                agent_company=agent_company,
                has_parking=has_parking,
                parking_type=parking_type,
                raw_data_json=raw_json,
                scraped_at=datetime.now(),
            )

        except Exception as e:
            logger.warning(f"Failed to parse search item {item.get('houseid', 'unknown')}: {e}")
            return None

    def _parse_detail(self, listing_id: str, data: Dict[str, Any]) -> Optional[RawListing]:
        """
        Parse a detail API response into a RawListing.

        Args:
            listing_id: Listing ID
            data: Raw data from detail API

        Returns:
            RawListing or None if parsing fails
        """
        try:
            # Get house info
            house_info = data.get("house_detail", {})
            price_info = data.get("price_info", {})
            position_info = data.get("position_info", {})
            agent_info = data.get("agent_info", {})
            service_info = data.get("service_info", {})

            # Extract price
            price_wan = float(price_info.get("price", 0))
            if price_wan <= 0:
                return None

            # Extract area
            area_ping = float(house_info.get("area", 0))
            if area_ping <= 0:
                return None

            # Extract floor info
            floor = house_info.get("floor")
            total_floors = house_info.get("total_floor")

            # Extract rooms
            rooms = house_info.get("room")
            halls = house_info.get("hall")
            bathrooms = house_info.get("bathroom")

            # Extract building age
            building_age = house_info.get("age")

            # Extract building type
            building_type = house_info.get("building_type_str", "其他")

            # Extract address and community
            address = position_info.get("address", "")
            community = house_info.get("community", "")

            # Extract coordinates
            lat = position_info.get("lat")
            lon = position_info.get("lng")

            # Extract district
            section = position_info.get("section_name", "")

            # Build listing URL
            listing_url = f"{BASE_URL}/home/{listing_id}"

            # NEW: Extract listing title
            listing_title = house_info.get("title") or data.get("title")

            # NEW: Extract cover photo URL
            photo_list = data.get("photo_list", [])
            cover_photo_url = photo_list[0].get("url") if photo_list else None

            # NEW: Extract agent company details
            agent_name = agent_info.get("name")
            agent_company = agent_info.get("company") or agent_info.get("company_name")
            agent_brokerage = agent_info.get("brokerage") or agent_info.get("license_company")
            agent_branch = agent_info.get("branch") or agent_info.get("store_name")
            agent_phone = agent_info.get("phone") or agent_info.get("mobile")

            # NEW: Extract parking info
            has_parking = None
            parking_type = None
            parking_price_wan = None

            parking_info = house_info.get("parking") or data.get("parking_info", {})
            if parking_info:
                if isinstance(parking_info, dict):
                    has_parking = parking_info.get("has_parking", False)
                    parking_type = parking_info.get("type") or parking_info.get("parking_type")
                    parking_price = parking_info.get("price")
                    if parking_price:
                        try:
                            parking_price_wan = float(parking_price)
                        except (ValueError, TypeError):
                            pass
                elif isinstance(parking_info, str):
                    has_parking = True
                    parking_type = parking_info

            # Check tags for parking info if not found
            if has_parking is None:
                tags = house_info.get("tag", []) or data.get("tags", [])
                for tag in tags:
                    tag_name = tag.get("name", "") if isinstance(tag, dict) else str(tag)
                    if "車位" in tag_name or "停車" in tag_name:
                        has_parking = True
                        if "坡道" in tag_name:
                            parking_type = "坡道平面"
                        elif "機械" in tag_name:
                            parking_type = "機械式"
                        elif "平面" in tag_name:
                            parking_type = "平面式"
                        break

            # NEW: Extract property description
            property_description = None
            desc_info = data.get("desc_info", {})
            if desc_info:
                # Combine different description fields
                desc_parts = []
                if desc_info.get("feature"):
                    desc_parts.append(desc_info.get("feature"))
                if desc_info.get("desc"):
                    desc_parts.append(desc_info.get("desc"))
                if desc_info.get("surrounding"):
                    desc_parts.append(desc_info.get("surrounding"))
                property_description = "\n".join(desc_parts) if desc_parts else None

            # Also check house_detail for description
            if not property_description:
                property_description = house_info.get("desc") or house_info.get("feature")

            # Create RawListing
            raw_json = json.dumps(data, ensure_ascii=False)

            return RawListing(
                source_platform=PLATFORM_NAME,
                source_listing_id=listing_id,
                raw_address=address,
                raw_community=community if community else None,
                district=section if section else None,
                asking_price_wan=price_wan,
                building_area_ping=area_ping,
                building_age_years=building_age,
                floor=floor,
                total_floors=total_floors,
                rooms=rooms,
                halls=halls,
                bathrooms=bathrooms,
                building_type=building_type,
                lat=lat,
                lon=lon,
                listing_url=listing_url,
                listing_title=listing_title,
                cover_photo_url=cover_photo_url,
                photos_count=len(photo_list),
                agent_name=agent_name,
                agent_verified=agent_info.get("is_verified", False),
                has_floor_plan=bool(data.get("floor_plan_list")),
                agent_company=agent_company,
                agent_brokerage=agent_brokerage,
                agent_branch=agent_branch,
                agent_phone=agent_phone,
                has_parking=has_parking,
                parking_type=parking_type,
                parking_price_wan=parking_price_wan,
                property_description=property_description,
                raw_data_json=raw_json,
                scraped_at=datetime.now(),
            )

        except Exception as e:
            logger.warning(f"Failed to parse detail for {listing_id}: {e}")
            return None

    def _parse_floor_string(self, floor_str: str) -> tuple:
        """
        Parse floor string like "7/12F" into (floor, total_floors).

        Args:
            floor_str: Floor string from 591

        Returns:
            Tuple of (floor, total_floors) or (None, None)
        """
        if not floor_str:
            return None, None

        try:
            # Match patterns like "7/12F", "7/12層"
            match = re.match(r"(\d+)/(\d+)", floor_str)
            if match:
                return int(match.group(1)), int(match.group(2))

            # Single floor number
            match = re.match(r"(\d+)", floor_str)
            if match:
                return int(match.group(1)), None

        except Exception:
            pass

        return None, None

    def _parse_pattern(self, pattern_str: str) -> tuple:
        """
        Parse pattern string like "3房2廳2衛" into (rooms, halls, bathrooms).

        Args:
            pattern_str: Pattern string from 591

        Returns:
            Tuple of (rooms, halls, bathrooms)
        """
        rooms, halls, bathrooms = None, None, None

        if not pattern_str:
            return rooms, halls, bathrooms

        try:
            # Match rooms
            match = re.search(r"(\d+)房", pattern_str)
            if match:
                rooms = int(match.group(1))

            # Match halls
            match = re.search(r"(\d+)廳", pattern_str)
            if match:
                halls = int(match.group(1))

            # Match bathrooms
            match = re.search(r"(\d+)衛", pattern_str)
            if match:
                bathrooms = int(match.group(1))

        except Exception:
            pass

        return rooms, halls, bathrooms

    def _parse_age(self, age_str: str) -> Optional[int]:
        """
        Parse building age string like "10年" into integer years.

        Args:
            age_str: Age string from 591

        Returns:
            Age in years or None
        """
        if not age_str:
            return None

        try:
            match = re.search(r"(\d+)", age_str)
            if match:
                return int(match.group(1))
        except Exception:
            pass

        return None


# =============================================================================
# Convenience Functions
# =============================================================================

def scrape_taoyuan_listings(
    max_pages: int = 5,
    district: Optional[str] = None
) -> List[RawListing]:
    """
    Convenience function to scrape Taoyuan listings.

    Args:
        max_pages: Maximum pages to scrape
        district: Optional district filter

    Returns:
        List of RawListing objects
    """
    scraper = Scraper591()
    filters = {}
    if district:
        filters["district"] = district

    return scraper.search_listings(
        region="桃園市",
        filters=filters,
        max_pages=max_pages
    )


def test_scraper(num_listings: int = 15) -> List[RawListing]:
    """
    Test the 591 scraper by fetching a small number of listings.

    Args:
        num_listings: Target number of listings to fetch

    Returns:
        List of RawListing objects
    """
    scraper = Scraper591()

    # Calculate pages needed (30 per page)
    max_pages = (num_listings // 30) + 1

    listings = scraper.search_listings(
        region="桃園市",
        max_pages=max_pages
    )

    # Return requested number
    return listings[:num_listings]
