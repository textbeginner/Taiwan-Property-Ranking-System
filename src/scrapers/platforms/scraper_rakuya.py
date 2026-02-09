"""
樂屋網 (rakuya.com.tw) scraper implementation.

This scraper uses Playwright for browser automation due to Cloudflare protection.
Data is extracted from the DOM after the page loads.

URL Pattern:
- Search: https://www.rakuya.com.tw/sell/result?city=4 (Taoyuan)

Rate Limiting:
- Page load: 5.0 seconds base delay
- Jitter: ±20%
"""

import json
import re
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any

from ..base import (
    BaseScraper, RawListing, ScraperConfig, PLATFORM_RELIABILITY,
    ScrapingError, RateLimitedError, BlockedError, ParseError
)
from ..rate_limiter import RateLimiter, RateLimitConfig

logger = logging.getLogger(__name__)


# =============================================================================
# Constants
# =============================================================================

PLATFORM_NAME = "rakuya"
BASE_URL = "https://www.rakuya.com.tw"
SEARCH_URL = "https://www.rakuya.com.tw/sell/result"

# City codes for Rakuya
CITY_CODES = {
    "台北市": 1,
    "新北市": 2,
    "基隆市": 3,
    "桃園市": 4,
    "新竹市": 5,
    "新竹縣": 6,
    "苗栗縣": 7,
    "台中市": 8,
    "彰化縣": 9,
    "南投縣": 10,
    "雲林縣": 11,
    "嘉義市": 12,
    "嘉義縣": 13,
    "台南市": 14,
    "高雄市": 15,
    "屏東縣": 16,
    "宜蘭縣": 17,
    "花蓮縣": 18,
    "台東縣": 19,
    "澎湖縣": 20,
    "金門縣": 21,
    "連江縣": 22,
}

# Building types mapping
BUILDING_TYPE_MAP = {
    "電梯大廈": "電梯大樓",
    "電梯大樓": "電梯大樓",
    "公寓": "公寓",
    "透天厝": "透天厝",
    "透天": "透天厝",
    "別墅": "別墅",
    "華廈": "電梯大樓",
    "套房": "套房",
    "店面": "其他",
    "住宅": "其他",
}


# =============================================================================
# Playwright-based Scraper Implementation
# =============================================================================

class ScraperRakuya(BaseScraper):
    """
    樂屋網 scraper using Playwright for browser automation.

    Features:
    - Cloudflare bypass via real browser
    - DOM extraction after page render
    - Automatic rate limiting with jitter
    - Full raw data preservation
    """

    def __init__(self, config: Optional[ScraperConfig] = None):
        """
        Initialize the Rakuya scraper.

        Args:
            config: Scraper configuration (uses defaults if None)
        """
        super().__init__(config)
        self._platform_name = PLATFORM_NAME
        self._reliability = PLATFORM_RELIABILITY.get(PLATFORM_NAME, 0.85)

        # Initialize rate limiter with default config (uses platform_configs internally)
        self.rate_limiter = RateLimiter(RateLimitConfig())

        # Playwright browser instance
        self._browser = None
        self._page = None

    def _ensure_browser(self):
        """Ensure Playwright browser is initialized."""
        if self._page is not None:
            return

        try:
            from playwright.sync_api import sync_playwright

            self._playwright = sync_playwright().start()
            self._browser = self._playwright.chromium.launch(
                headless=True,
                args=["--disable-blink-features=AutomationControlled"]
            )
            self._page = self._browser.new_page()

            # Set user agent and viewport
            self._page.set_extra_http_headers({
                "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
            })

            logger.info("Playwright browser initialized for Rakuya scraper")

        except ImportError:
            raise ScrapingError("Playwright is required for Rakuya scraper. Install with: pip install playwright")
        except Exception as e:
            raise ScrapingError(f"Failed to initialize Playwright browser: {e}")

    def _close_browser(self):
        """Close the Playwright browser."""
        if self._page:
            self._page.close()
            self._page = None
        if self._browser:
            self._browser.close()
            self._browser = None
        if hasattr(self, '_playwright'):
            self._playwright.stop()

    def __del__(self):
        """Cleanup browser on destruction."""
        try:
            self._close_browser()
        except Exception:
            pass

    def search_listings(
        self,
        region: str = "桃園市",
        filters: Optional[Dict[str, Any]] = None,
        max_pages: int = 3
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
        city_code = CITY_CODES.get(region, 4)  # Default to Taoyuan

        self._ensure_browser()

        for page_num in range(1, max_pages + 1):
            # Apply rate limiting
            self.rate_limiter.wait(PLATFORM_NAME, "search")

            try:
                # Build URL with parameters
                url = f"{SEARCH_URL}?city={city_code}&sort=11&page={page_num}"

                logger.info(f"Fetching page {page_num} of {region} listings from Rakuya...")

                # Navigate to page
                self._page.goto(url, wait_until="networkidle", timeout=30000)

                # Wait for listings to load
                self._page.wait_for_selector(".search-obj", timeout=10000)

                # Extract listings from DOM
                page_listings = self._extract_listings_from_dom()

                if not page_listings:
                    logger.info(f"No more listings found at page {page_num}")
                    break

                listings.extend(page_listings)
                self.rate_limiter.record_success(PLATFORM_NAME)

                logger.debug(f"Page {page_num}: found {len(page_listings)} items")

            except Exception as e:
                logger.error(f"Error fetching page {page_num}: {e}")
                self.rate_limiter.record_error(PLATFORM_NAME)
                break

        logger.info(f"Scraped {len(listings)} listings from {region} (Rakuya)")
        return listings

    def _extract_listings_from_dom(self) -> List[RawListing]:
        """
        Extract listings from the current page's DOM.

        Returns:
            List of RawListing objects
        """
        listings = []

        # JavaScript to extract all listing data
        extraction_script = """
        () => {
            const items = document.querySelectorAll('.search-obj');
            const listings = [];

            items.forEach((item) => {
                const ehid = item.getAttribute('data-ehid');
                const title = item.querySelector('h2')?.textContent?.trim();
                const district = item.querySelector('.info__geo--area')?.textContent?.trim();
                const community = item.querySelector('.info__geo--community')?.textContent?.trim();
                const road = item.querySelector('.info__geo--road')?.textContent?.trim();
                const priceText = item.querySelector('.info__price--total b')?.textContent?.trim();
                const priceUnit = item.querySelector('.info__price--unit')?.textContent?.trim();
                const link = item.querySelector('a')?.getAttribute('href');

                // Get all detail items
                const detailItems = item.querySelectorAll('.info__detail-info ul li');
                const details = Array.from(detailItems).map(li => li.textContent.trim());

                // Get all space info
                const spaceItems = item.querySelectorAll('.info__spaceList li.info__space');
                const spaces = {};
                spaceItems.forEach(sp => {
                    const label = sp.querySelector('.info__space--title')?.textContent?.trim();
                    const value = sp.textContent.replace(label || '', '').trim();
                    if (label) spaces[label] = value;
                });

                // Get floor info
                const floor = item.querySelector('.info__floor')?.textContent?.trim();

                // NEW: Extract cover photo URL
                const imgEl = item.querySelector('img');
                const coverPhotoUrl = imgEl?.src || imgEl?.getAttribute('data-src');

                // NEW: Check for parking info
                const fullText = item.textContent || '';
                let hasParking = null;
                let parkingType = null;
                if (fullText.includes('車位') || fullText.includes('停車') || fullText.includes('車庫')) {
                    hasParking = true;
                    if (fullText.includes('坡道')) parkingType = '坡道平面';
                    else if (fullText.includes('機械')) parkingType = '機械式';
                    else if (fullText.includes('平面')) parkingType = '平面式';
                }

                // NEW: Extract agent info if visible
                const agentEl = item.querySelector('.info__agent, [class*="agent"]');
                const agentName = agentEl?.querySelector('.name, [class*="name"]')?.textContent?.trim();
                const agentCompany = agentEl?.querySelector('.company, [class*="company"]')?.textContent?.trim();

                listings.push({
                    ehid,
                    title,
                    district,
                    community,
                    road,
                    price_wan: priceText,
                    price_per_ping: priceUnit,
                    details,
                    spaces,
                    floor,
                    link,
                    coverPhotoUrl,
                    hasParking,
                    parkingType,
                    agentName,
                    agentCompany
                });
            });

            return listings;
        }
        """

        try:
            raw_listings = self._page.evaluate(extraction_script)

            for item in raw_listings:
                try:
                    listing = self._parse_dom_item(item)
                    if listing:
                        listings.append(listing)
                except Exception as e:
                    logger.warning(f"Failed to parse listing: {e}")

        except Exception as e:
            logger.error(f"Failed to extract listings from DOM: {e}")

        return listings

    def _parse_dom_item(self, item: Dict[str, Any]) -> Optional[RawListing]:
        """
        Parse a DOM-extracted item into a RawListing.

        Args:
            item: Raw item extracted from DOM

        Returns:
            RawListing or None if parsing fails
        """
        try:
            listing_id = item.get("ehid", "")
            if not listing_id:
                return None

            # Extract price (in 萬)
            price_str = str(item.get("price_wan", "0")).replace(",", "")
            try:
                price_wan = float(price_str)
            except ValueError:
                price_wan = 0

            # Extract area from spaces (總建)
            spaces = item.get("spaces", {})
            area_str = spaces.get("總建", "0")
            try:
                area_str = area_str.replace("坪", "").replace(",", "")
                area_ping = float(area_str)
            except ValueError:
                area_ping = 0

            if price_wan <= 0 or area_ping <= 0:
                return None

            # Extract details array
            details = item.get("details", [])

            # Parse building type from details
            building_type = "其他"
            for detail in details:
                if detail in BUILDING_TYPE_MAP:
                    building_type = BUILDING_TYPE_MAP[detail]
                    break

            # Parse room layout (e.g., "3房2廳2衛")
            rooms, halls, bathrooms = None, None, None
            for detail in details:
                if "房" in detail and "廳" in detail:
                    rooms, halls, bathrooms = self._parse_pattern(detail)
                    break

            # Parse building age (e.g., "19年", "5.3年")
            building_age = None
            for detail in details:
                if "年" in detail and ("房" not in detail):
                    building_age = self._parse_age(detail)
                    break

            # Parse floor info (e.g., "3/12樓")
            floor_str = item.get("floor", "")
            floor, total_floors = self._parse_floor_string(floor_str)

            # Build address
            district = item.get("district", "")
            road = item.get("road", "")
            community = item.get("community", "")

            raw_address = None
            if road:
                raw_address = f"桃園市{district}{road}" if district else road

            # Build listing URL
            link = item.get("link", "")
            if link and not link.startswith("http"):
                listing_url = f"{BASE_URL}{link}"
            else:
                listing_url = link or f"{BASE_URL}/sell_item/info?ehid={listing_id}"

            # Create raw JSON
            raw_json = json.dumps(item, ensure_ascii=False)

            return RawListing(
                source_platform=PLATFORM_NAME,
                source_listing_id=listing_id,
                raw_address=raw_address,
                raw_community=community if community else item.get("title", ""),
                district=district if district else None,
                asking_price_wan=price_wan,
                building_area_ping=area_ping,
                building_age_years=building_age,
                floor=floor,
                total_floors=total_floors,
                rooms=rooms,
                halls=halls,
                bathrooms=bathrooms,
                building_type=building_type,
                listing_url=listing_url,
                listing_title=item.get("title"),  # NEW
                cover_photo_url=item.get("coverPhotoUrl"),  # NEW
                photos_count=1 if item.get("coverPhotoUrl") else 0,
                agent_name=item.get("agentName"),  # NEW
                agent_company=item.get("agentCompany"),  # NEW
                has_parking=item.get("hasParking"),  # NEW
                parking_type=item.get("parkingType"),  # NEW
                raw_data_json=raw_json,
                scraped_at=datetime.now(),
            )

        except Exception as e:
            logger.warning(f"Failed to parse DOM item {item.get('ehid', 'unknown')}: {e}")
            return None

    def get_detail(self, listing_id: str) -> Optional[RawListing]:
        """
        Get detailed information for a specific listing.

        Args:
            listing_id: Rakuya listing ID (ehid)

        Returns:
            RawListing with full details, or None if not found
        """
        self._ensure_browser()

        # Apply rate limiting
        self.rate_limiter.wait(PLATFORM_NAME, "detail")

        try:
            url = f"{BASE_URL}/sell_item/info?ehid={listing_id}"

            self._page.goto(url, wait_until="networkidle", timeout=30000)

            # Extract detailed information
            # This would require additional DOM extraction logic
            # For now, return None as we primarily use search results
            logger.info(f"Detail extraction for Rakuya not fully implemented yet")
            return None

        except Exception as e:
            logger.error(f"Error fetching detail for {listing_id}: {e}")
            self.rate_limiter.record_error(PLATFORM_NAME)
            return None

    def _parse_floor_string(self, floor_str: str) -> tuple:
        """
        Parse floor string like "3/12樓" or "1~4/4樓" into (floor, total_floors).

        Args:
            floor_str: Floor string from Rakuya

        Returns:
            Tuple of (floor, total_floors) or (None, None)
        """
        if not floor_str:
            return None, None

        try:
            # Clean up the string
            floor_str = floor_str.replace("樓", "")

            # Match patterns like "3/12", "1~4/4"
            match = re.match(r"(\d+)(?:~\d+)?/(\d+)", floor_str)
            if match:
                return int(match.group(1)), int(match.group(2))

            # Single floor with total like "B1~1/8"
            match = re.match(r"B?\d+~?(\d+)?/(\d+)", floor_str)
            if match:
                total = int(match.group(2))
                return 1, total  # Use 1 as floor for ground level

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
            pattern_str: Pattern string from Rakuya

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
        Parse building age string like "10年", "5.3年" into integer years.

        Args:
            age_str: Age string from Rakuya

        Returns:
            Age in years or None
        """
        if not age_str:
            return None

        try:
            # Match decimal or integer
            match = re.search(r"(\d+(?:\.\d+)?)", age_str)
            if match:
                return int(float(match.group(1)))
        except Exception:
            pass

        return None


# =============================================================================
# Convenience Functions
# =============================================================================

def scrape_taoyuan_listings(max_pages: int = 3) -> List[RawListing]:
    """
    Convenience function to scrape Taoyuan listings from Rakuya.

    Args:
        max_pages: Maximum pages to scrape

    Returns:
        List of RawListing objects
    """
    scraper = ScraperRakuya()
    try:
        return scraper.search_listings(
            region="桃園市",
            max_pages=max_pages
        )
    finally:
        scraper._close_browser()


def test_scraper(num_listings: int = 15) -> List[RawListing]:
    """
    Test the Rakuya scraper by fetching a small number of listings.

    Args:
        num_listings: Target number of listings to fetch

    Returns:
        List of RawListing objects
    """
    scraper = ScraperRakuya()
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
        scraper._close_browser()
