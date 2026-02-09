"""
樂居 (leju.com.tw) scraper implementation.

This scraper uses Playwright for browser automation.
Leju aggregates listings from multiple platforms (信義房屋, etc.)

URL Pattern:
- List: https://www.leju.com.tw/object_list?city_code=H&post_codes=330
- Detail: https://www.leju.com.tw/sales/{listing_id}

City codes: A=台北市, F=新北市, H=桃園市, B=台中市, etc.

NOTE: Leju has aggressive Cloudflare protection that may block automated
scraping. The scraper may need to be run with visible browser (headless=False)
or require manual Cloudflare verification pass. Consider using curl_cffi
with TLS fingerprinting as an alternative approach.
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

PLATFORM_NAME = "leju"
BASE_URL = "https://www.leju.com.tw"

# City codes for Leju
CITY_CODES = {
    "台北市": "A",
    "新北市": "F",
    "桃園市": "H",
    "台中市": "B",
    "台南市": "D",
    "高雄市": "E",
    "新竹市": "O",
    "新竹縣": "J",
    "基隆市": "C",
    "苗栗縣": "K",
    "彰化縣": "N",
    "南投縣": "M",
    "雲林縣": "P",
    "嘉義市": "I",
    "嘉義縣": "Q",
    "屏東縣": "T",
    "宜蘭縣": "G",
    "花蓮縣": "U",
    "台東縣": "V",
    "澎湖縣": "X",
    "金門縣": "W",
    "連江縣": "Z",
}

# District postal codes for Taoyuan
TAOYUAN_DISTRICTS = {
    "桃園區": "330",
    "中壢區": "320",
    "平鎮區": "324",
    "龍潭區": "325",
    "楊梅區": "326",
    "新屋區": "327",
    "觀音區": "328",
    "龜山區": "333",
    "八德區": "334",
    "大溪區": "335",
    "復興區": "336",
    "大園區": "337",
    "蘆竹區": "338",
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
    "店面大樓": "其他",
    "店面透天": "透天厝",
}


# =============================================================================
# Playwright-based Scraper Implementation
# =============================================================================

class ScraperLeju(BaseScraper):
    """
    樂居 scraper using Playwright for browser automation.

    Features:
    - Aggregated listings from multiple platforms
    - DOM extraction after page render
    - Automatic rate limiting with jitter
    - Full raw data preservation
    """

    def __init__(self, config: Optional[ScraperConfig] = None):
        """
        Initialize the Leju scraper.

        Args:
            config: Scraper configuration (uses defaults if None)
        """
        super().__init__(config)
        self._platform_name = PLATFORM_NAME
        self._reliability = PLATFORM_RELIABILITY.get(PLATFORM_NAME, 0.80)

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

            logger.info("Playwright browser initialized for Leju scraper")

        except ImportError:
            raise ScrapingError("Playwright is required for Leju scraper. Install with: pip install playwright")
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
        district: Optional[str] = "桃園區",
        filters: Optional[Dict[str, Any]] = None,
        max_pages: int = 2
    ) -> List[RawListing]:
        """
        Search for listings in the specified region.

        Args:
            region: Region name (e.g., "桃園市")
            district: Optional district name (e.g., "桃園區")
            filters: Optional filter parameters
            max_pages: Maximum number of result pages to fetch

        Returns:
            List of RawListing objects
        """
        filters = filters or {}
        listings = []

        # Get city code
        city_code = CITY_CODES.get(region, "H")  # Default to Taoyuan

        # Get district postal code - default to Taoyuan district for better results
        post_code = TAOYUAN_DISTRICTS.get(district, "330")

        self._ensure_browser()

        for page_num in range(1, max_pages + 1):
            # Apply rate limiting
            self.rate_limiter.wait(PLATFORM_NAME, "search")

            try:
                # Build URL with parameters - always include post_code for better results
                url = f"{BASE_URL}/object_list?city_code={city_code}&post_codes={post_code}"
                if page_num > 1:
                    url += f"&page={page_num}"

                logger.info(f"Fetching page {page_num} from Leju: {url}")

                # Navigate to page with longer timeout
                self._page.goto(url, wait_until="domcontentloaded", timeout=60000)

                # Wait for page to fully render
                self._page.wait_for_timeout(3000)

                # Click "看物件" button if present
                try:
                    see_listings_btn = self._page.query_selector("button:has-text('看物件')")
                    if see_listings_btn:
                        see_listings_btn.click()
                        self._page.wait_for_timeout(3000)  # Wait for content to load
                except Exception as e:
                    logger.debug(f"No '看物件' button found or error clicking: {e}")

                # Wait for listings to load
                try:
                    self._page.wait_for_selector("a[href^='/sales/']", timeout=15000)
                except Exception:
                    # Try waiting for any listing content
                    logger.debug("Waiting additional time for listings to load...")
                    self._page.wait_for_timeout(5000)

                # Extract listings from DOM
                page_listings = self._extract_listings_from_dom()

                if not page_listings:
                    logger.info(f"No more listings found at page {page_num}")
                    break

                listings.extend(page_listings)
                self.rate_limiter.record_success(PLATFORM_NAME)

                logger.info(f"Page {page_num}: found {len(page_listings)} listings")

            except Exception as e:
                logger.error(f"Error fetching page {page_num}: {e}")
                self.rate_limiter.record_error(PLATFORM_NAME)
                break

        logger.info(f"Scraped {len(listings)} total listings from Leju")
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
            const links = document.querySelectorAll('a[href^="/sales/"]');
            const listings = [];
            const seen = new Set();

            links.forEach((link) => {
                const href = link.getAttribute('href');
                if (!href || seen.has(href)) return;
                seen.add(href);

                // Extract listing ID from URL
                const match = href.match(/\\/sales\\/([A-Z0-9]+)/);
                if (!match) return;
                const listingId = match[1];

                // Get the card container
                const card = link.closest('a');
                if (!card) return;

                // Extract title
                const titleEl = card.querySelector('h3');
                const title = titleEl?.textContent?.trim() || '';

                // Extract price
                const priceText = card.textContent || '';
                let priceWan = null;

                // Match patterns like "6,580萬" or "1.35億"
                const wanMatch = priceText.match(/([\\d,]+)萬/);
                const yiMatch = priceText.match(/([\\d.]+)億/);

                if (yiMatch) {
                    priceWan = parseFloat(yiMatch[1]) * 10000;
                } else if (wanMatch) {
                    priceWan = parseFloat(wanMatch[1].replace(/,/g, ''));
                }

                // Extract area
                let areaPing = null;
                const areaMatch = priceText.match(/([\\d.]+)坪/);
                if (areaMatch) {
                    areaPing = parseFloat(areaMatch[1]);
                }

                // Extract building age
                let buildingAge = null;
                const ageMatch = priceText.match(/([\\d.]+)年/);
                if (ageMatch) {
                    buildingAge = parseFloat(ageMatch[1]);
                }

                // Extract room layout
                let rooms = null, halls = null, bathrooms = null;
                const layoutMatch = priceText.match(/(\\d+)房(\\d+)廳(\\d+)衛/);
                if (layoutMatch) {
                    rooms = parseInt(layoutMatch[1]);
                    halls = parseInt(layoutMatch[2]);
                    bathrooms = parseInt(layoutMatch[3]);
                }

                // Extract floor
                let floor = null, totalFloors = null;
                const floorMatch = priceText.match(/(\\d+)\\/(\\d+)樓/);
                if (floorMatch) {
                    floor = parseInt(floorMatch[1]);
                    totalFloors = parseInt(floorMatch[2]);
                }

                // Extract building type from title
                let buildingType = '其他';
                if (title.includes('大樓')) buildingType = '大樓';
                else if (title.includes('公寓')) buildingType = '公寓';
                else if (title.includes('透天')) buildingType = '透天';
                else if (title.includes('別墅')) buildingType = '別墅';
                else if (title.includes('華廈')) buildingType = '華廈';
                else if (title.includes('店面')) buildingType = '店面';

                // Extract district from visible text
                let district = null;
                const districtMatch = priceText.match(/(桃園區|中壢區|平鎮區|龍潭區|楊梅區|新屋區|觀音區|龜山區|八德區|大溪區|復興區|大園區|蘆竹區)/);
                if (districtMatch) {
                    district = districtMatch[1];
                }

                // NEW: Extract cover photo URL
                let coverPhotoUrl = null;
                const imgEl = card.querySelector('img');
                if (imgEl) {
                    coverPhotoUrl = imgEl.src || imgEl.getAttribute('data-src');
                }

                // NEW: Check for parking info in text
                let hasParking = null;
                let parkingType = null;
                if (priceText.includes('車位') || priceText.includes('停車')) {
                    hasParking = true;
                    if (priceText.includes('坡道')) parkingType = '坡道平面';
                    else if (priceText.includes('機械')) parkingType = '機械式';
                    else if (priceText.includes('平面')) parkingType = '平面式';
                }

                if (priceWan && areaPing) {
                    listings.push({
                        listingId,
                        title,
                        priceWan,
                        areaPing,
                        buildingAge: buildingAge ? Math.round(buildingAge) : null,
                        rooms,
                        halls,
                        bathrooms,
                        floor,
                        totalFloors,
                        buildingType,
                        district,
                        link: href,
                        coverPhotoUrl,
                        hasParking,
                        parkingType
                    });
                }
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
            listing_id = item.get("listingId", "")
            if not listing_id:
                return None

            price_wan = item.get("priceWan")
            area_ping = item.get("areaPing")

            if not price_wan or price_wan <= 0 or not area_ping or area_ping <= 0:
                return None

            # Map building type
            raw_type = item.get("buildingType", "其他")
            building_type = BUILDING_TYPE_MAP.get(raw_type, "其他")

            # Build listing URL
            link = item.get("link", "")
            if link and not link.startswith("http"):
                listing_url = f"{BASE_URL}{link}"
            else:
                listing_url = link or f"{BASE_URL}/sales/{listing_id}"

            # Extract community name from title
            title = item.get("title", "")
            raw_community = title

            # Create raw JSON
            raw_json = json.dumps(item, ensure_ascii=False)

            return RawListing(
                source_platform=PLATFORM_NAME,
                source_listing_id=listing_id,
                raw_address=None,  # Not available in list view
                raw_community=raw_community,
                district=item.get("district"),
                asking_price_wan=price_wan,
                building_area_ping=area_ping,
                building_age_years=item.get("buildingAge"),
                floor=item.get("floor"),
                total_floors=item.get("totalFloors"),
                rooms=item.get("rooms"),
                halls=item.get("halls"),
                bathrooms=item.get("bathrooms"),
                building_type=building_type,
                listing_url=listing_url,
                listing_title=title,  # NEW
                cover_photo_url=item.get("coverPhotoUrl"),  # NEW
                photos_count=1 if item.get("coverPhotoUrl") else 0,
                agent_name=None,
                has_parking=item.get("hasParking"),  # NEW
                parking_type=item.get("parkingType"),  # NEW
                raw_data_json=raw_json,
                scraped_at=datetime.now(),
            )

        except Exception as e:
            logger.warning(f"Failed to parse DOM item {item.get('listingId', 'unknown')}: {e}")
            return None

    def get_detail(self, listing_id: str) -> Optional[RawListing]:
        """
        Get detailed information for a specific listing.

        Args:
            listing_id: Leju listing ID

        Returns:
            RawListing with full details, or None if not found
        """
        self._ensure_browser()

        # Apply rate limiting
        self.rate_limiter.wait(PLATFORM_NAME, "detail")

        try:
            url = f"{BASE_URL}/sales/{listing_id}"

            self._page.goto(url, wait_until="networkidle", timeout=30000)

            # Extract detailed information
            detail_script = """
            () => {
                const result = {};

                // Title
                const titleEl = document.querySelector('h1');
                result.title = titleEl?.textContent?.trim();

                // Address/Road
                const roadEl = document.querySelector('[class*="路段"]');
                result.road = roadEl?.textContent?.replace('路段：', '').trim();

                // Price
                const priceText = document.body.textContent;
                const wanMatch = priceText.match(/總價[\\s\\S]*?([\\d,]+)萬/);
                if (wanMatch) {
                    result.priceWan = parseFloat(wanMatch[1].replace(/,/g, ''));
                }

                // Area
                const areaMatch = priceText.match(/總坪[\\s\\S]*?([\\d.]+)坪/);
                if (areaMatch) {
                    result.areaPing = parseFloat(areaMatch[1]);
                }

                // Building age
                const ageMatch = priceText.match(/屋齡[\\s\\S]*?([\\d.]+)年/);
                if (ageMatch) {
                    result.buildingAge = Math.round(parseFloat(ageMatch[1]));
                }

                // Floor
                const floorMatch = priceText.match(/樓層[\\s\\S]*?(\\d+)(?:~\\d+)?\\/(\\d+)樓/);
                if (floorMatch) {
                    result.floor = parseInt(floorMatch[1]);
                    result.totalFloors = parseInt(floorMatch[2]);
                }

                // Room layout
                const layoutMatch = priceText.match(/(\\d+)房(\\d+)廳(\\d+)衛/);
                if (layoutMatch) {
                    result.rooms = parseInt(layoutMatch[1]);
                    result.halls = parseInt(layoutMatch[2]);
                    result.bathrooms = parseInt(layoutMatch[3]);
                }

                // Building type
                const typeMatch = priceText.match(/型態[\\s\\S]*?(大樓|公寓|透天|別墅|華廈|套房|店面)/);
                if (typeMatch) {
                    result.buildingType = typeMatch[1];
                }

                // NEW: Cover photo URL
                const mainImg = document.querySelector('img[class*="main"], img[class*="cover"], .gallery img, .photo img');
                result.coverPhotoUrl = mainImg?.src || mainImg?.getAttribute('data-src');

                // NEW: Parking info
                result.hasParking = priceText.includes('車位') || priceText.includes('停車');
                if (result.hasParking) {
                    if (priceText.includes('坡道')) result.parkingType = '坡道平面';
                    else if (priceText.includes('機械')) result.parkingType = '機械式';
                    else if (priceText.includes('平面')) result.parkingType = '平面式';
                }

                // NEW: Property description
                const descEl = document.querySelector('[class*="desc"], [class*="feature"], [class*="介紹"]');
                result.propertyDescription = descEl?.textContent?.trim()?.substring(0, 2000);

                // NEW: Agent info
                const agentEl = document.querySelector('[class*="agent"], [class*="仲介"], [class*="經紀"]');
                if (agentEl) {
                    result.agentName = agentEl.querySelector('[class*="name"]')?.textContent?.trim();
                    result.agentCompany = agentEl.querySelector('[class*="company"], [class*="品牌"]')?.textContent?.trim();
                    result.agentPhone = agentEl.querySelector('[class*="phone"], [class*="電話"]')?.textContent?.trim();
                }

                return result;
            }
            """

            detail = self._page.evaluate(detail_script)

            if not detail.get("priceWan") or not detail.get("areaPing"):
                return None

            building_type = BUILDING_TYPE_MAP.get(detail.get("buildingType", "其他"), "其他")

            return RawListing(
                source_platform=PLATFORM_NAME,
                source_listing_id=listing_id,
                raw_address=detail.get("road"),
                raw_community=detail.get("title"),
                district=None,
                asking_price_wan=detail.get("priceWan"),
                building_area_ping=detail.get("areaPing"),
                building_age_years=detail.get("buildingAge"),
                floor=detail.get("floor"),
                total_floors=detail.get("totalFloors"),
                rooms=detail.get("rooms"),
                halls=detail.get("halls"),
                bathrooms=detail.get("bathrooms"),
                building_type=building_type,
                listing_url=url,
                listing_title=detail.get("title"),  # NEW
                cover_photo_url=detail.get("coverPhotoUrl"),  # NEW
                photos_count=1 if detail.get("coverPhotoUrl") else 0,
                agent_name=detail.get("agentName"),  # NEW
                agent_company=detail.get("agentCompany"),  # NEW
                agent_phone=detail.get("agentPhone"),  # NEW
                has_parking=detail.get("hasParking"),  # NEW
                parking_type=detail.get("parkingType"),  # NEW
                property_description=detail.get("propertyDescription"),  # NEW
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
    Convenience function to scrape Taoyuan listings from Leju.

    Args:
        max_pages: Maximum pages to scrape

    Returns:
        List of RawListing objects
    """
    scraper = ScraperLeju()
    try:
        return scraper.search_listings(
            region="桃園市",
            max_pages=max_pages
        )
    finally:
        scraper._close_browser()


def test_scraper(num_listings: int = 15) -> List[RawListing]:
    """
    Test the Leju scraper by fetching a small number of listings.

    Args:
        num_listings: Target number of listings to fetch

    Returns:
        List of RawListing objects
    """
    scraper = ScraperLeju()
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
