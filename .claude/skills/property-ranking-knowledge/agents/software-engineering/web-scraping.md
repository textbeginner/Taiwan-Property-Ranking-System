# Web Scraping

591.com.tw scraping strategies with anti-bot bypass and rate limiting.

## 591 API Endpoints

```python
# Core URLs
BASE_URL = "https://sale.591.com.tw"
BFF_SEARCH_URL = "https://bff-house.591.com.tw/v1/web/sale/list"
BFF_DETAIL_URL = "https://bff.591.com.tw/v1/house/sale/detail"

# City codes
CITY_CODES = {
    "台北市": 1, "新北市": 3, "桃園市": 6,
    "台中市": 8, "台南市": 15, "高雄市": 17,
}

# Taoyuan district codes
TAOYUAN_DISTRICT_CODES = {
    "桃園區": 73, "中壢區": 67, "平鎮區": 68, "蘆竹區": 79,
    "八德區": 71, "龜山區": 74, "大溪區": 69, "楊梅區": 75,
}
```

## Rate Limiting

```python
RATE_LIMIT_CONFIG = {
    "base_delay_search": 3.0,       # Between search pages
    "base_delay_detail": 5.0,       # Between detail pages
    "jitter_factor": 0.2,           # ±20% randomization
    "max_delay": 30.0,              # Maximum delay
    "cooldown_after_session": 300,  # 5 min after max pages
    "backoff_base": 60,             # Exponential backoff base
    "backoff_max": 3600,            # Max backoff 1 hour
}

def calculate_delay(base: float, jitter: float = 0.2) -> float:
    """Calculate delay with random jitter."""
    import random
    jitter_amount = base * jitter
    return base + random.uniform(-jitter_amount, jitter_amount)


class RateLimiter:
    """Rate limiter with exponential backoff."""

    def __init__(self, config: dict = RATE_LIMIT_CONFIG):
        self.config = config
        self.consecutive_errors = 0
        self.last_request_time = 0

    async def wait(self, request_type: str = "search"):
        """Wait before next request."""
        import asyncio
        import time

        base_delay = self.config[f"base_delay_{request_type}"]

        # Add backoff for errors
        if self.consecutive_errors > 0:
            backoff = min(
                self.config["backoff_base"] * (2 ** self.consecutive_errors),
                self.config["backoff_max"]
            )
            delay = backoff
        else:
            delay = calculate_delay(base_delay, self.config["jitter_factor"])

        # Ensure minimum time between requests
        elapsed = time.time() - self.last_request_time
        if elapsed < delay:
            await asyncio.sleep(delay - elapsed)

        self.last_request_time = time.time()

    def record_success(self):
        self.consecutive_errors = 0

    def record_error(self):
        self.consecutive_errors += 1
```

## Anti-Bot Bypass with curl_cffi

```python
from curl_cffi import requests

class TLSFingerprinter:
    """
    Use curl_cffi to match browser TLS fingerprints.

    591 uses TLS fingerprinting to detect bots.
    curl_cffi impersonates real browser fingerprints.
    """

    IMPERSONATE_OPTIONS = [
        "chrome120",
        "chrome119",
        "edge120",
        "safari17_2_1",
    ]

    def __init__(self):
        self.current_impersonate = 0

    def get_session(self) -> requests.Session:
        """Get session with browser impersonation."""
        impersonate = self.IMPERSONATE_OPTIONS[self.current_impersonate]

        session = requests.Session(
            impersonate=impersonate,
            timeout=30,
        )

        return session

    def rotate_fingerprint(self):
        """Rotate to next browser fingerprint."""
        self.current_impersonate = (
            (self.current_impersonate + 1) % len(self.IMPERSONATE_OPTIONS)
        )


# Usage
fingerprinter = TLSFingerprinter()
session = fingerprinter.get_session()

response = session.get(
    BFF_SEARCH_URL,
    params={"regionid": 6, "shape": 2},
    headers={"User-Agent": USER_AGENTS[0]}
)
```

## Headers and Cookies

```python
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
]

def get_headers(referer: str = None) -> dict:
    """Generate request headers."""
    import random

    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Sec-Ch-Ua": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
        "Sec-Ch-Ua-Mobile": "?0",
        "Sec-Ch-Ua-Platform": '"Windows"',
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-site",
    }

    if referer:
        headers["Referer"] = referer

    return headers


def get_cookies() -> dict:
    """Generate session cookies."""
    import uuid
    import time

    return {
        "T591_TOKEN": str(uuid.uuid4()),
        "urlJumpIp": "6",  # Taoyuan city code
        "_ga": f"GA1.1.{int(time.time())}.{int(time.time())}",
    }
```

## Playwright for Dynamic Content

```python
from playwright.async_api import async_playwright

async def scrape_with_browser(url: str) -> dict:
    """
    Use Playwright for pages with heavy JavaScript.

    When to use:
    - Initial session setup
    - CAPTCHA solving
    - Complex interactions
    """
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--disable-dev-shm-usage",
            ]
        )

        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent=USER_AGENTS[0],
            locale="zh-TW",
        )

        # Block unnecessary resources
        await context.route("**/*.{png,jpg,jpeg,gif,svg}", lambda route: route.abort())
        await context.route("**/*analytics*", lambda route: route.abort())

        page = await context.new_page()

        try:
            await page.goto(url, wait_until="networkidle")

            # Extract data
            content = await page.content()
            data = parse_html(content)

            return data

        finally:
            await browser.close()
```

## Property Fingerprint

```python
import hashlib

def compute_property_fingerprint(listing: dict) -> str:
    """
    Compute fingerprint for duplicate detection.

    Same property may appear with:
    - Different agents
    - Relisted after delisting
    - Different listing IDs
    """
    parts = (
        listing.get("address", "").strip(),
        f"{listing.get('area_ping', 0):.1f}",
        str(listing.get("floor") or ""),
        str(listing.get("total_floors") or ""),
        str(listing.get("rooms") or ""),
    )

    normalized = "|".join(parts).lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]
```

## True Listing Age

```python
from datetime import datetime

def compute_true_listing_age(
    listing_id: str,
    first_seen: datetime,
    historical_db
) -> int:
    """
    Compute true listing age across all listings of same property.

    Algorithm:
    1. Find all listings with same fingerprint
    2. Get earliest first_seen across all
    3. Calculate days from earliest to now

    Example:
    - Property X listed by Agent A on 2024-01-01
    - Relisted by Agent B on 2024-02-03
    - Agent B's listing true age = 34 days (from Jan 1)
    """
    fingerprint = get_fingerprint(listing_id)

    # Find all listings with same fingerprint
    all_listings = historical_db.query(
        "SELECT first_seen FROM listings WHERE fingerprint = ?",
        (fingerprint,)
    )

    if not all_listings:
        return (datetime.now() - first_seen).days

    # Get earliest first_seen
    earliest = min(row["first_seen"] for row in all_listings)
    earliest = datetime.fromisoformat(earliest)

    return (datetime.now() - earliest).days


def urgency_bucket(true_listing_age_days: int) -> str:
    """
    Classify listing urgency.

    0-7 days: FRESH (新上架)
    7-30 days: NORMAL (正常銷售期)
    30-60 days: AGING (開始著急)
    60-90 days: STALE (急售可能)
    90+ days: VERY_STALE (非常急)
    """
    if true_listing_age_days < 7:
        return "FRESH"
    elif true_listing_age_days < 30:
        return "NORMAL"
    elif true_listing_age_days < 60:
        return "AGING"
    elif true_listing_age_days < 90:
        return "STALE"
    else:
        return "VERY_STALE"
```

## Complete Scraper

```python
import asyncio
from dataclasses import dataclass
from typing import AsyncGenerator

@dataclass
class ScraperConfig:
    city_code: int = 6  # Taoyuan
    districts: list[int] = None
    price_range: str = "100$_1000$"
    building_type: int = 2  # 大樓
    rooms: str = "3,4,5"
    max_pages: int = 100


class Scraper591:
    def __init__(self, config: ScraperConfig):
        self.config = config
        self.rate_limiter = RateLimiter()
        self.fingerprinter = TLSFingerprinter()
        self.session = None

    async def __aenter__(self):
        self.session = self.fingerprinter.get_session()
        return self

    async def __aexit__(self, *args):
        self.session.close()

    async def search_listings(self) -> AsyncGenerator[dict, None]:
        """Search and yield listings."""
        page = 1

        while page <= self.config.max_pages:
            await self.rate_limiter.wait("search")

            try:
                params = {
                    "regionid": self.config.city_code,
                    "section": ",".join(map(str, self.config.districts or [])),
                    "price": self.config.price_range,
                    "shape": self.config.building_type,
                    "pattern": self.config.rooms,
                    "firstRow": (page - 1) * 30,
                    "totalRows": 30,
                }

                response = self.session.get(
                    BFF_SEARCH_URL,
                    params=params,
                    headers=get_headers(BASE_URL),
                )

                if response.status_code == 200:
                    data = response.json()
                    listings = data.get("data", {}).get("list", [])

                    if not listings:
                        break

                    for listing in listings:
                        yield listing

                    self.rate_limiter.record_success()
                    page += 1
                else:
                    self.rate_limiter.record_error()
                    if self.rate_limiter.consecutive_errors > 5:
                        break

            except Exception as e:
                self.rate_limiter.record_error()
                continue

    async def get_detail(self, listing_id: str) -> dict:
        """Get listing detail."""
        await self.rate_limiter.wait("detail")

        response = self.session.get(
            f"{BFF_DETAIL_URL}?id={listing_id}",
            headers=get_headers(f"{BASE_URL}/sale/{listing_id}"),
        )

        if response.status_code == 200:
            self.rate_limiter.record_success()
            return response.json().get("data", {})

        self.rate_limiter.record_error()
        return {}


# Usage
async def main():
    config = ScraperConfig(
        city_code=6,
        districts=[73, 67],  # 桃園區, 中壢區
    )

    async with Scraper591(config) as scraper:
        async for listing in scraper.search_listings():
            detail = await scraper.get_detail(listing["id"])
            process_listing(listing, detail)
```

## Error Handling

```python
class ScrapingError(Exception):
    """Base scraping error."""
    pass

class RateLimitedError(ScrapingError):
    """Rate limited by server."""
    pass

class BlockedError(ScrapingError):
    """IP or fingerprint blocked."""
    pass

def handle_response(response) -> dict:
    """Handle response with error detection."""
    if response.status_code == 429:
        raise RateLimitedError("Rate limited")

    if response.status_code == 403:
        raise BlockedError("Access denied - possible fingerprint detection")

    if response.status_code != 200:
        raise ScrapingError(f"HTTP {response.status_code}")

    data = response.json()

    if data.get("status") != 1:
        raise ScrapingError(f"API error: {data.get('message')}")

    return data
```

## Related Topics

- `python-best-practices.md` - Async patterns
- `api-design.md` - Data models
