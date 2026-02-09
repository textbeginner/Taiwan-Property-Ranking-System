#!/usr/bin/env python3
"""
Taiwan Property Ranking System - Main Entry Point.

This script provides a command-line interface to:
1. Scrape property listings from multiple platforms
2. Store data in the SQLite database
3. Run deduplication to identify canonical properties
4. Execute the inference engine for address resolution

Usage:
    python run_scraper.py                    # Run full pipeline (all platforms, 5 pages each)
    python run_scraper.py --platforms 591    # Run only 591 platform
    python run_scraper.py --pages 10         # Scrape 10 pages per platform
    python run_scraper.py --dry-run          # Show what would be done without scraping
    python run_scraper.py --inference-only   # Skip scraping, run inference only
"""

import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Optional

# Add project root to path
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.database.models import init_database, get_database_path, get_session
from src.pipeline import DataPipeline, PipelineConfig
from src.inference import run_inference


# =============================================================================
# Logging Configuration
# =============================================================================

def setup_logging(verbose: bool = False, log_file: Optional[str] = None) -> logging.Logger:
    """Configure logging for the application."""
    level = logging.DEBUG if verbose else logging.INFO

    # Create formatter
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # File handler (if specified)
    if log_file:
        log_dir = project_root / "logs"
        log_dir.mkdir(exist_ok=True)
        file_handler = logging.FileHandler(log_dir / log_file, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    # Reduce noise from third-party libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("playwright").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)

    return logging.getLogger("run_scraper")


# =============================================================================
# Available Platforms
# =============================================================================

AVAILABLE_PLATFORMS = ["591", "rakuya", "leju", "houseprice", "housefun"]

PLATFORM_DESCRIPTIONS = {
    "591": "591房屋網 (Most popular, uses BFF API)",
    "rakuya": "樂屋網 (Browser automation)",
    "leju": "樂居網 (Browser automation, may have Cloudflare)",
    "houseprice": "好房網 (HTML scraping)",
    "housefun": "房屋fun (HTML scraping)",
}


# =============================================================================
# Command Line Interface
# =============================================================================

def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Taiwan Property Ranking System - Data Collection Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_scraper.py                         # Full pipeline, all platforms
  python run_scraper.py --platforms 591 rakuya  # Only 591 and rakuya
  python run_scraper.py --pages 20              # 20 pages per platform
  python run_scraper.py --dry-run               # Preview without scraping
  python run_scraper.py --inference-only        # Run inference on existing data
  python run_scraper.py --skip-dedup            # Skip deduplication step
  python run_scraper.py --skip-inference        # Skip inference step

Platform Descriptions:
"""
        + "\n".join(f"  {k}: {v}" for k, v in PLATFORM_DESCRIPTIONS.items()),
    )

    # Platform selection
    parser.add_argument(
        "--platforms", "-p",
        nargs="+",
        choices=AVAILABLE_PLATFORMS,
        default=None,
        help="Platforms to scrape (default: all)",
    )

    # Scraping options
    parser.add_argument(
        "--pages", "-n",
        type=int,
        default=5,
        help="Number of pages to scrape per platform (default: 5)",
    )

    # Pipeline control
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be done without actually scraping",
    )

    parser.add_argument(
        "--inference-only",
        action="store_true",
        help="Skip scraping, run inference on existing data",
    )

    parser.add_argument(
        "--skip-dedup",
        action="store_true",
        help="Skip the deduplication step",
    )

    parser.add_argument(
        "--skip-inference",
        action="store_true",
        help="Skip the inference step",
    )

    # Database options
    parser.add_argument(
        "--db-name",
        type=str,
        default="listings_multi.db",
        help="Database file name (default: listings_multi.db)",
    )

    parser.add_argument(
        "--init-db",
        action="store_true",
        help="Initialize database tables before running",
    )

    # Logging options
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose (debug) logging",
    )

    parser.add_argument(
        "--log-file",
        type=str,
        default=None,
        help="Log file name (stored in logs/ directory)",
    )

    # Stats options
    parser.add_argument(
        "--stats-only",
        action="store_true",
        help="Show database statistics without running pipeline",
    )

    return parser.parse_args()


# =============================================================================
# Database Statistics
# =============================================================================

def show_database_stats(db_path: str, logger: logging.Logger) -> None:
    """Display current database statistics."""
    from src.database.models import SourceListing, CanonicalProperty, ScrapingSession
    from sqlalchemy import func

    session = get_session(db_path)

    try:
        # Source listings by platform
        platform_stats = session.query(
            SourceListing.source_platform,
            func.count(SourceListing.id).label("total"),
            func.sum(SourceListing.is_active.cast(int)).label("active"),
        ).group_by(SourceListing.source_platform).all()

        logger.info("=" * 60)
        logger.info("DATABASE STATISTICS")
        logger.info("=" * 60)

        if platform_stats:
            logger.info("\nSource Listings by Platform:")
            logger.info("-" * 40)
            total_all = 0
            active_all = 0
            for platform, total, active in platform_stats:
                active = active or 0
                logger.info(f"  {platform:12} | Total: {total:5} | Active: {active:5}")
                total_all += total
                active_all += active
            logger.info("-" * 40)
            logger.info(f"  {'TOTAL':12} | Total: {total_all:5} | Active: {active_all:5}")
        else:
            logger.info("No listings in database yet.")

        # Canonical properties
        canonical_count = session.query(func.count(CanonicalProperty.canonical_id)).scalar()
        logger.info(f"\nCanonical Properties: {canonical_count}")

        # Recent scraping sessions
        recent_sessions = session.query(ScrapingSession).order_by(
            ScrapingSession.started_at.desc()
        ).limit(5).all()

        if recent_sessions:
            logger.info("\nRecent Scraping Sessions:")
            logger.info("-" * 60)
            for s in recent_sessions:
                completed = s.completed_at.strftime("%Y-%m-%d %H:%M") if s.completed_at else "In Progress"
                logger.info(
                    f"  {s.platform:12} | {s.started_at.strftime('%Y-%m-%d %H:%M')} | "
                    f"{s.status or 'unknown':10} | Scraped: {s.listings_scraped}"
                )

        logger.info("=" * 60)

    finally:
        session.close()


# =============================================================================
# Main Pipeline Execution
# =============================================================================

def run_pipeline(
    platforms: List[str],
    pages_per_platform: int,
    db_path: str,
    skip_dedup: bool = False,
    skip_inference: bool = False,
    logger: Optional[logging.Logger] = None,
) -> dict:
    """
    Run the full data collection pipeline.

    Args:
        platforms: List of platforms to scrape
        pages_per_platform: Number of pages per platform
        db_path: Path to database
        skip_dedup: Whether to skip deduplication
        skip_inference: Whether to skip inference
        logger: Logger instance

    Returns:
        Pipeline result statistics
    """
    if logger is None:
        logger = logging.getLogger("run_scraper")

    logger.info("=" * 60)
    logger.info("TAIWAN PROPERTY RANKING SYSTEM - DATA COLLECTION")
    logger.info("=" * 60)
    logger.info(f"Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info(f"Platforms: {', '.join(platforms)}")
    logger.info(f"Pages per platform: {pages_per_platform}")
    logger.info(f"Database: {db_path}")
    logger.info(f"Skip deduplication: {skip_dedup}")
    logger.info(f"Skip inference: {skip_inference}")
    logger.info("=" * 60)

    # Configure pipeline
    config = PipelineConfig(
        db_path=db_path,
        platforms=platforms,
        run_deduplication=not skip_dedup,
        run_inference=not skip_inference,
    )

    # Create and run pipeline
    pipeline = DataPipeline(config)
    result = pipeline.run_full_pipeline(max_pages_per_platform=pages_per_platform)

    # Calculate duration
    duration_seconds = 0.0
    if result.completed_at and result.started_at:
        duration_seconds = (result.completed_at - result.started_at).total_seconds()

    # Count total errors
    total_errors = sum(len(errs) for errs in result.scraping_errors.values())

    # Display results
    logger.info("\n" + "=" * 60)
    logger.info("PIPELINE RESULTS")
    logger.info("=" * 60)

    logger.info(f"Total listings scraped: {result.total_listings_scraped}")
    logger.info(f"Listings saved: {result.total_listings_saved}")
    logger.info(f"Errors: {total_errors}")
    logger.info(f"Duration: {duration_seconds:.1f} seconds")

    if result.listings_scraped:
        logger.info("\nPer-Platform Stats:")
        logger.info("-" * 40)
        for platform, scraped in result.listings_scraped.items():
            saved = result.listings_saved.get(platform, 0)
            errors = len(result.scraping_errors.get(platform, []))
            logger.info(
                f"  {platform:12} | Scraped: {scraped:4} | Saved: {saved:4} | "
                f"Errors: {errors}"
            )

    logger.info("\nDeduplication Stats:")
    logger.info(f"  Duplicates found: {result.duplicates_found}")
    logger.info(f"  Canonical properties: {result.canonical_properties_created}")

    logger.info("\nInference Stats:")
    logger.info(f"  Addresses inferred: {result.addresses_inferred}")
    logger.info(f"  Communities matched: {result.communities_matched}")

    logger.info("=" * 60)
    logger.info(f"End time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)

    return {
        "total_scraped": result.total_listings_scraped,
        "new_listings": result.total_listings_saved,
        "updated_listings": 0,
        "errors": total_errors,
        "duration_seconds": duration_seconds,
    }


# =============================================================================
# Dry Run
# =============================================================================

def show_dry_run(
    platforms: List[str],
    pages_per_platform: int,
    db_path: str,
    logger: logging.Logger,
) -> None:
    """Show what would be done without actually running."""
    logger.info("=" * 60)
    logger.info("DRY RUN - No actual scraping will be performed")
    logger.info("=" * 60)

    logger.info("\nConfiguration:")
    logger.info(f"  Database: {db_path}")
    logger.info(f"  Pages per platform: {pages_per_platform}")

    logger.info("\nPlatforms to scrape:")
    for platform in platforms:
        desc = PLATFORM_DESCRIPTIONS.get(platform, "")
        logger.info(f"  - {platform}: {desc}")

    logger.info("\nEstimated listings:")
    # Rough estimate: ~30 listings per page
    estimated_per_platform = pages_per_platform * 30
    for platform in platforms:
        logger.info(f"  - {platform}: ~{estimated_per_platform} listings")
    logger.info(f"  Total: ~{estimated_per_platform * len(platforms)} listings")

    logger.info("\nPipeline steps:")
    logger.info("  1. Scrape listings from each platform")
    logger.info("  2. Store in SQLite database")
    logger.info("  3. Run deduplication (fingerprint matching)")
    logger.info("  4. Execute inference engine")
    logger.info("     - Address resolution")
    logger.info("     - Community name matching")
    logger.info("     - Building age inference")

    logger.info("\nTo run for real, remove the --dry-run flag.")
    logger.info("=" * 60)


# =============================================================================
# Main Entry Point
# =============================================================================

def main():
    """Main entry point."""
    args = parse_args()

    # Setup logging
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = args.log_file or f"scraper_{timestamp}.log"
    logger = setup_logging(verbose=args.verbose, log_file=log_file)

    # Get database path
    db_path = get_database_path(args.db_name)

    # Determine platforms
    platforms = args.platforms or AVAILABLE_PLATFORMS

    try:
        # Initialize database if requested or needed
        if args.init_db:
            logger.info("Initializing database...")
            init_database(db_path)
            logger.info(f"Database initialized: {db_path}")

        # Show stats only
        if args.stats_only:
            init_database(db_path)  # Ensure tables exist
            show_database_stats(db_path, logger)
            return 0

        # Dry run
        if args.dry_run:
            show_dry_run(platforms, args.pages, db_path, logger)
            return 0

        # Initialize database (always needed)
        init_database(db_path)

        # Inference only
        if args.inference_only:
            logger.info("Running inference only (no scraping)...")
            result = run_inference(db_path)
            logger.info(f"Inference results: {result}")
            return 0

        # Run full pipeline
        result = run_pipeline(
            platforms=platforms,
            pages_per_platform=args.pages,
            db_path=db_path,
            skip_dedup=args.skip_dedup,
            skip_inference=args.skip_inference,
            logger=logger,
        )

        # Exit with error if there were failures
        if result.get("errors", 0) > 0:
            logger.warning(f"Completed with {result['errors']} errors")
            return 1

        return 0

    except KeyboardInterrupt:
        logger.info("\nInterrupted by user")
        return 130

    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
