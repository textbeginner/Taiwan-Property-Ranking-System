"""
Test script for ML feature computation.

Tests feature extraction from scraped listings and generates
an availability report to assess ML readiness.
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

from src.features import (
    compute_features_from_source_listing,
    compute_features_from_canonical_property,
    generate_feature_availability_report,
    compute_age_features,
    compute_floor_features,
    compute_all_features,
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


def test_age_features() -> dict:
    """
    Test age feature computation.

    Returns:
        Test results dictionary
    """
    results = {
        "success": False,
        "tests": [],
        "errors": []
    }

    try:
        # Test various age scenarios
        test_cases = [
            (None, "null_age"),
            (0, "brand_new"),
            (5, "new_building"),
            (15, "shin_gu_wu"),
            (25, "old"),
            (45, "aged"),
            (60, "ancient"),
        ]

        for age, description in test_cases:
            feats = compute_age_features(age)

            test_result = {
                "description": description,
                "age": age,
                "is_new_building": feats.get("is_new_building"),
                "is_shin_gu_wu": feats.get("is_shin_gu_wu"),
                "is_post_2003": feats.get("is_post_2003"),
                "age_category": feats.get("age_category"),
                "passed": True
            }

            # Validate expected results
            if age is not None:
                if age <= 5 and feats["is_new_building"] != 1:
                    test_result["passed"] = False
                if 10 <= age <= 20 and feats["is_shin_gu_wu"] != 1:
                    test_result["passed"] = False

            results["tests"].append(test_result)

        results["success"] = all(t["passed"] for t in results["tests"])

    except Exception as e:
        logger.error(f"Test failed: {e}")
        results["errors"].append(str(e))

    return results


def test_floor_features() -> dict:
    """
    Test floor feature computation.

    Returns:
        Test results dictionary
    """
    results = {
        "success": False,
        "tests": [],
        "errors": []
    }

    try:
        test_cases = [
            (None, None, "both_null"),
            (1, 10, "ground_floor"),
            (10, 10, "top_floor"),
            (5, 10, "mid_floor"),
            (15, 20, "high_floor"),
        ]

        for floor, total, description in test_cases:
            feats = compute_floor_features(floor, total)

            test_result = {
                "description": description,
                "floor": floor,
                "total_floors": total,
                "floor_ratio": feats.get("floor_ratio"),
                "is_ground_floor": feats.get("is_ground_floor"),
                "is_top_floor": feats.get("is_top_floor"),
                "is_high_floor": feats.get("is_high_floor"),
                "passed": True
            }

            # Validate
            if floor is not None and total is not None:
                if floor == 1 and feats["is_ground_floor"] != 1:
                    test_result["passed"] = False
                if floor == total and feats["is_top_floor"] != 1:
                    test_result["passed"] = False

            results["tests"].append(test_result)

        results["success"] = all(t["passed"] for t in results["tests"])

    except Exception as e:
        logger.error(f"Test failed: {e}")
        results["errors"].append(str(e))

    return results


def test_source_listing_features() -> dict:
    """
    Test feature computation from source listings.

    Returns:
        Test results dictionary
    """
    results = {
        "success": False,
        "listings_tested": 0,
        "feature_sets": [],
        "availability_report": {},
        "sample_features": [],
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
        logger.info(f"Testing feature computation on {len(listings)} source listings...")

        feature_sets = []
        for listing in listings:
            try:
                fs = compute_features_from_source_listing(listing)
                feature_sets.append(fs)

                # Collect samples
                if len(results["sample_features"]) < 3:
                    results["sample_features"].append({
                        "platform": listing.source_platform,
                        "listing_id": listing.source_listing_id,
                        "availability_score": round(fs.availability_score, 3),
                        "available_features": fs.available_count,
                        "total_features": fs.total_count,
                        "missing_mandatory": fs.missing_mandatory,
                        "missing_optional": fs.missing_optional[:3],
                    })

            except Exception as e:
                results["errors"].append(f"Feature error for {listing.id}: {e}")

        results["feature_sets"] = feature_sets

        # Generate availability report
        if feature_sets:
            results["availability_report"] = generate_feature_availability_report(feature_sets)

        results["success"] = len(feature_sets) == len(listings)

    except Exception as e:
        logger.error(f"Test failed: {e}")
        results["errors"].append(str(e))

    finally:
        session.close()

    return results


def test_canonical_property_features() -> dict:
    """
    Test feature computation from canonical properties.

    Returns:
        Test results dictionary
    """
    results = {
        "success": False,
        "properties_tested": 0,
        "feature_sets": [],
        "availability_report": {},
        "sample_features": [],
        "errors": []
    }

    db_path = get_database_path("test_listings_multi.db")
    session = get_session(db_path)

    try:
        # Get all canonical properties
        properties = session.query(CanonicalProperty).all()

        results["properties_tested"] = len(properties)
        logger.info(f"Testing feature computation on {len(properties)} canonical properties...")

        feature_sets = []
        for prop in properties:
            try:
                fs = compute_features_from_canonical_property(prop)
                feature_sets.append(fs)

                # Collect samples
                if len(results["sample_features"]) < 3:
                    results["sample_features"].append({
                        "canonical_id": prop.canonical_id,
                        "quality_grade": prop.data_quality_grade,
                        "availability_score": round(fs.availability_score, 3),
                        "available_features": fs.available_count,
                        "total_features": fs.total_count,
                        "missing_mandatory": fs.missing_mandatory,
                    })

            except Exception as e:
                results["errors"].append(f"Feature error for {prop.canonical_id}: {e}")

        results["feature_sets"] = feature_sets

        # Generate availability report
        if feature_sets:
            results["availability_report"] = generate_feature_availability_report(feature_sets)

        results["success"] = len(feature_sets) == len(properties)

    except Exception as e:
        logger.error(f"Test failed: {e}")
        results["errors"].append(str(e))

    finally:
        session.close()

    return results


def print_results(test_name: str, results: dict) -> None:
    """Print test results in a formatted way."""
    print("\n" + "=" * 60)
    print(f"{test_name}")
    print("=" * 60)

    print(f"\nStatus: {'SUCCESS' if results['success'] else 'FAILED'}")

    if results.get("errors"):
        print(f"\nErrors ({len(results['errors'])}):")
        for error in results["errors"][:3]:
            print(f"  - {error}")

    # Print specific results
    if "tests" in results:
        print("\nTest cases:")
        for test in results["tests"]:
            status = "PASS" if test.get("passed", True) else "FAIL"
            print(f"  [{status}] {test.get('description', 'unknown')}")
            if "age" in test:
                print(f"        age={test.get('age')}, category={test.get('age_category')}")
            elif "floor" in test:
                print(f"        floor={test.get('floor')}/{test.get('total_floors')}, ratio={test.get('floor_ratio')}")

    if "listings_tested" in results:
        print(f"\nListings tested: {results['listings_tested']}")

    if "properties_tested" in results:
        print(f"\nProperties tested: {results['properties_tested']}")

    if "sample_features" in results and results["sample_features"]:
        print("\nSample feature sets:")
        for sample in results["sample_features"]:
            print(f"  - {sample.get('platform', sample.get('canonical_id', 'unknown'))}")
            print(f"    Availability: {sample['availability_score']:.1%} ({sample['available_features']}/{sample['total_features']})")
            if sample.get("missing_mandatory"):
                print(f"    Missing mandatory: {sample['missing_mandatory']}")

    if "availability_report" in results and results["availability_report"]:
        report = results["availability_report"]
        print("\n" + "-" * 40)
        print("FEATURE AVAILABILITY REPORT")
        print("-" * 40)
        print(f"  Total properties: {report['total_properties']}")
        print(f"  Average availability score: {report['average_availability_score']:.1%}")
        print(f"  ML-ready properties: {report['ml_ready_count']} ({report['ml_ready_percentage']}%)")

        # Show top available features
        if report.get("features"):
            print("\n  Top features by availability:")
            sorted_feats = sorted(
                report["features"].items(),
                key=lambda x: x[1]["percentage"],
                reverse=True
            )[:10]
            for feat_name, stats in sorted_feats:
                bar_len = int(stats["percentage"] / 5)
                bar = "#" * bar_len + "-" * (20 - bar_len)
                print(f"    {feat_name:25s} [{bar}] {stats['percentage']:5.1f}%")

            # Show least available features
            print("\n  Features with lowest availability:")
            sorted_feats = sorted(
                report["features"].items(),
                key=lambda x: x[1]["percentage"]
            )[:5]
            for feat_name, stats in sorted_feats:
                bar_len = int(stats["percentage"] / 5)
                bar = "#" * bar_len + "-" * (20 - bar_len)
                print(f"    {feat_name:25s} [{bar}] {stats['percentage']:5.1f}%")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    print("\n" + "#" * 60)
    print("# ML FEATURE COMPUTATION TEST SUITE")
    print("#" * 60)

    # Test 1: Age features
    print("\n[1/4] Testing age feature computation...")
    age_results = test_age_features()
    print_results("AGE FEATURES TEST", age_results)

    # Test 2: Floor features
    print("\n[2/4] Testing floor feature computation...")
    floor_results = test_floor_features()
    print_results("FLOOR FEATURES TEST", floor_results)

    # Test 3: Source listing features
    print("\n[3/4] Testing source listing features...")
    source_results = test_source_listing_features()
    print_results("SOURCE LISTING FEATURES TEST", source_results)

    # Test 4: Canonical property features
    print("\n[4/4] Testing canonical property features...")
    canonical_results = test_canonical_property_features()
    print_results("CANONICAL PROPERTY FEATURES TEST", canonical_results)

    # Summary
    all_passed = all([
        age_results["success"],
        floor_results["success"],
        source_results["success"],
        canonical_results["success"]
    ])

    print("\n" + "#" * 60)
    print(f"# OVERALL RESULT: {'ALL TESTS PASSED' if all_passed else 'SOME TESTS FAILED'}")
    print("#" * 60)

    # Save detailed report
    report = {
        "timestamp": datetime.now().isoformat(),
        "source_listings": source_results.get("availability_report", {}),
        "canonical_properties": canonical_results.get("availability_report", {}),
    }

    output_path = project_root / "data" / "feature_availability_report.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"\nDetailed report saved to: {output_path}")

    sys.exit(0 if all_passed else 1)
