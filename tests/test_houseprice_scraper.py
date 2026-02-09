"""
Test script for the Houseprice (5168) scraper.

Fetches 15 listings from Taoyuan and stores them in the test database.
Validates field extraction accuracy and data quality.
"""

import sys
import os
import json
import logging
from datetime import datetime
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.scrapers.platforms.scraper_houseprice import ScraperHouseprice, test_scraper
from src.database.models import (
    init_database, get_session, SourceListing, ListingRepository,
    ScrapingSession, get_database_path
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_houseprice_scraper(num_listings: int = 15) -> dict:
    """
    Test the Houseprice scraper by fetching listings and storing in database.

    Args:
        num_listings: Target number of listings to fetch

    Returns:
        Dictionary with test results
    """
    results = {
        "success": False,
        "listings_scraped": 0,
        "listings_stored": 0,
        "field_availability": {},
        "errors": [],
        "sample_listings": []
    }

    # Initialize database
    db_path = get_database_path("test_listings_multi.db")
    logger.info(f"Using database: {db_path}")
    init_database(db_path)

    # Create scraping session
    session = get_session(db_path)
    repo = ListingRepository(session)

    scrape_session = ScrapingSession(
        platform="houseprice",
        region="桃園市",
        status="running"
    )
    session.add(scrape_session)
    session.commit()

    try:
        # Create scraper and fetch listings
        logger.info(f"Starting Houseprice scraper test - targeting {num_listings} listings...")
        scraper = ScraperHouseprice()

        try:
            # Fetch listings
            listings = scraper.search_listings(
                region="桃園市",
                max_pages=2
            )
        finally:
            scraper._close_client()

        if not listings:
            results["errors"].append("No listings returned from scraper")
            return results

        # Take only the requested number
        listings = listings[:num_listings]
        results["listings_scraped"] = len(listings)

        logger.info(f"Scraped {len(listings)} listings from Houseprice")

        # Field availability tracking
        field_counts = {
            "raw_address": 0,
            "raw_community": 0,
            "district": 0,
            "floor": 0,
            "total_floors": 0,
            "rooms": 0,
            "halls": 0,
            "bathrooms": 0,
            "building_age_years": 0,
            "building_type": 0,
        }

        # Store listings in database
        stored_count = 0
        for listing in listings:
            try:
                # Track field availability
                if listing.raw_address:
                    field_counts["raw_address"] += 1
                if listing.raw_community:
                    field_counts["raw_community"] += 1
                if listing.district:
                    field_counts["district"] += 1
                if listing.floor is not None:
                    field_counts["floor"] += 1
                if listing.total_floors is not None:
                    field_counts["total_floors"] += 1
                if listing.rooms is not None:
                    field_counts["rooms"] += 1
                if listing.halls is not None:
                    field_counts["halls"] += 1
                if listing.bathrooms is not None:
                    field_counts["bathrooms"] += 1
                if listing.building_age_years is not None:
                    field_counts["building_age_years"] += 1
                if listing.building_type and listing.building_type != "其他":
                    field_counts["building_type"] += 1

                # Prepare data for storage
                data = {
                    "raw_address": listing.raw_address,
                    "raw_community": listing.raw_community,
                    "district": listing.district,
                    "asking_price_wan": listing.asking_price_wan,
                    "building_area_ping": listing.building_area_ping,
                    "floor": listing.floor,
                    "total_floors": listing.total_floors,
                    "rooms": listing.rooms,
                    "halls": listing.halls,
                    "bathrooms": listing.bathrooms,
                    "building_age_years": listing.building_age_years,
                    "building_type": listing.building_type,
                    "lat": listing.lat,
                    "lon": listing.lon,
                    "has_photos": listing.photos_count > 0,
                    "photo_count": listing.photos_count,
                    "agent_verified": listing.agent_verified,
                    "has_floor_plan": listing.has_floor_plan,
                    "listing_url": listing.listing_url,
                    "agent_name": listing.agent_name,
                }

                # Upsert into database
                repo.upsert_source_listing(
                    platform="houseprice",
                    listing_id=listing.source_listing_id,
                    data=data,
                    raw_json=listing.raw_data_json
                )
                stored_count += 1

            except Exception as e:
                logger.error(f"Failed to store listing {listing.source_listing_id}: {e}")
                results["errors"].append(f"Storage error: {e}")

        session.commit()
        results["listings_stored"] = stored_count

        # Calculate field availability percentages
        total = len(listings)
        for field, count in field_counts.items():
            results["field_availability"][field] = {
                "count": count,
                "percentage": round((count / total) * 100, 1) if total > 0 else 0
            }

        # Get sample listings for review
        for listing in listings[:3]:
            results["sample_listings"].append({
                "id": listing.source_listing_id,
                "address": listing.raw_address,
                "community": listing.raw_community,
                "district": listing.district,
                "price_wan": listing.asking_price_wan,
                "area_ping": listing.building_area_ping,
                "floor": f"{listing.floor}/{listing.total_floors}" if listing.floor else None,
                "rooms": listing.rooms,
                "building_type": listing.building_type,
                "url": listing.listing_url,
            })

        # Update scraping session
        scrape_session.status = "completed"
        scrape_session.completed_at = datetime.now()
        scrape_session.listings_scraped = len(listings)
        scrape_session.listings_new = stored_count
        session.commit()

        results["success"] = True
        logger.info(f"Successfully stored {stored_count} listings in database")

    except Exception as e:
        logger.error(f"Test failed: {e}")
        results["errors"].append(str(e))
        scrape_session.status = "failed"
        scrape_session.error_details_json = json.dumps({"error": str(e)})
        session.commit()

    finally:
        session.close()

    return results


def print_results(results: dict) -> None:
    """Print test results in a formatted way."""
    print("\n" + "=" * 60)
    print("HOUSEPRICE (5168) SCRAPER TEST RESULTS")
    print("=" * 60)

    print(f"\nStatus: {'SUCCESS' if results['success'] else 'FAILED'}")
    print(f"Listings scraped: {results['listings_scraped']}")
    print(f"Listings stored: {results['listings_stored']}")

    if results["errors"]:
        print(f"\nErrors ({len(results['errors'])}):")
        for error in results["errors"]:
            print(f"  - {error}")

    print("\n" + "-" * 40)
    print("FIELD AVAILABILITY")
    print("-" * 40)
    for field, stats in results["field_availability"].items():
        # Use ASCII characters for Windows compatibility
        filled = int(stats["percentage"] / 5)
        bar = "#" * filled + "-" * (20 - filled)
        print(f"  {field:20s} [{bar}] {stats['percentage']:5.1f}% ({stats['count']}/{results['listings_scraped']})")

    print("\n" + "-" * 40)
    print("SAMPLE LISTINGS")
    print("-" * 40)
    for i, listing in enumerate(results["sample_listings"], 1):
        print(f"\n{i}. ID: {listing['id']}")
        print(f"   Price: {listing['price_wan']}wan | Area: {listing['area_ping']}ping")
        print(f"   District: {listing['district']}")
        if listing['address']:
            addr = listing['address'][:50] + "..." if len(listing['address']) > 50 else listing['address']
            print(f"   Address: {addr}")
        if listing['community']:
            comm = listing['community'][:50] + "..." if len(listing['community']) > 50 else listing['community']
            print(f"   Community: {comm}")
        if listing['floor']:
            print(f"   Floor: {listing['floor']}")
        if listing['rooms']:
            print(f"   Rooms: {listing['rooms']}")
        print(f"   Type: {listing['building_type']}")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    results = test_houseprice_scraper(num_listings=15)
    print_results(results)

    # Save results to JSON
    output_path = project_root / "data" / "test_houseprice_results.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results["sample_listings"], f, ensure_ascii=False, indent=2)
    print(f"\nResults saved to: {output_path}")

    # Exit with error code if failed
    sys.exit(0 if results["success"] else 1)
