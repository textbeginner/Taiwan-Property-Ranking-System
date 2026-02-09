"""
Test script for Rakuya data parsing and storage.

Uses pre-extracted data from test_rakuya_raw.json to test parsing logic
and database storage without requiring Playwright.
"""

import sys
import os
import json
import re
import logging
from datetime import datetime
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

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


def parse_floor_string(floor_str: str) -> tuple:
    """Parse floor string like '3/12樓' into (floor, total_floors)."""
    if not floor_str:
        return None, None

    try:
        floor_str = floor_str.replace("樓", "")
        match = re.match(r"(\d+)(?:~\d+)?/(\d+)", floor_str)
        if match:
            return int(match.group(1)), int(match.group(2))
        match = re.match(r"B?\d+~?(\d+)?/(\d+)", floor_str)
        if match:
            return 1, int(match.group(2))
        match = re.match(r"(\d+)", floor_str)
        if match:
            return int(match.group(1)), None
    except Exception:
        pass
    return None, None


def parse_pattern(pattern_str: str) -> tuple:
    """Parse pattern string like '3房2廳2衛' into (rooms, halls, bathrooms)."""
    rooms, halls, bathrooms = None, None, None
    if not pattern_str:
        return rooms, halls, bathrooms
    try:
        match = re.search(r"(\d+)房", pattern_str)
        if match:
            rooms = int(match.group(1))
        match = re.search(r"(\d+)廳", pattern_str)
        if match:
            halls = int(match.group(1))
        match = re.search(r"(\d+)衛", pattern_str)
        if match:
            bathrooms = int(match.group(1))
    except Exception:
        pass
    return rooms, halls, bathrooms


def parse_age(age_str: str) -> int:
    """Parse building age string like '10年' into integer years."""
    if not age_str:
        return None
    try:
        match = re.search(r"(\d+(?:\.\d+)?)", age_str)
        if match:
            return int(float(match.group(1)))
    except Exception:
        pass
    return None


def parse_raw_item(item: dict) -> dict:
    """Parse a raw rakuya item into a listing dictionary."""
    listing_id = item.get("ehid", "")
    if not listing_id:
        return None

    # Extract price
    price_str = str(item.get("price_wan", "0")).replace(",", "")
    try:
        price_wan = float(price_str)
    except ValueError:
        price_wan = 0

    # Extract area
    spaces = item.get("spaces", {})
    area_str = spaces.get("總建", "0").replace("坪", "").replace(",", "")
    try:
        area_ping = float(area_str)
    except ValueError:
        area_ping = 0

    if price_wan <= 0 or area_ping <= 0:
        return None

    # Parse details
    details = item.get("details", [])

    # Building type
    building_type = "其他"
    for detail in details:
        if detail in BUILDING_TYPE_MAP:
            building_type = BUILDING_TYPE_MAP[detail]
            break

    # Room layout
    rooms, halls, bathrooms = None, None, None
    for detail in details:
        if "房" in detail and "廳" in detail:
            rooms, halls, bathrooms = parse_pattern(detail)
            break

    # Building age
    building_age = None
    for detail in details:
        if "年" in detail and ("房" not in detail):
            building_age = parse_age(detail)
            break

    # Floor
    floor_str = item.get("floor", "")
    floor, total_floors = parse_floor_string(floor_str)

    # Address and community
    district = item.get("district", "")
    road = item.get("road", "")
    community = item.get("community", "")

    raw_address = None
    if road:
        raw_address = f"桃園市{district}{road}" if district else road

    return {
        "listing_id": listing_id,
        "price_wan": price_wan,
        "area_ping": area_ping,
        "building_type": building_type,
        "rooms": rooms,
        "halls": halls,
        "bathrooms": bathrooms,
        "building_age": building_age,
        "floor": floor,
        "total_floors": total_floors,
        "district": district,
        "raw_address": raw_address,
        "raw_community": community if community else item.get("title", ""),
        "listing_url": item.get("link", ""),
        "raw_json": json.dumps(item, ensure_ascii=False),
    }


def test_rakuya_from_json(num_listings: int = 15) -> dict:
    """Test Rakuya parsing and storage using pre-extracted JSON data."""
    results = {
        "success": False,
        "listings_scraped": 0,
        "listings_stored": 0,
        "field_availability": {},
        "errors": [],
        "sample_listings": []
    }

    # Load raw data
    data_path = project_root / "data" / "test_rakuya_raw.json"
    if not data_path.exists():
        results["errors"].append(f"Data file not found: {data_path}")
        return results

    with open(data_path, "r", encoding="utf-8") as f:
        raw_listings = json.load(f)

    logger.info(f"Loaded {len(raw_listings)} raw listings from JSON")

    # Initialize database
    db_path = get_database_path("test_listings_multi.db")
    logger.info(f"Using database: {db_path}")
    init_database(db_path)

    # Create scraping session
    session = get_session(db_path)
    repo = ListingRepository(session)

    scrape_session = ScrapingSession(
        platform="rakuya",
        region="桃園市",
        status="running"
    )
    session.add(scrape_session)
    session.commit()

    try:
        # Parse and store listings
        parsed_listings = []
        for item in raw_listings[:num_listings]:
            parsed = parse_raw_item(item)
            if parsed:
                parsed_listings.append(parsed)

        results["listings_scraped"] = len(parsed_listings)
        logger.info(f"Parsed {len(parsed_listings)} listings")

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

        # Store listings
        stored_count = 0
        for listing in parsed_listings:
            try:
                # Track field availability
                if listing["raw_address"]:
                    field_counts["raw_address"] += 1
                if listing["raw_community"]:
                    field_counts["raw_community"] += 1
                if listing["district"]:
                    field_counts["district"] += 1
                if listing["floor"] is not None:
                    field_counts["floor"] += 1
                if listing["total_floors"] is not None:
                    field_counts["total_floors"] += 1
                if listing["rooms"] is not None:
                    field_counts["rooms"] += 1
                if listing["halls"] is not None:
                    field_counts["halls"] += 1
                if listing["bathrooms"] is not None:
                    field_counts["bathrooms"] += 1
                if listing["building_age"] is not None:
                    field_counts["building_age_years"] += 1
                if listing["building_type"] and listing["building_type"] != "其他":
                    field_counts["building_type"] += 1

                # Prepare data for storage
                data = {
                    "raw_address": listing["raw_address"],
                    "raw_community": listing["raw_community"],
                    "district": listing["district"],
                    "asking_price_wan": listing["price_wan"],
                    "building_area_ping": listing["area_ping"],
                    "floor": listing["floor"],
                    "total_floors": listing["total_floors"],
                    "rooms": listing["rooms"],
                    "halls": listing["halls"],
                    "bathrooms": listing["bathrooms"],
                    "building_age_years": listing["building_age"],
                    "building_type": listing["building_type"],
                    "listing_url": listing["listing_url"],
                }

                # Upsert into database
                repo.upsert_source_listing(
                    platform="rakuya",
                    listing_id=listing["listing_id"],
                    data=data,
                    raw_json=listing["raw_json"]
                )
                stored_count += 1

            except Exception as e:
                logger.error(f"Failed to store listing {listing['listing_id']}: {e}")
                results["errors"].append(f"Storage error: {e}")

        session.commit()
        results["listings_stored"] = stored_count

        # Calculate field availability percentages
        total = len(parsed_listings)
        for field, count in field_counts.items():
            results["field_availability"][field] = {
                "count": count,
                "percentage": round((count / total) * 100, 1) if total > 0 else 0
            }

        # Get sample listings
        for listing in parsed_listings[:3]:
            results["sample_listings"].append({
                "id": listing["listing_id"],
                "address": listing["raw_address"],
                "community": listing["raw_community"],
                "district": listing["district"],
                "price_wan": listing["price_wan"],
                "area_ping": listing["area_ping"],
                "floor": f"{listing['floor']}/{listing['total_floors']}" if listing["floor"] else None,
                "rooms": listing["rooms"],
                "building_type": listing["building_type"],
                "url": listing["listing_url"],
            })

        # Update scraping session
        scrape_session.status = "completed"
        scrape_session.completed_at = datetime.now()
        scrape_session.listings_scraped = len(parsed_listings)
        scrape_session.listings_new = stored_count
        session.commit()

        results["success"] = True
        logger.info(f"Successfully stored {stored_count} Rakuya listings in database")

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
    print("RAKUYA SCRAPER TEST RESULTS")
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
        filled = int(stats["percentage"] / 5)
        bar = "#" * filled + "-" * (20 - filled)
        print(f"  {field:20s} [{bar}] {stats['percentage']:5.1f}% ({stats['count']}/{results['listings_scraped']})")

    print("\n" + "-" * 40)
    print("SAMPLE LISTINGS")
    print("-" * 40)
    for i, listing in enumerate(results["sample_listings"], 1):
        print(f"\n{i}. ID: {listing['id']}")
        print(f"   Price: {listing['price_wan']}萬 | Area: {listing['area_ping']}坪")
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
    results = test_rakuya_from_json(num_listings=15)
    print_results(results)

    # Save results to JSON
    output_path = project_root / "data" / "test_rakuya_results.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results["sample_listings"], f, ensure_ascii=False, indent=2)
    print(f"\nResults saved to: {output_path}")

    # Exit with error code if failed
    sys.exit(0 if results["success"] else 1)
