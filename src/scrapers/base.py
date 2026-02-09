"""
Base classes and interfaces for property scrapers.

This module defines the core abstractions that all platform-specific
scrapers must implement, ensuring consistent data structures across
all data sources.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any, Protocol
from enum import Enum
import json


# =============================================================================
# Constants
# =============================================================================

# Platform reliability scores (used for Bayesian price reconciliation)
PLATFORM_RELIABILITY: Dict[str, float] = {
    "591": 0.90,      # Primary source, most comprehensive
    "rakuya": 0.85,   # Multi-agent aggregator
    "leju": 0.80,     # Analytics platform
    "houseprice": 0.75,  # Price comparison focus
    "housefun": 0.70,    # Media platform
}

# Unit conversion constants
PING_TO_SQM = 3.30579  # 1坪 = 3.30579 m²
WAN = 10000            # 1萬 = 10,000 TWD

# Rate limiting defaults
DEFAULT_DELAY_SEARCH = 3.0   # seconds
DEFAULT_DELAY_DETAIL = 5.0   # seconds
DEFAULT_JITTER_FACTOR = 0.2  # ±20%


class BuildingType(Enum):
    """Taiwan building type classifications."""
    APARTMENT = "公寓"
    BUILDING = "電梯大樓"
    TOWNHOUSE = "透天厝"
    VILLA = "別墅"
    SUITE = "套房"
    OTHER = "其他"


class UrgencyTier(Enum):
    """Listing urgency classification based on days on market."""
    FRESH = "fresh"           # 0-7 days
    NORMAL = "normal"         # 7-30 days
    AGING = "aging"           # 30-60 days
    STALE = "stale"           # 60-90 days
    VERY_STALE = "very_stale" # 90+ days


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class RawListing:
    """
    Platform-agnostic raw listing structure.

    This is the canonical format that all scrapers must produce.
    The raw_data_json field preserves all platform-specific data
    that may not map to standard fields.

    Attributes:
        source_platform: Platform identifier ("591", "rakuya", etc.)
        source_listing_id: Platform-specific unique listing ID
        raw_address: Original address text from platform
        raw_community: Original community/development name (if available)
        asking_price_wan: Price in 萬 (10,000 TWD units)
        building_area_ping: Total building area in 坪
        building_age_years: Age of building in years (if available)
        floor: Current floor number (if available)
        total_floors: Total floors in building (if available)
        rooms: Number of rooms/bedrooms (if available)
        building_type: Type of building (if available)
        lat: Latitude coordinate (if available)
        lon: Longitude coordinate (if available)
        raw_data_json: Complete original response as JSON string
        scraped_at: Timestamp when data was scraped
        listing_url: Direct URL to the listing page
        listing_title: Listing advertisement title
        cover_photo_url: URL of the cover/main photo
        photos_count: Number of photos available
        agent_name: Name of listing agent (if available)
        agent_verified: Whether agent is verified on platform
        agent_company: Agent's company/brand name (e.g., "永慶不動產")
        agent_brokerage: Licensed brokerage name (經紀業)
        agent_branch: Branch office name (分公司/加盟店)
        agent_phone: Agent's contact phone number
        has_parking: Whether parking space is included
        parking_type: Type of parking (e.g., "坡道平面", "機械式")
        parking_price_wan: Parking space price in 萬 (if separate)
        property_description: Property features/description text
    """
    # Required fields
    source_platform: str
    source_listing_id: str
    asking_price_wan: float
    building_area_ping: float
    raw_data_json: str
    scraped_at: datetime

    # Address fields
    raw_address: str = ""
    raw_community: Optional[str] = None
    district: Optional[str] = None

    # Property attributes (optional)
    building_age_years: Optional[int] = None
    floor: Optional[int] = None
    total_floors: Optional[int] = None
    rooms: Optional[int] = None
    halls: Optional[int] = None
    bathrooms: Optional[int] = None
    building_type: Optional[str] = None

    # Geolocation (optional)
    lat: Optional[float] = None
    lon: Optional[float] = None

    # Listing metadata
    listing_url: Optional[str] = None
    listing_title: Optional[str] = None
    cover_photo_url: Optional[str] = None
    photos_count: int = 0
    agent_name: Optional[str] = None
    agent_verified: bool = False
    has_floor_plan: bool = False

    # Agent company details (for inference/deduplication)
    agent_company: Optional[str] = None      # Brand name (e.g., "永慶不動產")
    agent_brokerage: Optional[str] = None    # Licensed brokerage (經紀業)
    agent_branch: Optional[str] = None       # Branch office (分公司/加盟店)
    agent_phone: Optional[str] = None        # Contact phone number

    # Parking information
    has_parking: Optional[bool] = None
    parking_type: Optional[str] = None       # e.g., "坡道平面", "機械式", "塔式"
    parking_price_wan: Optional[float] = None

    # Property description
    property_description: Optional[str] = None

    # Derived fields (computed after scraping)
    price_per_ping: Optional[float] = None

    def __post_init__(self):
        """Compute derived fields after initialization."""
        if self.building_area_ping > 0:
            self.price_per_ping = self.asking_price_wan / self.building_area_ping

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "source_platform": self.source_platform,
            "source_listing_id": self.source_listing_id,
            "raw_address": self.raw_address,
            "raw_community": self.raw_community,
            "district": self.district,
            "asking_price_wan": self.asking_price_wan,
            "building_area_ping": self.building_area_ping,
            "building_age_years": self.building_age_years,
            "floor": self.floor,
            "total_floors": self.total_floors,
            "rooms": self.rooms,
            "halls": self.halls,
            "bathrooms": self.bathrooms,
            "building_type": self.building_type,
            "lat": self.lat,
            "lon": self.lon,
            "listing_url": self.listing_url,
            "listing_title": self.listing_title,
            "cover_photo_url": self.cover_photo_url,
            "photos_count": self.photos_count,
            "agent_name": self.agent_name,
            "agent_verified": self.agent_verified,
            "has_floor_plan": self.has_floor_plan,
            "agent_company": self.agent_company,
            "agent_brokerage": self.agent_brokerage,
            "agent_branch": self.agent_branch,
            "agent_phone": self.agent_phone,
            "has_parking": self.has_parking,
            "parking_type": self.parking_type,
            "parking_price_wan": self.parking_price_wan,
            "property_description": self.property_description,
            "price_per_ping": self.price_per_ping,
            "scraped_at": self.scraped_at.isoformat(),
            "raw_data_json": self.raw_data_json,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RawListing":
        """Create RawListing from dictionary."""
        scraped_at = data.get("scraped_at")
        if isinstance(scraped_at, str):
            scraped_at = datetime.fromisoformat(scraped_at)

        return cls(
            source_platform=data["source_platform"],
            source_listing_id=data["source_listing_id"],
            raw_address=data.get("raw_address", ""),
            raw_community=data.get("raw_community"),
            district=data.get("district"),
            asking_price_wan=data["asking_price_wan"],
            building_area_ping=data["building_area_ping"],
            building_age_years=data.get("building_age_years"),
            floor=data.get("floor"),
            total_floors=data.get("total_floors"),
            rooms=data.get("rooms"),
            halls=data.get("halls"),
            bathrooms=data.get("bathrooms"),
            building_type=data.get("building_type"),
            lat=data.get("lat"),
            lon=data.get("lon"),
            listing_url=data.get("listing_url"),
            listing_title=data.get("listing_title"),
            cover_photo_url=data.get("cover_photo_url"),
            photos_count=data.get("photos_count", 0),
            agent_name=data.get("agent_name"),
            agent_verified=data.get("agent_verified", False),
            has_floor_plan=data.get("has_floor_plan", False),
            agent_company=data.get("agent_company"),
            agent_brokerage=data.get("agent_brokerage"),
            agent_branch=data.get("agent_branch"),
            agent_phone=data.get("agent_phone"),
            has_parking=data.get("has_parking"),
            parking_type=data.get("parking_type"),
            parking_price_wan=data.get("parking_price_wan"),
            property_description=data.get("property_description"),
            raw_data_json=data.get("raw_data_json", "{}"),
            scraped_at=scraped_at or datetime.now(),
        )

    def get_field_availability_mask(self) -> int:
        """
        Compute a bitmask indicating which fields are available.

        Bit positions:
            0: address
            1: community
            2: area
            3: floor
            4: total_floors
            5: rooms
            6: building_age
            7: lat/lon
            8: building_type
            9: agent_info
            10: listing_title
            11: cover_photo
            12: agent_company_details (company/brokerage/branch)
            13: parking_info
            14: property_description
            15: agent_phone

        Returns:
            Integer bitmask
        """
        mask = 0
        if self.raw_address:
            mask |= (1 << 0)
        if self.raw_community:
            mask |= (1 << 1)
        if self.building_area_ping > 0:
            mask |= (1 << 2)
        if self.floor is not None:
            mask |= (1 << 3)
        if self.total_floors is not None:
            mask |= (1 << 4)
        if self.rooms is not None:
            mask |= (1 << 5)
        if self.building_age_years is not None:
            mask |= (1 << 6)
        if self.lat is not None and self.lon is not None:
            mask |= (1 << 7)
        if self.building_type:
            mask |= (1 << 8)
        if self.agent_name:
            mask |= (1 << 9)
        if self.listing_title:
            mask |= (1 << 10)
        if self.cover_photo_url:
            mask |= (1 << 11)
        if self.agent_company or self.agent_brokerage or self.agent_branch:
            mask |= (1 << 12)
        if self.has_parking is not None:
            mask |= (1 << 13)
        if self.property_description:
            mask |= (1 << 14)
        if self.agent_phone:
            mask |= (1 << 15)
        return mask


@dataclass
class ScraperConfig:
    """
    Configuration for scraper behavior.

    Attributes:
        base_delay_search: Base delay between search requests (seconds)
        base_delay_detail: Base delay between detail requests (seconds)
        jitter_factor: Random jitter factor (±percentage)
        max_retries: Maximum number of retry attempts
        timeout: Request timeout in seconds
        max_pages: Maximum number of search result pages to scrape
        user_agent: Custom user agent string (if None, uses default)
    """
    base_delay_search: float = DEFAULT_DELAY_SEARCH
    base_delay_detail: float = DEFAULT_DELAY_DETAIL
    jitter_factor: float = DEFAULT_JITTER_FACTOR
    max_retries: int = 5
    timeout: float = 30.0
    max_pages: int = 10
    user_agent: Optional[str] = None

    # Platform-specific overrides
    platform_overrides: Dict[str, Dict[str, float]] = field(default_factory=lambda: {
        "591": {"base_delay_search": 3.0, "base_delay_detail": 5.0},
        "rakuya": {"base_delay_search": 4.0, "base_delay_detail": 6.0},
        "leju": {"base_delay_search": 3.5, "base_delay_detail": 5.5},
        "houseprice": {"base_delay_search": 2.0, "base_delay_detail": 4.0},
        "housefun": {"base_delay_search": 5.0, "base_delay_detail": 8.0},
    })

    def get_delay(self, platform: str, request_type: str = "search") -> float:
        """Get the delay for a specific platform and request type."""
        overrides = self.platform_overrides.get(platform, {})
        if request_type == "search":
            return overrides.get("base_delay_search", self.base_delay_search)
        else:
            return overrides.get("base_delay_detail", self.base_delay_detail)


# =============================================================================
# Scraper Protocol / Interface
# =============================================================================

class IPropertyScraper(Protocol):
    """
    Protocol defining the interface for all property scrapers.

    All platform-specific scrapers must implement these methods
    to ensure consistent behavior across the system.
    """

    def search_listings(
        self,
        region: str,
        filters: Dict[str, Any],
        max_pages: int = 10
    ) -> List[RawListing]:
        """
        Search for listings matching the given criteria.

        Args:
            region: Region/city to search (e.g., "桃園市")
            filters: Platform-specific filter parameters
            max_pages: Maximum number of result pages to fetch

        Returns:
            List of RawListing objects from search results
        """
        ...

    def get_detail(self, listing_id: str) -> Optional[RawListing]:
        """
        Get detailed information for a specific listing.

        Args:
            listing_id: Platform-specific listing ID

        Returns:
            RawListing with full details, or None if not found
        """
        ...

    def get_platform_name(self) -> str:
        """
        Get the platform identifier.

        Returns:
            Platform name (e.g., "591", "rakuya")
        """
        ...

    def get_base_reliability(self) -> float:
        """
        Get the platform's base reliability score.

        Returns:
            Reliability score between 0.0 and 1.0
        """
        ...


# =============================================================================
# Base Scraper Implementation
# =============================================================================

class BaseScraper(ABC):
    """
    Abstract base class for all property scrapers.

    Provides common functionality like rate limiting integration,
    error handling, and logging. Subclasses must implement the
    platform-specific scraping logic.
    """

    def __init__(self, config: Optional[ScraperConfig] = None):
        """
        Initialize the scraper.

        Args:
            config: Scraper configuration (uses defaults if None)
        """
        self.config = config or ScraperConfig()
        self._platform_name: str = ""
        self._reliability: float = 0.0

    @abstractmethod
    def search_listings(
        self,
        region: str,
        filters: Dict[str, Any],
        max_pages: int = 10
    ) -> List[RawListing]:
        """Search for listings matching criteria."""
        pass

    @abstractmethod
    def get_detail(self, listing_id: str) -> Optional[RawListing]:
        """Get detailed listing information."""
        pass

    def get_platform_name(self) -> str:
        """Get platform identifier."""
        return self._platform_name

    def get_base_reliability(self) -> float:
        """Get platform reliability score."""
        return self._reliability

    def _create_raw_listing(
        self,
        listing_id: str,
        data: Dict[str, Any],
        raw_json: str
    ) -> RawListing:
        """
        Helper method to create a RawListing from scraped data.

        Args:
            listing_id: Platform-specific listing ID
            data: Parsed data dictionary
            raw_json: Original JSON response string

        Returns:
            RawListing instance
        """
        return RawListing(
            source_platform=self._platform_name,
            source_listing_id=listing_id,
            raw_address=data.get("address", ""),
            raw_community=data.get("community"),
            district=data.get("district"),
            asking_price_wan=data.get("price_wan", 0),
            building_area_ping=data.get("area_ping", 0),
            building_age_years=data.get("age_years"),
            floor=data.get("floor"),
            total_floors=data.get("total_floors"),
            rooms=data.get("rooms"),
            halls=data.get("halls"),
            bathrooms=data.get("bathrooms"),
            building_type=data.get("building_type"),
            lat=data.get("lat"),
            lon=data.get("lon"),
            listing_url=data.get("url"),
            listing_title=data.get("listing_title"),
            cover_photo_url=data.get("cover_photo_url"),
            photos_count=data.get("photos_count", 0),
            agent_name=data.get("agent_name"),
            agent_verified=data.get("agent_verified", False),
            has_floor_plan=data.get("has_floor_plan", False),
            agent_company=data.get("agent_company"),
            agent_brokerage=data.get("agent_brokerage"),
            agent_branch=data.get("agent_branch"),
            agent_phone=data.get("agent_phone"),
            has_parking=data.get("has_parking"),
            parking_type=data.get("parking_type"),
            parking_price_wan=data.get("parking_price_wan"),
            property_description=data.get("property_description"),
            raw_data_json=raw_json,
            scraped_at=datetime.now(),
        )


# =============================================================================
# Exceptions
# =============================================================================

class ScrapingError(Exception):
    """Base exception for scraping errors."""
    pass


class RateLimitedError(ScrapingError):
    """Raised when rate limited by the target server."""
    def __init__(self, message: str = "Rate limited", retry_after: Optional[int] = None):
        super().__init__(message)
        self.retry_after = retry_after


class BlockedError(ScrapingError):
    """Raised when blocked by anti-bot measures."""
    pass


class CaptchaRequiredError(ScrapingError):
    """Raised when a CAPTCHA challenge is detected."""
    pass


class ParseError(ScrapingError):
    """Raised when response parsing fails."""
    def __init__(self, message: str, field: Optional[str] = None, raw_value: Optional[str] = None):
        super().__init__(message)
        self.field = field
        self.raw_value = raw_value


class PlatformMaintenanceError(ScrapingError):
    """Raised when platform is under maintenance."""
    pass
