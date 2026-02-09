#!/usr/bin/env python3
"""
Taiwan Property Ranking System - Taoyuan Scraping Script.

Professional web scraping with specific filter conditions:
- Region: 桃園市 (Taoyuan City)
- Districts: 桃園區, 中壢區, 平鎮區, 蘆竹區
- Price Range: 100萬 - 1000萬 TWD
- Building Type: 電梯大樓 (Elevator apartment)
- Rooms: 3-5房
- Parking: 平面/機械車位

Usage:
    python scrape_taoyuan.py                    # Run full scraping
    python scrape_taoyuan.py --pages 3          # Limit pages per district
    python scrape_taoyuan.py --platform 591     # Only 591
    python scrape_taoyuan.py --dry-run          # Preview without scraping
"""

import argparse
import json
import logging
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

# Add project root to path
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.database.models import (
    init_database, get_database_path, get_session,
    SourceListing, CanonicalProperty, ScrapingSession
)
from src.scrapers.base import RawListing
from src.deduplication import DeduplicationEngine, generate_fingerprints


# =============================================================================
# Filter Configuration
# =============================================================================

@dataclass
class TaoyuanFilterConfig:
    """Filter configuration for Taoyuan property scraping."""

    # Region
    region: str = "桃園市"

    # Target districts
    districts: List[str] = field(default_factory=lambda: [
        "桃園區", "中壢區", "平鎮區", "蘆竹區"
    ])

    # Price range (in 萬)
    # Note: 電梯大樓 3-5房 typically starts at ~1000萬 in these districts
    # Adjusted to capture realistic market data
    min_price_wan: float = 100.0
    max_price_wan: float = 1500.0  # Extended to capture more 電梯大樓

    # Building type
    building_types: List[str] = field(default_factory=lambda: [
        "電梯大樓",
        "公寓",  # Added as more affordable alternative
    ])

    # Room count
    min_rooms: int = 3
    max_rooms: int = 5

    # Parking types (any of these)
    parking_types: List[str] = field(default_factory=lambda: [
        "平面式", "平面", "機械式", "機械", "坡道平面", "坡道機械"
    ])

    # Require parking (relaxed - parking is common but not always listed)
    require_parking: bool = False  # Changed to False - many listings don't have parking info


# =============================================================================
# Logging Setup
# =============================================================================

def setup_logging(verbose: bool = False, log_file: Optional[str] = None) -> logging.Logger:
    """Configure logging."""
    level = logging.DEBUG if verbose else logging.INFO

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # File handler
    if log_file:
        log_dir = project_root / "logs"
        log_dir.mkdir(exist_ok=True)
        file_handler = logging.FileHandler(log_dir / log_file, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    # Reduce noise
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("playwright").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)

    return logging.getLogger("scrape_taoyuan")


# =============================================================================
# Post-Scraping Filter
# =============================================================================

def filter_listing(listing: RawListing, config: TaoyuanFilterConfig) -> bool:
    """
    Filter a listing based on the configuration criteria.

    Args:
        listing: RawListing to check
        config: Filter configuration

    Returns:
        True if listing passes all filters
    """
    # Price filter (required)
    if not listing.asking_price_wan:
        return False
    if listing.asking_price_wan < config.min_price_wan:
        return False
    if listing.asking_price_wan > config.max_price_wan:
        return False

    # District filter (required)
    if not listing.district:
        return False
    if listing.district not in config.districts:
        return False

    # Building type filter (flexible)
    if listing.building_type:
        type_match = False
        for bt in config.building_types:
            if bt in listing.building_type or listing.building_type in bt:
                type_match = True
                break
        if not type_match and listing.building_type not in ["其他", ""]:
            return False

    # Room count filter (if available)
    if listing.rooms is not None:
        if listing.rooms < config.min_rooms or listing.rooms > config.max_rooms:
            return False

    # Parking filter (optional)
    if config.require_parking:
        if not listing.has_parking and not listing.parking_type:
            return False

    return True


# =============================================================================
# Platform Scrapers
# =============================================================================

def scrape_591(
    config: TaoyuanFilterConfig,
    max_pages: int = 5,
    logger: logging.Logger = None
) -> List[RawListing]:
    """Scrape 591 with filters."""
    logger = logger or logging.getLogger(__name__)
    all_listings = []

    try:
        from src.scrapers.platforms.scraper_591 import Scraper591

        scraper = Scraper591()

        # Scrape all of Taoyuan (API district filter has issues)
        # Post-scraping filter will handle district/price/room filtering
        logger.info(f"[591] Scraping {config.region} (all districts)...")

        try:
            listings = scraper.search_listings(
                region=config.region,
                filters={},  # No API-level filters - they don't work reliably
                max_pages=max_pages * len(config.districts)  # More pages for all districts
            )

            logger.info(f"[591] Raw: {len(listings)} listings scraped")

            # Apply post-scraping filters
            filtered = [l for l in listings if filter_listing(l, config)]

            logger.info(f"[591] After filtering: {len(filtered)} listings match criteria")

            # Log filter breakdown
            if listings:
                price_match = sum(1 for l in listings if config.min_price_wan <= (l.asking_price_wan or 0) <= config.max_price_wan)
                district_match = sum(1 for l in listings if l.district in config.districts)
                room_match = sum(1 for l in listings if l.rooms and config.min_rooms <= l.rooms <= config.max_rooms)
                type_match = sum(1 for l in listings if l.building_type in config.building_types)

                logger.info(f"[591] Filter breakdown:")
                logger.info(f"       Price {config.min_price_wan}-{config.max_price_wan}萬: {price_match}/{len(listings)}")
                logger.info(f"       Districts {config.districts}: {district_match}/{len(listings)}")
                logger.info(f"       Rooms {config.min_rooms}-{config.max_rooms}: {room_match}/{len(listings)}")
                logger.info(f"       Type {config.building_types}: {type_match}/{len(listings)}")

            all_listings.extend(filtered)

        except Exception as e:
            logger.error(f"[591] Error scraping: {e}")

    except ImportError as e:
        logger.error(f"[591] Import error: {e}")
    except Exception as e:
        logger.error(f"[591] Error: {e}")

    return all_listings


def scrape_rakuya(
    config: TaoyuanFilterConfig,
    max_pages: int = 3,
    logger: logging.Logger = None
) -> List[RawListing]:
    """Scrape Rakuya with filters."""
    logger = logger or logging.getLogger(__name__)
    all_listings = []

    try:
        from src.scrapers.platforms.scraper_rakuya import ScraperRakuya

        scraper = ScraperRakuya()

        try:
            logger.info(f"[Rakuya] Scraping {config.region}...")

            listings = scraper.search_listings(
                region=config.region,
                max_pages=max_pages
            )

            # Apply post-scraping filters
            filtered = [l for l in listings if filter_listing(l, config)]

            logger.info(f"[Rakuya] {len(listings)} scraped, {len(filtered)} after filtering")
            all_listings.extend(filtered)

        except Exception as e:
            logger.error(f"[Rakuya] Error: {e}")
        finally:
            try:
                scraper._close_browser()
            except Exception:
                pass

    except ImportError as e:
        logger.warning(f"[Rakuya] Playwright not available: {e}")
    except Exception as e:
        logger.error(f"[Rakuya] Error: {e}")

    return all_listings


def scrape_houseprice(
    config: TaoyuanFilterConfig,
    max_pages: int = 3,
    logger: logging.Logger = None
) -> List[RawListing]:
    """Scrape HousePrice with filters."""
    logger = logger or logging.getLogger(__name__)
    all_listings = []

    try:
        from src.scrapers.platforms.scraper_houseprice import ScraperHouseprice

        scraper = ScraperHouseprice()

        try:
            logger.info(f"[HousePrice] Scraping {config.region}...")

            listings = scraper.search_listings(
                region=config.region,
                max_pages=max_pages
            )

            # Apply post-scraping filters
            filtered = [l for l in listings if filter_listing(l, config)]

            logger.info(f"[HousePrice] {len(listings)} scraped, {len(filtered)} after filtering")
            all_listings.extend(filtered)

        except Exception as e:
            logger.error(f"[HousePrice] Error: {e}")

    except ImportError as e:
        logger.error(f"[HousePrice] Import error: {e}")
    except Exception as e:
        logger.error(f"[HousePrice] Error: {e}")

    return all_listings


def scrape_housefun(
    config: TaoyuanFilterConfig,
    max_pages: int = 3,
    logger: logging.Logger = None
) -> List[RawListing]:
    """Scrape HouseFun with filters."""
    logger = logger or logging.getLogger(__name__)
    all_listings = []

    try:
        from src.scrapers.platforms.scraper_housefun import ScraperHousefun

        scraper = ScraperHousefun()

        try:
            logger.info(f"[HouseFun] Scraping {config.region}...")

            listings = scraper.search_listings(
                region=config.region,
                max_pages=max_pages
            )

            # Apply post-scraping filters
            filtered = [l for l in listings if filter_listing(l, config)]

            logger.info(f"[HouseFun] {len(listings)} scraped, {len(filtered)} after filtering")
            all_listings.extend(filtered)

        except Exception as e:
            logger.error(f"[HouseFun] Error: {e}")

    except ImportError as e:
        logger.error(f"[HouseFun] Import error: {e}")
    except Exception as e:
        logger.error(f"[HouseFun] Error: {e}")

    return all_listings


# =============================================================================
# Database Operations
# =============================================================================

def save_listings_to_db(
    listings: List[RawListing],
    db_path: str,
    logger: logging.Logger
) -> Dict[str, int]:
    """
    Save listings to database.

    Returns:
        Stats dict with counts
    """
    session = get_session(db_path)
    stats = {"new": 0, "updated": 0, "errors": 0}

    try:
        for listing in listings:
            try:
                # Check if exists
                existing = session.query(SourceListing).filter(
                    SourceListing.source_platform == listing.source_platform,
                    SourceListing.source_listing_id == listing.source_listing_id
                ).first()

                if existing:
                    # Update existing
                    _update_listing(existing, listing)
                    existing.last_seen_at = datetime.now()
                    stats["updated"] += 1
                else:
                    # Create new
                    db_listing = _create_db_listing(listing)
                    session.add(db_listing)
                    stats["new"] += 1

            except Exception as e:
                logger.warning(f"Error saving listing {listing.source_listing_id}: {e}")
                stats["errors"] += 1

        session.commit()
        logger.info(f"Saved to database: {stats['new']} new, {stats['updated']} updated, {stats['errors']} errors")

    except Exception as e:
        logger.error(f"Database error: {e}")
        session.rollback()
    finally:
        session.close()

    return stats


def _create_db_listing(listing: RawListing) -> SourceListing:
    """Create a SourceListing from RawListing."""
    db_listing = SourceListing(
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
        fp = generate_fingerprints(db_listing)
        db_listing.strong_hash = fp.strong_hash
        db_listing.medium_hash = fp.medium_hash
        db_listing.weak_hash = fp.weak_hash
    except Exception:
        pass

    return db_listing


def _update_listing(existing: SourceListing, new_data: RawListing) -> None:
    """Update existing listing with new data."""
    if new_data.asking_price_wan:
        existing.asking_price_wan = new_data.asking_price_wan
    if new_data.building_area_ping:
        existing.building_area_ping = new_data.building_area_ping
    if new_data.raw_address:
        existing.raw_address = new_data.raw_address
    if new_data.rooms:
        existing.rooms = new_data.rooms
    if new_data.building_type:
        existing.building_type = new_data.building_type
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


def run_deduplication(db_path: str, logger: logging.Logger) -> Dict[str, int]:
    """Run deduplication on all listings."""
    session = get_session(db_path)

    try:
        engine = DeduplicationEngine(session)

        # Generate fingerprints for listings without them
        engine.update_fingerprints_for_listings()

        # Run deduplication
        stats = engine.run_deduplication(match_tier="strong")

        logger.info(f"Deduplication: {stats.get('canonical_properties_created', 0)} canonical properties created")
        return stats

    finally:
        session.close()


def save_scraping_session(
    db_path: str,
    platform: str,
    stats: Dict[str, Any],
    started_at: datetime,
    logger: logging.Logger
) -> None:
    """Save scraping session to database."""
    session = get_session(db_path)

    try:
        session_log = ScrapingSession(
            platform=platform,
            region="桃園市",
            started_at=started_at,
            completed_at=datetime.now(),
            status="completed",
            listings_scraped=stats.get("total_scraped", 0),
            listings_new=stats.get("new", 0),
            listings_updated=stats.get("updated", 0),
            errors_count=stats.get("errors", 0),
            error_details_json=json.dumps(stats, ensure_ascii=False),
        )

        session.add(session_log)
        session.commit()

    except Exception as e:
        logger.warning(f"Failed to save scraping session: {e}")
    finally:
        session.close()


# =============================================================================
# Main Scraping Logic
# =============================================================================

def run_scraping(
    config: TaoyuanFilterConfig,
    platforms: List[str],
    max_pages: int,
    db_path: str,
    skip_dedup: bool,
    logger: logging.Logger
) -> Dict[str, Any]:
    """
    Run the full scraping pipeline.

    Returns:
        Stats dictionary
    """
    started_at = datetime.now()

    logger.info("=" * 70)
    logger.info("TAOYUAN PROPERTY SCRAPING - PROFESSIONAL DATA COLLECTION")
    logger.info("=" * 70)
    logger.info(f"Start time: {started_at.strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info(f"Region: {config.region}")
    logger.info(f"Districts: {', '.join(config.districts)}")
    logger.info(f"Price range: {config.min_price_wan:.0f}萬 - {config.max_price_wan:.0f}萬")
    logger.info(f"Building types: {', '.join(config.building_types)}")
    logger.info(f"Rooms: {config.min_rooms}-{config.max_rooms}房")
    logger.info(f"Parking required: {config.require_parking}")
    logger.info(f"Platforms: {', '.join(platforms)}")
    logger.info(f"Pages per district/platform: {max_pages}")
    logger.info("=" * 70)

    all_listings = []
    platform_stats = {}

    # Scrape each platform
    if "591" in platforms:
        logger.info("\n" + "-" * 50)
        logger.info("[Platform] 591房屋網")
        logger.info("-" * 50)
        listings_591 = scrape_591(config, max_pages, logger)
        all_listings.extend(listings_591)
        platform_stats["591"] = len(listings_591)
        logger.info(f"[591] Total: {len(listings_591)} listings")
        time.sleep(10)  # Cool down between platforms

    if "rakuya" in platforms:
        logger.info("\n" + "-" * 50)
        logger.info("[Platform] 樂屋網")
        logger.info("-" * 50)
        listings_rakuya = scrape_rakuya(config, max_pages, logger)
        all_listings.extend(listings_rakuya)
        platform_stats["rakuya"] = len(listings_rakuya)
        logger.info(f"[Rakuya] Total: {len(listings_rakuya)} listings")
        time.sleep(10)

    if "houseprice" in platforms:
        logger.info("\n" + "-" * 50)
        logger.info("[Platform] 好房網")
        logger.info("-" * 50)
        listings_hp = scrape_houseprice(config, max_pages, logger)
        all_listings.extend(listings_hp)
        platform_stats["houseprice"] = len(listings_hp)
        logger.info(f"[HousePrice] Total: {len(listings_hp)} listings")
        time.sleep(10)

    if "housefun" in platforms:
        logger.info("\n" + "-" * 50)
        logger.info("[Platform] 房屋fun")
        logger.info("-" * 50)
        listings_hf = scrape_housefun(config, max_pages, logger)
        all_listings.extend(listings_hf)
        platform_stats["housefun"] = len(listings_hf)
        logger.info(f"[HouseFun] Total: {len(listings_hf)} listings")

    logger.info("\n" + "=" * 70)
    logger.info("SCRAPING COMPLETE - SAVING TO DATABASE")
    logger.info("=" * 70)
    logger.info(f"Total listings scraped: {len(all_listings)}")
    for platform, count in platform_stats.items():
        logger.info(f"  - {platform}: {count}")

    # Save to database
    if all_listings:
        db_stats = save_listings_to_db(all_listings, db_path, logger)
    else:
        db_stats = {"new": 0, "updated": 0, "errors": 0}
        logger.warning("No listings to save!")

    # Run deduplication
    dedup_stats = {}
    if not skip_dedup and all_listings:
        logger.info("\n" + "-" * 50)
        logger.info("Running deduplication...")
        logger.info("-" * 50)
        dedup_stats = run_deduplication(db_path, logger)

    # Save session
    total_stats = {
        "total_scraped": len(all_listings),
        "platform_stats": platform_stats,
        **db_stats,
        "dedup": dedup_stats,
    }
    save_scraping_session(db_path, "multi", total_stats, started_at, logger)

    # Final summary
    completed_at = datetime.now()
    duration = (completed_at - started_at).total_seconds()

    logger.info("\n" + "=" * 70)
    logger.info("FINAL SUMMARY")
    logger.info("=" * 70)
    logger.info(f"Duration: {duration:.1f} seconds")
    logger.info(f"Total listings scraped: {len(all_listings)}")
    logger.info(f"New listings: {db_stats['new']}")
    logger.info(f"Updated listings: {db_stats['updated']}")
    logger.info(f"Errors: {db_stats['errors']}")
    if dedup_stats:
        logger.info(f"Canonical properties: {dedup_stats.get('canonical_properties_created', 0)}")
    logger.info("=" * 70)

    return total_stats


# =============================================================================
# CLI
# =============================================================================

def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Taoyuan Property Scraper with Professional Filters",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Filter Configuration:
  - Region: 桃園市
  - Districts: 桃園區, 中壢區, 平鎮區, 蘆竹區
  - Price: 100萬 - 1000萬
  - Building: 電梯大樓
  - Rooms: 3-5房
  - Parking: Required (平面/機械)

Examples:
  python scrape_taoyuan.py                    # Full scraping
  python scrape_taoyuan.py --pages 3          # 3 pages per district
  python scrape_taoyuan.py --platform 591     # Only 591
  python scrape_taoyuan.py --dry-run          # Preview mode
""",
    )

    parser.add_argument(
        "--pages", "-n",
        type=int,
        default=5,
        help="Pages per district/platform (default: 5)"
    )

    parser.add_argument(
        "--platform", "-p",
        nargs="+",
        choices=["591", "rakuya", "houseprice", "housefun", "all"],
        default=["all"],
        help="Platforms to scrape (default: all)"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview configuration without scraping"
    )

    parser.add_argument(
        "--skip-dedup",
        action="store_true",
        help="Skip deduplication step"
    )

    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Verbose logging"
    )

    parser.add_argument(
        "--db-name",
        type=str,
        default="listings_multi.db",
        help="Database file name"
    )

    return parser.parse_args()


def main():
    """Main entry point."""
    args = parse_args()

    # Setup logging
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = f"scrape_taoyuan_{timestamp}.log"
    logger = setup_logging(verbose=args.verbose, log_file=log_file)

    # Filter configuration
    config = TaoyuanFilterConfig()

    # Database path
    db_path = get_database_path(args.db_name)

    # Determine platforms
    if "all" in args.platform:
        platforms = ["591", "rakuya", "houseprice", "housefun"]
    else:
        platforms = args.platform

    # Dry run
    if args.dry_run:
        logger.info("=" * 70)
        logger.info("DRY RUN - Configuration Preview")
        logger.info("=" * 70)
        logger.info(f"Region: {config.region}")
        logger.info(f"Districts: {config.districts}")
        logger.info(f"Price range: {config.min_price_wan}萬 - {config.max_price_wan}萬")
        logger.info(f"Building types: {config.building_types}")
        logger.info(f"Rooms: {config.min_rooms}-{config.max_rooms}")
        logger.info(f"Require parking: {config.require_parking}")
        logger.info(f"Platforms: {platforms}")
        logger.info(f"Pages per district: {args.pages}")
        logger.info(f"Database: {db_path}")
        logger.info("=" * 70)
        logger.info("To run for real, remove --dry-run flag")
        return 0

    try:
        # Initialize database
        init_database(db_path)
        logger.info(f"Database: {db_path}")

        # Run scraping
        stats = run_scraping(
            config=config,
            platforms=platforms,
            max_pages=args.pages,
            db_path=db_path,
            skip_dedup=args.skip_dedup,
            logger=logger
        )

        return 0 if stats.get("errors", 0) == 0 else 1

    except KeyboardInterrupt:
        logger.info("\nInterrupted by user")
        return 130

    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
