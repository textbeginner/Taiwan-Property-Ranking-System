"""
Test script for cross-platform deduplication and price reconciliation.

Tests the three-tier fingerprinting and Bayesian price reconciliation
using the scraped test data.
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

from src.deduplication import (
    DeduplicationEngine, run_full_deduplication, generate_deduplication_report,
    generate_fingerprints, reconcile_prices, normalize_address,
    PLATFORM_RELIABILITY
)
from src.database.models import (
    init_database, get_session, SourceListing, CanonicalProperty,
    get_database_path
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_fingerprint_generation() -> dict:
    """
    Test fingerprint generation for source listings.

    Returns:
        Test results dictionary
    """
    results = {
        "success": False,
        "listings_tested": 0,
        "fingerprints_generated": 0,
        "sample_fingerprints": [],
        "errors": []
    }

    db_path = get_database_path("test_listings_multi.db")
    init_database(db_path)
    session = get_session(db_path)

    try:
        # Get all active listings
        listings = session.query(SourceListing).filter(
            SourceListing.is_active == True
        ).all()

        results["listings_tested"] = len(listings)
        logger.info(f"Testing fingerprint generation on {len(listings)} listings...")

        # Generate fingerprints
        for listing in listings:
            try:
                fp = generate_fingerprints(listing)

                # Store fingerprints
                listing.strong_hash = fp.strong_hash
                listing.medium_hash = fp.medium_hash
                listing.weak_hash = fp.weak_hash
                results["fingerprints_generated"] += 1

                # Collect samples
                if len(results["sample_fingerprints"]) < 5:
                    results["sample_fingerprints"].append({
                        "platform": listing.source_platform,
                        "listing_id": listing.source_listing_id,
                        "address": listing.raw_address[:50] if listing.raw_address else None,
                        "normalized_address": fp.normalized_address[:50] if fp.normalized_address else None,
                        "area": listing.building_area_ping,
                        "strong_hash": fp.strong_hash[:8],
                        "medium_hash": fp.medium_hash[:8],
                        "weak_hash": fp.weak_hash[:8],
                    })

            except Exception as e:
                results["errors"].append(f"Fingerprint error for {listing.id}: {e}")

        session.commit()
        results["success"] = results["fingerprints_generated"] == results["listings_tested"]

    except Exception as e:
        logger.error(f"Test failed: {e}")
        results["errors"].append(str(e))

    finally:
        session.close()

    return results


def test_duplicate_detection() -> dict:
    """
    Test duplicate detection across platforms.

    Returns:
        Test results dictionary
    """
    results = {
        "success": False,
        "strong_duplicates": 0,
        "medium_duplicates": 0,
        "weak_duplicates": 0,
        "duplicate_groups": [],
        "errors": []
    }

    db_path = get_database_path("test_listings_multi.db")
    session = get_session(db_path)

    try:
        engine = DeduplicationEngine(session)

        # Find duplicates at each tier
        for tier in ["strong", "medium", "weak"]:
            duplicates = engine.find_duplicates(match_tier=tier)
            results[f"{tier}_duplicates"] = len(duplicates)

            # Log duplicate groups
            for hash_value, listings in duplicates[:3]:
                group = {
                    "tier": tier,
                    "hash": hash_value[:8],
                    "count": len(listings),
                    "platforms": list(set(l.source_platform for l in listings)),
                    "listings": [
                        {
                            "platform": l.source_platform,
                            "id": l.source_listing_id,
                            "price": l.asking_price_wan,
                            "area": l.building_area_ping,
                        }
                        for l in listings[:3]
                    ]
                }
                results["duplicate_groups"].append(group)

        results["success"] = True

    except Exception as e:
        logger.error(f"Test failed: {e}")
        results["errors"].append(str(e))

    finally:
        session.close()

    return results


def test_price_reconciliation() -> dict:
    """
    Test price reconciliation logic.

    Returns:
        Test results dictionary
    """
    results = {
        "success": False,
        "tests": [],
        "errors": []
    }

    # Create mock listings for testing
    from src.scrapers.base import RawListing

    # Test 1: Single source
    class MockListing:
        def __init__(self, platform, price):
            self.source_platform = platform
            self.asking_price_wan = price

    try:
        # Test 1: Single source
        listings1 = [MockListing("591", 1500)]
        result1 = reconcile_prices(listings1)
        results["tests"].append({
            "test": "single_source",
            "input_prices": [1500],
            "reconciled_price": result1.reconciled_price_wan,
            "status": result1.price_status,
            "passed": result1.reconciled_price_wan == 1500
        })

        # Test 2: Consistent prices (variance < 3%)
        listings2 = [
            MockListing("591", 1500),
            MockListing("rakuya", 1520),
            MockListing("houseprice", 1490),
        ]
        result2 = reconcile_prices(listings2)
        results["tests"].append({
            "test": "consistent_prices",
            "input_prices": [1500, 1520, 1490],
            "reconciled_price": result2.reconciled_price_wan,
            "variance_pct": result2.price_variance_pct,
            "status": result2.price_status,
            "passed": result2.price_status == "CONSISTENT"
        })

        # Test 3: Minor variance (3-8%)
        listings3 = [
            MockListing("591", 1500),
            MockListing("rakuya", 1600),
            MockListing("houseprice", 1550),
        ]
        result3 = reconcile_prices(listings3)
        results["tests"].append({
            "test": "minor_variance",
            "input_prices": [1500, 1600, 1550],
            "reconciled_price": result3.reconciled_price_wan,
            "variance_pct": result3.price_variance_pct,
            "status": result3.price_status,
            "passed": result3.price_status in ["CONSISTENT", "MINOR_VARIANCE"]
        })

        # Test 4: Significant variance (8-15%)
        listings4 = [
            MockListing("591", 1500),
            MockListing("housefun", 1700),
        ]
        result4 = reconcile_prices(listings4)
        results["tests"].append({
            "test": "significant_variance",
            "input_prices": [1500, 1700],
            "reconciled_price": result4.reconciled_price_wan,
            "variance_pct": result4.price_variance_pct,
            "status": result4.price_status,
            "passed": result4.price_status in ["MINOR_VARIANCE", "SIGNIFICANT"]
        })

        # Test 5: Conflict (>15%)
        listings5 = [
            MockListing("591", 1000),
            MockListing("housefun", 1500),
        ]
        result5 = reconcile_prices(listings5)
        results["tests"].append({
            "test": "conflict_prices",
            "input_prices": [1000, 1500],
            "reconciled_price": result5.reconciled_price_wan,
            "variance_pct": result5.price_variance_pct,
            "status": result5.price_status,
            "passed": result5.price_status in ["SIGNIFICANT", "CONFLICT"]
        })

        # Check all tests passed
        results["success"] = all(t["passed"] for t in results["tests"])

    except Exception as e:
        logger.error(f"Test failed: {e}")
        results["errors"].append(str(e))

    return results


def test_full_deduplication() -> dict:
    """
    Test full deduplication pipeline.

    Returns:
        Test results dictionary
    """
    results = {
        "success": False,
        "stats": {},
        "report": {},
        "errors": []
    }

    try:
        db_path = get_database_path("test_listings_multi.db")

        # Run deduplication
        logger.info("Running full deduplication...")
        stats = run_full_deduplication(db_path)
        results["stats"] = stats

        # Generate report
        logger.info("Generating deduplication report...")
        report = generate_deduplication_report(db_path)
        results["report"] = report

        results["success"] = stats.get("canonical_properties_created", 0) > 0

    except Exception as e:
        logger.error(f"Test failed: {e}")
        results["errors"].append(str(e))

    return results


def print_results(test_name: str, results: dict) -> None:
    """Print test results in a formatted way."""
    print("\n" + "=" * 60)
    print(f"{test_name}")
    print("=" * 60)

    print(f"\nStatus: {'SUCCESS' if results['success'] else 'FAILED'}")

    if results.get("errors"):
        print(f"\nErrors ({len(results['errors'])}):")
        for error in results["errors"][:5]:
            print(f"  - {error}")

    # Print specific results based on test type
    if "fingerprints_generated" in results:
        print(f"\nListings tested: {results['listings_tested']}")
        print(f"Fingerprints generated: {results['fingerprints_generated']}")
        if results.get("sample_fingerprints"):
            print("\nSample fingerprints:")
            for fp in results["sample_fingerprints"]:
                print(f"  - {fp['platform']}: {fp['strong_hash']}... (area={fp['area']})")

    if "strong_duplicates" in results:
        print(f"\nDuplicates found:")
        print(f"  Strong tier: {results['strong_duplicates']}")
        print(f"  Medium tier: {results['medium_duplicates']}")
        print(f"  Weak tier: {results['weak_duplicates']}")

        if results.get("duplicate_groups"):
            print("\nSample duplicate groups:")
            for group in results["duplicate_groups"][:3]:
                print(f"  - {group['tier']} ({group['count']} listings from {group['platforms']})")

    if "tests" in results:
        print("\nPrice reconciliation tests:")
        for test in results["tests"]:
            status = "PASS" if test["passed"] else "FAIL"
            print(f"  [{status}] {test['test']}: {test['reconciled_price']} ({test['status']})")

    if "stats" in results and results["stats"]:
        print("\nDeduplication statistics:")
        for key, value in results["stats"].items():
            if key != "errors":
                print(f"  {key}: {value}")

    if "report" in results and results["report"]:
        print("\nDeduplication report:")
        report = results["report"]
        if report.get("platform_listings"):
            print("  Platform listings:")
            for platform, count in report["platform_listings"].items():
                print(f"    - {platform}: {count}")
        if report.get("canonical_properties"):
            print(f"  Canonical properties: {report['canonical_properties']}")
        if report.get("quality_grades"):
            print("  Quality grades:")
            for grade, count in report["quality_grades"].items():
                print(f"    - Grade {grade}: {count}")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    print("\n" + "#" * 60)
    print("# DEDUPLICATION TEST SUITE")
    print("#" * 60)

    # Test 1: Fingerprint generation
    print("\n[1/4] Testing fingerprint generation...")
    fp_results = test_fingerprint_generation()
    print_results("FINGERPRINT GENERATION TEST", fp_results)

    # Test 2: Duplicate detection
    print("\n[2/4] Testing duplicate detection...")
    dup_results = test_duplicate_detection()
    print_results("DUPLICATE DETECTION TEST", dup_results)

    # Test 3: Price reconciliation
    print("\n[3/4] Testing price reconciliation...")
    price_results = test_price_reconciliation()
    print_results("PRICE RECONCILIATION TEST", price_results)

    # Test 4: Full deduplication
    print("\n[4/4] Testing full deduplication pipeline...")
    dedup_results = test_full_deduplication()
    print_results("FULL DEDUPLICATION TEST", dedup_results)

    # Summary
    all_passed = all([
        fp_results["success"],
        dup_results["success"],
        price_results["success"],
        dedup_results["success"]
    ])

    print("\n" + "#" * 60)
    print(f"# OVERALL RESULT: {'ALL TESTS PASSED' if all_passed else 'SOME TESTS FAILED'}")
    print("#" * 60)

    sys.exit(0 if all_passed else 1)
