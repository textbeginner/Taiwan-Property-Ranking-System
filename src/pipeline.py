"""
Unified Data Pipeline Orchestrator.

This module provides a comprehensive data pipeline that:
1. Orchestrates multi-platform scraping
2. Stores raw data in the database
3. Runs deduplication and creates canonical properties
4. Executes inference for address resolution and community matching
5. Tracks scraping sessions and generates reports

Usage:
    from src.pipeline import DataPipeline

    pipeline = DataPipeline()
    result = pipeline.run_full_pipeline(max_pages_per_platform=3)
    print(result.summary())
"""

import json
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path

from sqlalchemy.orm import Session
from sqlalchemy import func

from src.database.models import (
    SourceListing, CanonicalProperty, ScrapingSession,
    InferenceAuditTrail, get_session, init_database, get_database_path
)
from src.scrapers.base import RawListing, BaseScraper
from src.scrapers.rate_limiter import RateLimiter, RateLimitConfig, CircuitBreaker
from src.deduplication import (
    DeduplicationEngine, generate_fingerprints, reconcile_prices,
    PLATFORM_RELIABILITY
)

logger = logging.getLogger(__name__)


# =============================================================================
# Pipeline Configuration
# =============================================================================

@dataclass
class PipelineConfig:
    """Configuration for the data pipeline."""

    # Database
    database_name: str = "listings_multi.db"
    db_path: Optional[str] = None  # Alias for compatibility

    # Scraping
    max_pages_per_platform: int = 5
    target_platforms: List[str] = field(default_factory=lambda: [
        "591", "rakuya", "houseprice", "housefun"
    ])  # Note: leju excluded by default due to Cloudflare blocks
    platforms: Optional[List[str]] = None  # Alias for target_platforms

    # Rate limiting
    enable_rate_limiting: bool = True
    cooldown_between_platforms: float = 30.0  # seconds

    # Circuit breaker
    enable_circuit_breaker: bool = True
    max_consecutive_errors: int = 5

    # Deduplication
    run_deduplication: bool = True
    match_tier: str = "strong"  # strong, medium, weak

    # Inference
    run_inference: bool = True

    # Regions
    target_region: str = "桃園市"
    target_districts: Optional[List[str]] = None  # None = all districts

    # Logging
    log_level: str = "INFO"
    save_session_log: bool = True

    def __post_init__(self):
        """Handle alias fields after initialization."""
        # Handle db_path alias
        if self.db_path:
            # Extract just the filename if it's a full path
            self.database_name = Path(self.db_path).name

        # Handle platforms alias
        if self.platforms:
            self.target_platforms = self.platforms


@dataclass
class PipelineResult:
    """Result from a pipeline run."""

    started_at: datetime
    completed_at: Optional[datetime] = None

    # Scraping stats by platform
    listings_scraped: Dict[str, int] = field(default_factory=dict)
    listings_saved: Dict[str, int] = field(default_factory=dict)
    scraping_errors: Dict[str, List[str]] = field(default_factory=dict)

    # Deduplication stats
    duplicates_found: int = 0
    canonical_properties_created: int = 0

    # Inference stats
    addresses_inferred: int = 0
    communities_matched: int = 0

    # Overall
    total_listings_scraped: int = 0
    total_listings_saved: int = 0
    success: bool = True
    error_message: Optional[str] = None

    def summary(self) -> str:
        """Generate a human-readable summary."""
        duration = (
            (self.completed_at - self.started_at).total_seconds()
            if self.completed_at else 0
        )

        lines = [
            "=" * 60,
            "DATA PIPELINE EXECUTION SUMMARY",
            "=" * 60,
            f"Started: {self.started_at.strftime('%Y-%m-%d %H:%M:%S')}",
            f"Completed: {self.completed_at.strftime('%Y-%m-%d %H:%M:%S') if self.completed_at else 'N/A'}",
            f"Duration: {duration:.1f} seconds",
            "",
            "SCRAPING RESULTS:",
            "-" * 40,
        ]

        for platform in sorted(self.listings_scraped.keys()):
            scraped = self.listings_scraped.get(platform, 0)
            saved = self.listings_saved.get(platform, 0)
            errors = len(self.scraping_errors.get(platform, []))
            lines.append(f"  {platform:12} : {scraped:4} scraped, {saved:4} saved, {errors:2} errors")

        lines.extend([
            "",
            f"Total Scraped: {self.total_listings_scraped}",
            f"Total Saved: {self.total_listings_saved}",
            "",
            "DEDUPLICATION:",
            "-" * 40,
            f"Duplicates Found: {self.duplicates_found}",
            f"Canonical Properties: {self.canonical_properties_created}",
            "",
            "INFERENCE:",
            "-" * 40,
            f"Addresses Inferred: {self.addresses_inferred}",
            f"Communities Matched: {self.communities_matched}",
            "",
            "=" * 60,
            f"STATUS: {'SUCCESS' if self.success else 'FAILED'}",
        ])

        if self.error_message:
            lines.append(f"Error: {self.error_message}")

        lines.append("=" * 60)

        return "\n".join(lines)


# =============================================================================
# Scraper Factory
# =============================================================================

class ScraperFactory:
    """Factory for creating platform-specific scrapers."""

    @staticmethod
    def create_scraper(platform: str) -> Optional[BaseScraper]:
        """
        Create a scraper instance for the specified platform.

        Args:
            platform: Platform identifier

        Returns:
            Scraper instance or None if platform is not supported
        """
        try:
            if platform == "591":
                from src.scrapers.platforms.scraper_591 import Scraper591
                return Scraper591()

            elif platform == "rakuya":
                from src.scrapers.platforms.scraper_rakuya import ScraperRakuya
                return ScraperRakuya()

            elif platform == "leju":
                from src.scrapers.platforms.scraper_leju import ScraperLeju
                return ScraperLeju()

            elif platform == "houseprice":
                from src.scrapers.platforms.scraper_houseprice import ScraperHouseprice
                return ScraperHouseprice()

            elif platform == "housefun":
                from src.scrapers.platforms.scraper_housefun import ScraperHousefun
                return ScraperHousefun()

            else:
                logger.warning(f"Unknown platform: {platform}")
                return None

        except ImportError as e:
            logger.error(f"Failed to import scraper for {platform}: {e}")
            return None
        except Exception as e:
            logger.error(f"Failed to create scraper for {platform}: {e}")
            return None


# =============================================================================
# Data Pipeline
# =============================================================================

class DataPipeline:
    """
    Unified data pipeline for property data collection and processing.

    This orchestrates the entire data collection workflow:
    1. Multi-platform scraping with rate limiting
    2. Database storage with validation
    3. Deduplication and canonical property creation
    4. Inference for address resolution
    5. Session tracking and reporting
    """

    def __init__(self, config: Optional[PipelineConfig] = None):
        """
        Initialize the data pipeline.

        Args:
            config: Pipeline configuration (uses defaults if None)
        """
        self.config = config or PipelineConfig()

        # Set up logging
        logging.basicConfig(
            level=getattr(logging, self.config.log_level),
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )

        # Initialize database
        self.db_path = get_database_path(self.config.database_name)
        init_database(self.db_path)

        # Circuit breakers per platform
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}

        # Rate limiter
        self.rate_limiter = RateLimiter(RateLimitConfig())

    def _get_session(self) -> Session:
        """Get a database session."""
        return get_session(self.db_path)

    def _get_circuit_breaker(self, platform: str) -> CircuitBreaker:
        """Get or create circuit breaker for a platform."""
        if platform not in self.circuit_breakers:
            self.circuit_breakers[platform] = CircuitBreaker(
                failure_threshold=self.config.max_consecutive_errors,
                recovery_timeout=300.0
            )
        return self.circuit_breakers[platform]

    def run_full_pipeline(
        self,
        max_pages_per_platform: Optional[int] = None
    ) -> PipelineResult:
        """
        Run the complete data pipeline.

        Args:
            max_pages_per_platform: Override for max pages (uses config if None)

        Returns:
            PipelineResult with all statistics
        """
        result = PipelineResult(started_at=datetime.now())

        max_pages = max_pages_per_platform or self.config.max_pages_per_platform

        try:
            logger.info("=" * 60)
            logger.info("STARTING DATA PIPELINE")
            logger.info("=" * 60)

            # Step 1: Scrape all platforms
            logger.info("\n[Step 1/3] Scraping all platforms...")
            self._run_scraping(result, max_pages)

            # Step 2: Deduplication
            if self.config.run_deduplication:
                logger.info("\n[Step 2/3] Running deduplication...")
                self._run_deduplication(result)
            else:
                logger.info("\n[Step 2/3] Skipping deduplication (disabled)")

            # Step 3: Inference
            if self.config.run_inference:
                logger.info("\n[Step 3/3] Running inference...")
                self._run_inference(result)
            else:
                logger.info("\n[Step 3/3] Skipping inference (disabled)")

            result.success = True

        except Exception as e:
            logger.error(f"Pipeline failed: {e}")
            result.success = False
            result.error_message = str(e)

        result.completed_at = datetime.now()

        # Save session log
        if self.config.save_session_log:
            self._save_session_log(result)

        # Print summary
        logger.info("\n" + result.summary())

        return result

    def _run_scraping(self, result: PipelineResult, max_pages: int) -> None:
        """Run scraping for all configured platforms."""
        session = self._get_session()

        try:
            for platform in self.config.target_platforms:
                logger.info(f"\n--- Scraping {platform} ---")

                # Check circuit breaker
                if self.config.enable_circuit_breaker:
                    cb = self._get_circuit_breaker(platform)
                    if not cb.can_proceed():
                        logger.warning(f"Circuit breaker OPEN for {platform}, skipping")
                        continue

                try:
                    # Create scraper
                    scraper = ScraperFactory.create_scraper(platform)
                    if not scraper:
                        logger.error(f"Could not create scraper for {platform}")
                        continue

                    # Scrape listings
                    listings = scraper.search_listings(
                        region=self.config.target_region,
                        max_pages=max_pages
                    )

                    result.listings_scraped[platform] = len(listings)
                    result.total_listings_scraped += len(listings)

                    logger.info(f"Scraped {len(listings)} listings from {platform}")

                    # Save to database
                    saved = self._save_listings(session, listings)
                    result.listings_saved[platform] = saved
                    result.total_listings_saved += saved

                    logger.info(f"Saved {saved} listings to database")

                    # Record success
                    if self.config.enable_circuit_breaker:
                        self._get_circuit_breaker(platform).record_success()

                except Exception as e:
                    error_msg = str(e)
                    logger.error(f"Error scraping {platform}: {error_msg}")

                    if platform not in result.scraping_errors:
                        result.scraping_errors[platform] = []
                    result.scraping_errors[platform].append(error_msg)

                    if self.config.enable_circuit_breaker:
                        self._get_circuit_breaker(platform).record_failure()

                finally:
                    # Cleanup scraper
                    try:
                        if hasattr(scraper, '_close_client'):
                            scraper._close_client()
                        if hasattr(scraper, '_close_browser'):
                            scraper._close_browser()
                    except Exception:
                        pass

                # Cooldown between platforms
                if self.config.cooldown_between_platforms > 0:
                    logger.info(f"Cooling down for {self.config.cooldown_between_platforms}s...")
                    time.sleep(self.config.cooldown_between_platforms)

        finally:
            session.close()

    def _save_listings(
        self,
        session: Session,
        listings: List[RawListing]
    ) -> int:
        """
        Save listings to database.

        Args:
            session: Database session
            listings: List of RawListing objects

        Returns:
            Number of listings saved (new + updated)
        """
        saved = 0

        for listing in listings:
            try:
                # Check if listing already exists
                existing = session.query(SourceListing).filter(
                    SourceListing.source_platform == listing.source_platform,
                    SourceListing.source_listing_id == listing.source_listing_id
                ).first()

                if existing:
                    # Update existing listing
                    self._update_listing(existing, listing)
                    existing.last_seen_at = datetime.now()
                else:
                    # Create new listing
                    db_listing = self._create_db_listing(listing)
                    session.add(db_listing)

                saved += 1

            except Exception as e:
                logger.warning(f"Failed to save listing {listing.source_listing_id}: {e}")
                continue

        session.commit()
        return saved

    def _create_db_listing(self, listing: RawListing) -> SourceListing:
        """Create a SourceListing from RawListing."""
        # Generate fingerprints
        temp_listing = SourceListing(
            source_platform=listing.source_platform,
            source_listing_id=listing.source_listing_id,
            raw_address=listing.raw_address,
            raw_community=listing.raw_community,
            district=listing.district,
            asking_price_wan=listing.asking_price_wan,
            building_area_ping=listing.building_area_ping,
            floor=listing.floor,
            total_floors=listing.total_floors,
            rooms=listing.rooms,
            halls=listing.halls,
            bathrooms=listing.bathrooms,
            building_age_years=listing.building_age_years,
            building_type=listing.building_type,
            lat=listing.lat,
            lon=listing.lon,
            listing_url=listing.listing_url,
            listing_title=getattr(listing, 'listing_title', None),
            cover_photo_url=getattr(listing, 'cover_photo_url', None),
            photo_count=getattr(listing, 'photos_count', 0),
            has_parking=getattr(listing, 'has_parking', None),
            parking_type=getattr(listing, 'parking_type', None),
            parking_price_wan=getattr(listing, 'parking_price_wan', None),
            agent_name=getattr(listing, 'agent_name', None),
            agent_company=getattr(listing, 'agent_company', None),
            agent_brokerage=getattr(listing, 'agent_brokerage', None),
            agent_branch=getattr(listing, 'agent_branch', None),
            agent_phone=getattr(listing, 'agent_phone', None),
            property_description=getattr(listing, 'property_description', None),
            raw_data_json=listing.raw_data_json,
            first_seen_at=datetime.now(),
            last_seen_at=datetime.now(),
            is_active=True,
        )

        # Generate fingerprints
        try:
            fp = generate_fingerprints(temp_listing)
            temp_listing.strong_hash = fp.strong_hash
            temp_listing.medium_hash = fp.medium_hash
            temp_listing.weak_hash = fp.weak_hash
        except Exception as e:
            logger.warning(f"Failed to generate fingerprints: {e}")

        return temp_listing

    def _update_listing(
        self,
        existing: SourceListing,
        new_data: RawListing
    ) -> None:
        """Update an existing listing with new data."""
        # Only update non-null fields
        if new_data.asking_price_wan:
            existing.asking_price_wan = new_data.asking_price_wan
        if new_data.building_area_ping:
            existing.building_area_ping = new_data.building_area_ping
        if new_data.raw_address:
            existing.raw_address = new_data.raw_address
        if new_data.district:
            existing.district = new_data.district
        if new_data.floor is not None:
            existing.floor = new_data.floor
        if new_data.total_floors:
            existing.total_floors = new_data.total_floors
        if new_data.rooms:
            existing.rooms = new_data.rooms
        if new_data.halls:
            existing.halls = new_data.halls
        if new_data.bathrooms:
            existing.bathrooms = new_data.bathrooms
        if new_data.building_age_years:
            existing.building_age_years = new_data.building_age_years
        if new_data.building_type:
            existing.building_type = new_data.building_type

        # Update new fields
        if hasattr(new_data, 'listing_title') and new_data.listing_title:
            existing.listing_title = new_data.listing_title
        if hasattr(new_data, 'cover_photo_url') and new_data.cover_photo_url:
            existing.cover_photo_url = new_data.cover_photo_url
        if hasattr(new_data, 'has_parking') and new_data.has_parking is not None:
            existing.has_parking = new_data.has_parking
        if hasattr(new_data, 'parking_type') and new_data.parking_type:
            existing.parking_type = new_data.parking_type
        if hasattr(new_data, 'agent_name') and new_data.agent_name:
            existing.agent_name = new_data.agent_name
        if hasattr(new_data, 'agent_company') and new_data.agent_company:
            existing.agent_company = new_data.agent_company
        if hasattr(new_data, 'property_description') and new_data.property_description:
            existing.property_description = new_data.property_description

        # Update raw JSON
        if new_data.raw_data_json:
            existing.raw_data_json = new_data.raw_data_json

        # Regenerate fingerprints
        try:
            fp = generate_fingerprints(existing)
            existing.strong_hash = fp.strong_hash
            existing.medium_hash = fp.medium_hash
            existing.weak_hash = fp.weak_hash
        except Exception:
            pass

    def _run_deduplication(self, result: PipelineResult) -> None:
        """Run deduplication on all listings."""
        session = self._get_session()

        try:
            engine = DeduplicationEngine(session)

            # Generate fingerprints for any listings without them
            engine.update_fingerprints_for_listings()

            # Run deduplication
            dedup_stats = engine.run_deduplication(
                match_tier=self.config.match_tier
            )

            result.duplicates_found = dedup_stats.get("duplicates_found", 0)
            result.canonical_properties_created = dedup_stats.get(
                "canonical_properties_created", 0
            )

            logger.info(f"Deduplication complete: {dedup_stats}")

        finally:
            session.close()

    def _run_inference(self, result: PipelineResult) -> None:
        """Run inference for address resolution and community matching."""
        session = self._get_session()

        try:
            # Import inference module
            try:
                from src.inference import InferenceEngine
                engine = InferenceEngine(session)

                # Run address inference
                addr_result = engine.infer_addresses()
                result.addresses_inferred = addr_result.get("inferred", 0)

                # Run community matching
                comm_result = engine.match_communities()
                result.communities_matched = comm_result.get("matched", 0)

            except ImportError:
                logger.warning("Inference module not found, skipping inference")

        finally:
            session.close()

    def _save_session_log(self, result: PipelineResult) -> None:
        """Save session log to database."""
        session = self._get_session()

        try:
            log_entry = ScrapingSession(
                started_at=result.started_at,
                completed_at=result.completed_at,
                platform="multi",
                region=self.config.target_region,
                listings_scraped=result.total_listings_scraped,
                listings_new=result.total_listings_saved,
                listings_updated=0,  # We don't track this separately yet
                errors_count=sum(len(e) for e in result.scraping_errors.values()),
                status="completed" if result.success else "failed",
                error_details_json=json.dumps({
                    "listings_scraped": result.listings_scraped,
                    "listings_saved": result.listings_saved,
                    "errors": result.scraping_errors,
                    "duplicates_found": result.duplicates_found,
                    "canonical_created": result.canonical_properties_created,
                }, ensure_ascii=False),
            )

            session.add(log_entry)
            session.commit()

        except Exception as e:
            logger.warning(f"Failed to save session log: {e}")
        finally:
            session.close()

    def get_pipeline_status(self) -> Dict[str, Any]:
        """
        Get current pipeline status and statistics.

        Returns:
            Dictionary with status information
        """
        session = self._get_session()

        try:
            # Count listings by platform
            platform_counts = session.query(
                SourceListing.source_platform,
                func.count(SourceListing.id).label("count")
            ).filter(
                SourceListing.is_active == True
            ).group_by(SourceListing.source_platform).all()

            # Count canonical properties
            canonical_count = session.query(
                func.count(CanonicalProperty.canonical_id)
            ).scalar() or 0

            # Count by quality grade
            grade_counts = session.query(
                CanonicalProperty.data_quality_grade,
                func.count(CanonicalProperty.canonical_id)
            ).group_by(CanonicalProperty.data_quality_grade).all()

            # Get latest scraping session
            latest_session = session.query(ScrapingSession).order_by(
                ScrapingSession.completed_at.desc()
            ).first()

            return {
                "source_listings": {
                    platform: count for platform, count in platform_counts
                },
                "total_source_listings": sum(c for _, c in platform_counts),
                "canonical_properties": canonical_count,
                "quality_grades": {g: c for g, c in grade_counts if g},
                "last_scraping": {
                    "started_at": latest_session.started_at.isoformat() if latest_session else None,
                    "completed_at": latest_session.completed_at.isoformat() if latest_session and latest_session.completed_at else None,
                    "status": latest_session.status if latest_session else None,
                },
                "circuit_breakers": {
                    p: cb.state.value for p, cb in self.circuit_breakers.items()
                }
            }

        finally:
            session.close()

    def scrape_single_platform(
        self,
        platform: str,
        max_pages: int = 3
    ) -> PipelineResult:
        """
        Scrape a single platform only.

        Args:
            platform: Platform identifier
            max_pages: Maximum pages to scrape

        Returns:
            PipelineResult
        """
        # Temporarily override config
        original_platforms = self.config.target_platforms
        self.config.target_platforms = [platform]

        try:
            return self.run_full_pipeline(max_pages_per_platform=max_pages)
        finally:
            self.config.target_platforms = original_platforms


# =============================================================================
# Convenience Functions
# =============================================================================

def run_pipeline(
    platforms: Optional[List[str]] = None,
    max_pages: int = 3,
    run_dedup: bool = True,
    run_inference: bool = True
) -> PipelineResult:
    """
    Convenience function to run the data pipeline.

    Args:
        platforms: List of platforms to scrape (None = default)
        max_pages: Max pages per platform
        run_dedup: Whether to run deduplication
        run_inference: Whether to run inference

    Returns:
        PipelineResult
    """
    config = PipelineConfig(
        max_pages_per_platform=max_pages,
        run_deduplication=run_dedup,
        run_inference=run_inference,
    )

    if platforms:
        config.target_platforms = platforms

    pipeline = DataPipeline(config)
    return pipeline.run_full_pipeline()


def get_status() -> Dict[str, Any]:
    """Get current pipeline status."""
    pipeline = DataPipeline()
    return pipeline.get_pipeline_status()


if __name__ == "__main__":
    # Run full pipeline when executed directly
    result = run_pipeline(max_pages=2)
    print(result.summary())
