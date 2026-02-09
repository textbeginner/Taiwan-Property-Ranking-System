"""
Cross-platform deduplication and price reconciliation module.

Implements three-tier fingerprinting for property matching:
- Tier 1 (Strong): Exact match on address, area, floor, rooms
- Tier 2 (Medium): Fuzzy match with tolerance
- Tier 3 (Weak): District + area range + type

Price reconciliation uses Bayesian weighting based on platform reliability.
"""

import hashlib
import json
import logging
import re
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

from sqlalchemy import func
from sqlalchemy.orm import Session

from src.database.models import (
    SourceListing, CanonicalProperty, FieldConfidence,
    InferenceAuditTrail, get_session, get_database_path, init_database
)

logger = logging.getLogger(__name__)


# =============================================================================
# Platform Reliability Scores
# =============================================================================

PLATFORM_RELIABILITY = {
    "591": 0.90,
    "rakuya": 0.85,
    "leju": 0.80,
    "houseprice": 0.75,
    "housefun": 0.70,
}

# Default reliability for unknown platforms
DEFAULT_RELIABILITY = 0.60


# =============================================================================
# Fingerprint Generator
# =============================================================================

@dataclass
class FingerprintResult:
    """Result of fingerprint generation."""
    strong_hash: str
    medium_hash: str
    weak_hash: str
    normalized_address: str
    area_bucket_strong: int  # Area rounded to 0.5 ping
    area_bucket_medium: int  # Area rounded to 2 ping
    area_bucket_weak: int    # Area rounded to 5 ping


def normalize_address(address: str) -> str:
    """
    Normalize an address for comparison.

    - Removes spaces, punctuation
    - Standardizes Chinese characters
    - Converts to lowercase

    Args:
        address: Raw address string

    Returns:
        Normalized address string
    """
    if not address:
        return ""

    # Remove common noise
    address = address.strip()
    address = re.sub(r'[\s\-\,\.\/\\]+', '', address)

    # Standardize traditional/simplified variants
    replacements = {
        '臺': '台',
        '巿': '市',
        '號': '号',
    }
    for old, new in replacements.items():
        address = address.replace(old, new)

    # Remove floor/room suffixes that don't affect matching
    address = re.sub(r'\d+樓$', '', address)
    address = re.sub(r'之\d+$', '', address)

    return address.lower()


def generate_fingerprints(listing: SourceListing) -> FingerprintResult:
    """
    Generate three-tier fingerprints for a listing.

    Args:
        listing: Source listing to fingerprint

    Returns:
        FingerprintResult with all three hash levels
    """
    # Normalize address
    norm_addr = normalize_address(listing.raw_address or "")

    # Area buckets
    area = listing.building_area_ping or 0
    area_bucket_strong = int(area * 2) / 2  # 0.5 ping precision
    area_bucket_medium = int(area / 2) * 2  # 2 ping precision
    area_bucket_weak = int(area / 5) * 5    # 5 ping precision

    # Floor normalization
    floor = listing.floor if listing.floor else 0
    total_floors = listing.total_floors if listing.total_floors else 0
    rooms = listing.rooms if listing.rooms else 0

    # District
    district = listing.district or ""

    # Building type
    building_type = listing.building_type or "其他"

    # =================================
    # Tier 1: Strong Hash (95%+ match)
    # =================================
    # Components: normalized_address | area_±0.5ping | floor | total_floors | rooms
    strong_components = [
        norm_addr,
        f"{area_bucket_strong:.1f}",
        str(floor),
        str(total_floors),
        str(rooms),
    ]
    strong_hash = hashlib.md5("|".join(strong_components).encode()).hexdigest()

    # =================================
    # Tier 2: Medium Hash (85-94% match)
    # =================================
    # Components: normalized_address | area_±2ping | floor_±1
    floor_bucket = (floor // 2) * 2  # Round to nearest 2
    medium_components = [
        norm_addr,
        f"{area_bucket_medium:.0f}",
        str(floor_bucket),
    ]
    medium_hash = hashlib.md5("|".join(medium_components).encode()).hexdigest()

    # =================================
    # Tier 3: Weak Hash (70-84% match)
    # =================================
    # Components: district | area_±5ping | building_type
    weak_components = [
        district,
        f"{area_bucket_weak:.0f}",
        building_type,
    ]
    weak_hash = hashlib.md5("|".join(weak_components).encode()).hexdigest()

    return FingerprintResult(
        strong_hash=strong_hash,
        medium_hash=medium_hash,
        weak_hash=weak_hash,
        normalized_address=norm_addr,
        area_bucket_strong=int(area_bucket_strong * 10),
        area_bucket_medium=int(area_bucket_medium),
        area_bucket_weak=int(area_bucket_weak),
    )


# =============================================================================
# Secondary Verification Classes
# =============================================================================

@dataclass
class VerificationResult:
    """Result of secondary verification for hash matches."""
    is_confirmed_match: bool
    similarity_score: float
    confidence: float
    issues: List[str]
    recommendation: str  # "merge", "review", "reject"


@dataclass
class CollisionAlert:
    """Alert for potential hash collision."""
    hash_type: str  # "strong", "medium", "weak"
    hash_value: str
    listing_ids: List[int]
    similarity_score: float
    reason: str


@dataclass
class NearMiss:
    """Potential duplicate that didn't match on hash."""
    listing_id_1: int
    listing_id_2: int
    similarity_score: float
    matching_fields: List[str]
    differing_fields: List[str]
    recommendation: str


class SecondaryVerifier:
    """
    Secondary verification for hash matches.

    Provides additional verification beyond hash matching to catch
    hash collisions and confirm true matches.
    """

    def __init__(self, session=None):
        self.session = session

    def verify_strong_match(
        self,
        listing1: SourceListing,
        listing2: SourceListing
    ) -> VerificationResult:
        """
        Verify that two listings with matching strong hash are truly the same property.

        Args:
            listing1: First listing
            listing2: Second listing

        Returns:
            VerificationResult with confirmation status
        """
        issues = []
        similarity_score = 0.0
        field_matches = 0
        field_total = 0

        # Check address similarity
        addr1 = normalize_address(listing1.raw_address or "")
        addr2 = normalize_address(listing2.raw_address or "")
        if addr1 and addr2:
            field_total += 1
            if addr1 == addr2:
                field_matches += 1
            elif self._address_similarity(addr1, addr2) > 0.8:
                field_matches += 0.8
            else:
                issues.append(f"Address mismatch: '{listing1.raw_address}' vs '{listing2.raw_address}'")

        # Check area (allow 5% tolerance)
        if listing1.building_area_ping and listing2.building_area_ping:
            field_total += 1
            area_diff = abs(listing1.building_area_ping - listing2.building_area_ping)
            area_avg = (listing1.building_area_ping + listing2.building_area_ping) / 2
            if area_diff / area_avg < 0.05:
                field_matches += 1
            elif area_diff / area_avg < 0.10:
                field_matches += 0.7
                issues.append(f"Area differs by {area_diff:.1f} ping ({area_diff/area_avg*100:.1f}%)")
            else:
                issues.append(f"Significant area difference: {listing1.building_area_ping} vs {listing2.building_area_ping}")

        # Check floor
        if listing1.floor is not None and listing2.floor is not None:
            field_total += 1
            if listing1.floor == listing2.floor:
                field_matches += 1
            elif abs(listing1.floor - listing2.floor) == 1:
                field_matches += 0.5
                issues.append(f"Floor off by 1: {listing1.floor} vs {listing2.floor}")
            else:
                issues.append(f"Floor mismatch: {listing1.floor} vs {listing2.floor}")

        # Check total floors
        if listing1.total_floors and listing2.total_floors:
            field_total += 1
            if listing1.total_floors == listing2.total_floors:
                field_matches += 1
            else:
                issues.append(f"Total floors mismatch: {listing1.total_floors} vs {listing2.total_floors}")

        # Check rooms
        if listing1.rooms and listing2.rooms:
            field_total += 1
            if listing1.rooms == listing2.rooms:
                field_matches += 1
            else:
                issues.append(f"Rooms mismatch: {listing1.rooms} vs {listing2.rooms}")

        # Calculate similarity score
        if field_total > 0:
            similarity_score = field_matches / field_total
        else:
            similarity_score = 0.5  # No fields to compare

        # Determine confidence and recommendation
        if similarity_score >= 0.9:
            is_match = True
            confidence = 0.95
            recommendation = "merge"
        elif similarity_score >= 0.7:
            is_match = True
            confidence = 0.85
            recommendation = "merge"
        elif similarity_score >= 0.5:
            is_match = False
            confidence = 0.70
            recommendation = "review"
        else:
            is_match = False
            confidence = 0.60
            recommendation = "reject"

        return VerificationResult(
            is_confirmed_match=is_match,
            similarity_score=similarity_score,
            confidence=confidence,
            issues=issues,
            recommendation=recommendation
        )

    def compute_similarity_score(
        self,
        listing1: SourceListing,
        listing2: SourceListing
    ) -> float:
        """
        Compute overall similarity score between two listings.

        Args:
            listing1: First listing
            listing2: Second listing

        Returns:
            Similarity score between 0 and 1
        """
        result = self.verify_strong_match(listing1, listing2)
        return result.similarity_score

    def detect_hash_collision(
        self,
        listings: List[SourceListing]
    ) -> List[CollisionAlert]:
        """
        Detect potential hash collisions in a group of matched listings.

        Args:
            listings: Listings that matched on the same hash

        Returns:
            List of CollisionAlert for potential collisions
        """
        alerts = []

        if len(listings) < 2:
            return alerts

        # Verify all pairs
        for i in range(len(listings)):
            for j in range(i + 1, len(listings)):
                result = self.verify_strong_match(listings[i], listings[j])
                if not result.is_confirmed_match:
                    alerts.append(CollisionAlert(
                        hash_type="strong",
                        hash_value=listings[i].strong_hash,
                        listing_ids=[listings[i].id, listings[j].id],
                        similarity_score=result.similarity_score,
                        reason="; ".join(result.issues)
                    ))

        return alerts

    def _address_similarity(self, addr1: str, addr2: str) -> float:
        """Calculate simple address similarity."""
        if not addr1 or not addr2:
            return 0.0

        # Character-level Jaccard similarity
        chars1 = set(addr1)
        chars2 = set(addr2)
        intersection = len(chars1 & chars2)
        union = len(chars1 | chars2)

        return intersection / union if union > 0 else 0.0


class FalseNegativeDetector:
    """
    Detects potential missed duplicates (false negatives).

    Looks for listings that should be duplicates but didn't match
    due to data inconsistencies.
    """

    def __init__(self, session=None):
        self.session = session
        self.verifier = SecondaryVerifier(session)

    def find_near_misses(
        self,
        listing: SourceListing,
        candidates: List[SourceListing],
        threshold: float = 0.6
    ) -> List[NearMiss]:
        """
        Find listings that are close to matching but didn't hash together.

        Args:
            listing: Target listing
            candidates: Candidate listings to check
            threshold: Minimum similarity to report

        Returns:
            List of NearMiss objects
        """
        near_misses = []

        for candidate in candidates:
            # Skip same listing
            if listing.id == candidate.id:
                continue

            # Skip if already matched on hash
            if (listing.strong_hash == candidate.strong_hash or
                listing.medium_hash == candidate.medium_hash):
                continue

            # Calculate similarity
            similarity = self.verifier.compute_similarity_score(listing, candidate)

            if similarity >= threshold:
                matching, differing = self._compare_fields(listing, candidate)

                recommendation = "investigate" if similarity >= 0.8 else "monitor"

                near_misses.append(NearMiss(
                    listing_id_1=listing.id,
                    listing_id_2=candidate.id,
                    similarity_score=similarity,
                    matching_fields=matching,
                    differing_fields=differing,
                    recommendation=recommendation
                ))

        # Sort by similarity descending
        near_misses.sort(key=lambda x: x.similarity_score, reverse=True)
        return near_misses

    def find_potential_duplicates_by_proximity(
        self,
        listings: List[SourceListing],
        radius_meters: float = 100
    ) -> List[NearMiss]:
        """
        Find potential duplicates based on geographic proximity.

        Args:
            listings: Listings to check
            radius_meters: Maximum distance to consider

        Returns:
            List of NearMiss objects
        """
        near_misses = []

        for i in range(len(listings)):
            for j in range(i + 1, len(listings)):
                listing1 = listings[i]
                listing2 = listings[j]

                # Skip if already matched
                if listing1.strong_hash == listing2.strong_hash:
                    continue

                # Check if both have coordinates
                if not all([listing1.lat, listing1.lon, listing2.lat, listing2.lon]):
                    continue

                # Calculate distance (approximate meters)
                lat_diff = abs(listing1.lat - listing2.lat) * 111000  # ~111km per degree lat
                lon_diff = abs(listing1.lon - listing2.lon) * 85000   # ~85km at Taiwan lat
                distance = (lat_diff ** 2 + lon_diff ** 2) ** 0.5

                if distance <= radius_meters:
                    # Check area similarity
                    if listing1.building_area_ping and listing2.building_area_ping:
                        area_diff_pct = abs(
                            listing1.building_area_ping - listing2.building_area_ping
                        ) / max(listing1.building_area_ping, listing2.building_area_ping)

                        if area_diff_pct < 0.10:  # Within 10% area
                            similarity = 0.7 + (0.2 * (1 - area_diff_pct))
                            matching, differing = self._compare_fields(listing1, listing2)

                            near_misses.append(NearMiss(
                                listing_id_1=listing1.id,
                                listing_id_2=listing2.id,
                                similarity_score=similarity,
                                matching_fields=matching + [f"proximity:{distance:.0f}m"],
                                differing_fields=differing,
                                recommendation="investigate"
                            ))

        return near_misses

    def suggest_manual_review(
        self,
        listings: List[SourceListing],
        limit: int = 20
    ) -> List[NearMiss]:
        """
        Suggest listings for manual review based on potential matches.

        Args:
            listings: All listings to analyze
            limit: Maximum number of suggestions

        Returns:
            List of NearMiss suggestions
        """
        all_near_misses = []

        # Group by district for efficiency
        by_district = {}
        for listing in listings:
            district = listing.district or "unknown"
            if district not in by_district:
                by_district[district] = []
            by_district[district].append(listing)

        # Find near misses within each district
        for district, district_listings in by_district.items():
            if len(district_listings) < 2:
                continue

            for listing in district_listings:
                candidates = [l for l in district_listings if l.id != listing.id]
                near_misses = self.find_near_misses(listing, candidates, threshold=0.7)
                all_near_misses.extend(near_misses)

        # Deduplicate (same pair appears twice)
        seen_pairs = set()
        unique_misses = []
        for nm in all_near_misses:
            pair = tuple(sorted([nm.listing_id_1, nm.listing_id_2]))
            if pair not in seen_pairs:
                seen_pairs.add(pair)
                unique_misses.append(nm)

        # Sort and limit
        unique_misses.sort(key=lambda x: x.similarity_score, reverse=True)
        return unique_misses[:limit]

    def _compare_fields(
        self,
        listing1: SourceListing,
        listing2: SourceListing
    ) -> Tuple[List[str], List[str]]:
        """Compare fields between two listings."""
        matching = []
        differing = []

        fields = [
            ("district", lambda l: l.district),
            ("building_type", lambda l: l.building_type),
            ("floor", lambda l: l.floor),
            ("total_floors", lambda l: l.total_floors),
            ("rooms", lambda l: l.rooms),
        ]

        for name, getter in fields:
            v1 = getter(listing1)
            v2 = getter(listing2)
            if v1 is not None and v2 is not None:
                if v1 == v2:
                    matching.append(name)
                else:
                    differing.append(name)

        return matching, differing


class PriceOutlierDetector:
    """
    Detects and handles price outliers in multi-source data.

    Uses statistical methods to identify prices that are significantly
    different from the group.
    """

    def __init__(self, iqr_multiplier: float = 1.5):
        """
        Initialize detector.

        Args:
            iqr_multiplier: Multiplier for IQR in outlier detection
        """
        self.iqr_multiplier = iqr_multiplier

    def detect_outlier(
        self,
        price: float,
        other_prices: List[float]
    ) -> Tuple[bool, float, str]:
        """
        Detect if a price is an outlier compared to others.

        Args:
            price: Price to check
            other_prices: Other prices to compare against

        Returns:
            Tuple of (is_outlier, z_score, reason)
        """
        if not other_prices:
            return False, 0.0, "no_comparison"

        all_prices = [price] + other_prices

        # Calculate statistics
        mean = sum(all_prices) / len(all_prices)
        variance = sum((p - mean) ** 2 for p in all_prices) / len(all_prices)
        std = variance ** 0.5 if variance > 0 else 0

        if std == 0:
            return False, 0.0, "zero_variance"

        # Calculate z-score
        z_score = (price - mean) / std

        # Use IQR method as well
        sorted_prices = sorted(all_prices)
        n = len(sorted_prices)
        q1 = sorted_prices[n // 4]
        q3 = sorted_prices[3 * n // 4]
        iqr = q3 - q1

        lower_bound = q1 - self.iqr_multiplier * iqr
        upper_bound = q3 + self.iqr_multiplier * iqr

        # Determine outlier status
        if abs(z_score) > 3:
            return True, z_score, "extreme_z_score"
        elif price < lower_bound:
            return True, z_score, "below_iqr_bound"
        elif price > upper_bound:
            return True, z_score, "above_iqr_bound"
        elif abs(z_score) > 2:
            return False, z_score, "borderline_outlier"
        else:
            return False, z_score, "within_normal_range"

    def compute_zscore(self, price: float, prices: List[float]) -> float:
        """
        Compute z-score of a price within a list.

        Args:
            price: Price to score
            prices: All prices in the group

        Returns:
            Z-score value
        """
        if not prices:
            return 0.0

        mean = sum(prices) / len(prices)
        variance = sum((p - mean) ** 2 for p in prices) / len(prices)
        std = variance ** 0.5 if variance > 0 else 0

        return (price - mean) / std if std > 0 else 0.0

    def suggest_reconciliation_strategy(
        self,
        prices: List[Tuple[float, str]]  # (price, platform) pairs
    ) -> Dict[str, Any]:
        """
        Suggest strategy for reconciling prices with potential outliers.

        Args:
            prices: List of (price, platform) tuples

        Returns:
            Strategy recommendation
        """
        if not prices:
            return {"strategy": "no_prices", "action": "reject"}

        if len(prices) == 1:
            return {
                "strategy": "single_source",
                "action": "use_as_is",
                "price": prices[0][0],
                "source": prices[0][1]
            }

        price_values = [p for p, _ in prices]

        # Check for outliers
        outliers = []
        non_outliers = []

        for price, platform in prices:
            others = [p for p, pl in prices if pl != platform]
            is_outlier, z_score, reason = self.detect_outlier(price, others)

            if is_outlier:
                outliers.append({
                    "price": price,
                    "platform": platform,
                    "z_score": z_score,
                    "reason": reason
                })
            else:
                non_outliers.append({"price": price, "platform": platform})

        if not outliers:
            # No outliers - use standard reconciliation
            return {
                "strategy": "standard_weighted",
                "action": "reconcile_all",
                "prices": prices,
                "outliers": []
            }
        elif len(non_outliers) >= 2:
            # Have outliers but enough non-outliers
            return {
                "strategy": "exclude_outliers",
                "action": "reconcile_non_outliers",
                "prices": [(d["price"], d["platform"]) for d in non_outliers],
                "excluded": outliers
            }
        else:
            # Too few non-outliers
            return {
                "strategy": "flag_for_review",
                "action": "manual_review",
                "prices": prices,
                "outliers": outliers,
                "reason": "insufficient_consensus"
            }

    def filter_outliers(
        self,
        prices: List[float]
    ) -> Tuple[List[float], List[int]]:
        """
        Filter outliers from a list of prices.

        Args:
            prices: List of prices

        Returns:
            Tuple of (filtered_prices, outlier_indices)
        """
        if len(prices) < 3:
            return prices, []

        filtered = []
        outlier_indices = []

        for i, price in enumerate(prices):
            others = [p for j, p in enumerate(prices) if j != i]
            is_outlier, _, _ = self.detect_outlier(price, others)

            if is_outlier:
                outlier_indices.append(i)
            else:
                filtered.append(price)

        return filtered, outlier_indices


# =============================================================================
# Price Reconciliation
# =============================================================================

@dataclass
class PriceReconciliationResult:
    """Result of Bayesian price reconciliation."""
    reconciled_price_wan: float
    reconciled_price_std: float
    price_variance_pct: float
    price_status: str  # CONSISTENT, MINOR_VARIANCE, SIGNIFICANT, CONFLICT
    source_weights: Dict[str, float]


def reconcile_prices(
    listings: List[SourceListing],
    platform_reliability: Optional[Dict[str, float]] = None
) -> PriceReconciliationResult:
    """
    Reconcile prices from multiple sources using Bayesian weighting.

    Formula: reconciled_price = Σ(price_i × precision_i) / Σ(precision_i)
    where precision_i = platform_reliability / price_variance

    Args:
        listings: List of source listings for the same property
        platform_reliability: Platform reliability scores (uses defaults if None)

    Returns:
        PriceReconciliationResult with reconciled price and metadata
    """
    if not listings:
        raise ValueError("Cannot reconcile prices for empty listing list")

    reliability = platform_reliability or PLATFORM_RELIABILITY

    # Extract prices and platforms
    prices = []
    platforms = []
    for listing in listings:
        if listing.asking_price_wan and listing.asking_price_wan > 0:
            prices.append(listing.asking_price_wan)
            platforms.append(listing.source_platform)

    if not prices:
        raise ValueError("No valid prices to reconcile")

    if len(prices) == 1:
        # Single source - use as-is with platform reliability
        return PriceReconciliationResult(
            reconciled_price_wan=prices[0],
            reconciled_price_std=0.0,
            price_variance_pct=0.0,
            price_status="SINGLE_SOURCE",
            source_weights={platforms[0]: 1.0},
        )

    # Calculate mean and variance
    mean_price = sum(prices) / len(prices)
    variance = sum((p - mean_price) ** 2 for p in prices) / len(prices)
    std_dev = variance ** 0.5

    # Calculate variance percentage
    variance_pct = (std_dev / mean_price) * 100 if mean_price > 0 else 0

    # Determine price status based on variance
    if variance_pct < 3:
        price_status = "CONSISTENT"
    elif variance_pct < 8:
        price_status = "MINOR_VARIANCE"
    elif variance_pct < 15:
        price_status = "SIGNIFICANT"
    else:
        price_status = "CONFLICT"

    # Calculate weighted average
    # precision_i = reliability_i / (1 + local_variance)
    # Use a small epsilon to avoid division by zero
    epsilon = 0.01

    weights = []
    for i, (price, platform) in enumerate(zip(prices, platforms)):
        platform_rel = reliability.get(platform, DEFAULT_RELIABILITY)
        # Weight by reliability, penalized by deviation from mean
        deviation = abs(price - mean_price) / mean_price if mean_price > 0 else 0
        precision = platform_rel / (1 + deviation * 10)  # Penalty for deviation
        weights.append(precision)

    # Normalize weights
    total_weight = sum(weights)
    normalized_weights = [w / total_weight for w in weights]

    # Calculate weighted average
    reconciled_price = sum(p * w for p, w in zip(prices, normalized_weights))

    # Build source weights dict
    source_weights = {}
    for platform, weight in zip(platforms, normalized_weights):
        if platform in source_weights:
            source_weights[platform] = max(source_weights[platform], weight)
        else:
            source_weights[platform] = weight

    return PriceReconciliationResult(
        reconciled_price_wan=round(reconciled_price, 2),
        reconciled_price_std=round(std_dev, 2),
        price_variance_pct=round(variance_pct, 2),
        price_status=price_status,
        source_weights=source_weights,
    )


def reconcile_prices_v2(
    listings: List[SourceListing],
    platform_reliability: Optional[Dict[str, float]] = None,
    outlier_detector: Optional[PriceOutlierDetector] = None
) -> PriceReconciliationResult:
    """
    Enhanced price reconciliation with outlier detection.

    Extends the basic reconciliation with:
    - Outlier detection using IQR method
    - Automatic exclusion of outlier prices
    - Dynamic reliability adjustment
    - Detailed reconciliation metadata

    Args:
        listings: List of source listings for the same property
        platform_reliability: Platform reliability scores (uses defaults if None)
        outlier_detector: PriceOutlierDetector instance (creates one if None)

    Returns:
        PriceReconciliationResult with reconciled price and metadata
    """
    if not listings:
        raise ValueError("Cannot reconcile prices for empty listing list")

    reliability = platform_reliability or PLATFORM_RELIABILITY
    detector = outlier_detector or PriceOutlierDetector()

    # Extract prices and platforms
    prices_with_platforms = []
    for listing in listings:
        if listing.asking_price_wan and listing.asking_price_wan > 0:
            prices_with_platforms.append(
                (listing.asking_price_wan, listing.source_platform)
            )

    if not prices_with_platforms:
        raise ValueError("No valid prices to reconcile")

    if len(prices_with_platforms) == 1:
        # Single source - use as-is
        return PriceReconciliationResult(
            reconciled_price_wan=prices_with_platforms[0][0],
            reconciled_price_std=0.0,
            price_variance_pct=0.0,
            price_status="SINGLE_SOURCE",
            source_weights={prices_with_platforms[0][1]: 1.0},
        )

    # Get reconciliation strategy from outlier detector
    strategy = detector.suggest_reconciliation_strategy(prices_with_platforms)

    # Determine which prices to use
    if strategy["strategy"] == "exclude_outliers":
        prices_to_use = strategy["prices"]
        price_status_suffix = "_OUTLIERS_EXCLUDED"
    else:
        prices_to_use = prices_with_platforms
        price_status_suffix = ""

    prices = [p for p, _ in prices_to_use]
    platforms = [pl for _, pl in prices_to_use]

    # Calculate mean and variance
    mean_price = sum(prices) / len(prices)
    variance = sum((p - mean_price) ** 2 for p in prices) / len(prices)
    std_dev = variance ** 0.5

    # Calculate variance percentage
    variance_pct = (std_dev / mean_price) * 100 if mean_price > 0 else 0

    # Determine price status
    if variance_pct < 3:
        price_status = "CONSISTENT"
    elif variance_pct < 8:
        price_status = "MINOR_VARIANCE"
    elif variance_pct < 15:
        price_status = "SIGNIFICANT"
    else:
        price_status = "CONFLICT"

    price_status += price_status_suffix

    # Calculate weighted average with dynamic reliability
    epsilon = 0.01
    weights = []

    for price, platform in zip(prices, platforms):
        platform_rel = reliability.get(platform, DEFAULT_RELIABILITY)

        # Adjust reliability based on deviation from mean
        deviation = abs(price - mean_price) / mean_price if mean_price > 0 else 0

        # More aggressive penalty for deviation
        adjusted_rel = platform_rel * (1 - deviation * 0.5)
        adjusted_rel = max(0.1, adjusted_rel)  # Minimum weight

        precision = adjusted_rel / (1 + deviation * 5)
        weights.append(precision)

    # Normalize weights
    total_weight = sum(weights)
    normalized_weights = [w / total_weight for w in weights]

    # Calculate weighted average
    reconciled_price = sum(p * w for p, w in zip(prices, normalized_weights))

    # Build source weights dict
    source_weights = {}
    for platform, weight in zip(platforms, normalized_weights):
        if platform in source_weights:
            source_weights[platform] = max(source_weights[platform], weight)
        else:
            source_weights[platform] = weight

    return PriceReconciliationResult(
        reconciled_price_wan=round(reconciled_price, 2),
        reconciled_price_std=round(std_dev, 2),
        price_variance_pct=round(variance_pct, 2),
        price_status=price_status,
        source_weights=source_weights,
    )


# =============================================================================
# Deduplication Engine
# =============================================================================

class DeduplicationEngine:
    """
    Engine for cross-platform property deduplication.

    Implements three-tier matching with confidence tracking.
    """

    def __init__(self, session: Session):
        """
        Initialize deduplication engine.

        Args:
            session: SQLAlchemy database session
        """
        self.session = session

    def update_fingerprints_for_listings(
        self,
        platform: Optional[str] = None,
        force: bool = False
    ) -> int:
        """
        Generate/update fingerprints for source listings.

        Args:
            platform: Filter by platform (None for all)
            force: Force regeneration even if fingerprints exist

        Returns:
            Number of listings updated
        """
        query = self.session.query(SourceListing)

        if platform:
            query = query.filter(SourceListing.source_platform == platform)

        if not force:
            query = query.filter(SourceListing.strong_hash == None)

        listings = query.all()
        updated = 0

        for listing in listings:
            try:
                fp = generate_fingerprints(listing)
                listing.strong_hash = fp.strong_hash
                listing.medium_hash = fp.medium_hash
                listing.weak_hash = fp.weak_hash
                updated += 1
            except Exception as e:
                logger.warning(f"Failed to fingerprint listing {listing.id}: {e}")

        self.session.commit()
        logger.info(f"Updated fingerprints for {updated} listings")
        return updated

    def find_duplicates(
        self,
        match_tier: str = "strong"
    ) -> List[Tuple[str, List[SourceListing]]]:
        """
        Find duplicate listings by fingerprint matching.

        Args:
            match_tier: Which hash tier to use ("strong", "medium", "weak")

        Returns:
            List of (hash, [listings]) tuples for duplicates
        """
        hash_column = {
            "strong": SourceListing.strong_hash,
            "medium": SourceListing.medium_hash,
            "weak": SourceListing.weak_hash,
        }.get(match_tier, SourceListing.strong_hash)

        # Find hashes that appear more than once
        duplicates = self.session.query(
            hash_column,
            func.count(SourceListing.id).label("count")
        ).filter(
            hash_column != None,
            SourceListing.is_active == True
        ).group_by(hash_column).having(func.count(SourceListing.id) > 1).all()

        result = []
        for hash_value, count in duplicates:
            listings = self.session.query(SourceListing).filter(
                hash_column == hash_value,
                SourceListing.is_active == True
            ).all()
            result.append((hash_value, listings))

        return result

    def create_canonical_property(
        self,
        listings: List[SourceListing],
        match_tier: str = "strong"
    ) -> CanonicalProperty:
        """
        Create a canonical property from matched source listings.

        Args:
            listings: Matched source listings
            match_tier: The tier at which they matched

        Returns:
            Created CanonicalProperty
        """
        if not listings:
            raise ValueError("Cannot create canonical property from empty list")

        # Generate canonical ID
        canonical_id = str(uuid.uuid4())[:12]

        # Get fingerprints from first listing
        first = listings[0]

        # Reconcile prices
        price_result = reconcile_prices(listings)

        # Determine best values by platform reliability
        def get_best_value(field_name: str) -> Tuple[Any, float, str]:
            """Get best value for a field by platform reliability."""
            best_value = None
            best_confidence = 0.0
            best_platform = ""

            for listing in listings:
                value = getattr(listing, field_name, None)
                if value is not None:
                    platform = listing.source_platform
                    reliability = PLATFORM_RELIABILITY.get(platform, DEFAULT_RELIABILITY)
                    if reliability > best_confidence:
                        best_value = value
                        best_confidence = reliability
                        best_platform = platform

            return best_value, best_confidence, best_platform

        # Get best values for each field
        address, addr_conf, addr_src = get_best_value("raw_address")
        community, comm_conf, comm_src = get_best_value("raw_community")
        district, _, _ = get_best_value("district")
        area, area_conf, _ = get_best_value("building_area_ping")
        floor, floor_conf, _ = get_best_value("floor")
        total_floors, tf_conf, _ = get_best_value("total_floors")
        rooms, rooms_conf, _ = get_best_value("rooms")
        halls, _, _ = get_best_value("halls")
        bathrooms, _, _ = get_best_value("bathrooms")
        age, age_conf, age_src = get_best_value("building_age_years")
        building_type, type_conf, _ = get_best_value("building_type")
        lat, _, _ = get_best_value("lat")
        lon, _, _ = get_best_value("lon")

        # Get best listing URL (prefer 591)
        best_url = None
        for platform in ["591", "rakuya", "houseprice", "housefun", "leju"]:
            for listing in listings:
                if listing.source_platform == platform and listing.listing_url:
                    best_url = listing.listing_url
                    break
            if best_url:
                break

        # Calculate field completeness score
        fields_present = sum(1 for v in [
            address, community, district, area, floor, total_floors,
            rooms, age, building_type, lat, lon
        ] if v is not None)
        completeness = fields_present / 11.0

        # Determine quality grade
        if completeness >= 0.9:
            grade = "A"
        elif completeness >= 0.7:
            grade = "B"
        elif completeness >= 0.5:
            grade = "C"
        else:
            grade = "D"

        # Calculate match confidence
        match_confidence = {
            "strong": 0.95,
            "medium": 0.85,
            "weak": 0.75,
        }.get(match_tier, 0.70)

        # Get earliest first seen
        earliest = min(l.first_seen_at for l in listings if l.first_seen_at)
        listing_age_days = (datetime.now() - earliest).days if earliest else 0

        # Create canonical property
        canonical = CanonicalProperty(
            canonical_id=canonical_id,
            strong_hash=first.strong_hash,
            medium_hash=first.medium_hash,
            weak_hash=first.weak_hash,
            inferred_address=address,
            address_confidence=addr_conf * match_confidence,
            address_source_method="platform_priority",
            inferred_community=community,
            community_confidence=comm_conf * match_confidence,
            community_match_type=match_tier,
            district=district,
            reconciled_price_wan=price_result.reconciled_price_wan,
            reconciled_price_std=price_result.reconciled_price_std,
            price_confidence=price_result.price_status,
            price_variance_pct=price_result.price_variance_pct,
            price_source_weights_json=json.dumps(price_result.source_weights),
            building_area_ping=area,
            building_area_confidence=area_conf * match_confidence,
            floor=floor,
            floor_confidence=floor_conf * match_confidence,
            total_floors=total_floors,
            total_floors_confidence=tf_conf * match_confidence,
            rooms=rooms,
            rooms_confidence=rooms_conf * match_confidence,
            halls=halls,
            bathrooms=bathrooms,
            building_age_years=age,
            building_age_confidence=age_conf * match_confidence if age else None,
            building_age_source=age_src if age else None,
            building_type=building_type,
            building_type_confidence=type_conf * match_confidence,
            lat=lat,
            lon=lon,
            geolocation_confidence=0.9 if lat and lon else None,
            field_completeness_score=completeness,
            data_quality_grade=grade,
            source_count=len(listings),
            source_platforms_json=json.dumps(list(set(l.source_platform for l in listings))),
            earliest_first_seen=earliest,
            true_listing_age_days=listing_age_days,
            ml_ready=completeness >= 0.7,
            ml_feature_availability_score=completeness,
            best_listing_url=best_url,
            last_reconciliation_at=datetime.now(),
        )

        self.session.add(canonical)

        # Link source listings to canonical property
        for listing in listings:
            listing.canonical_id = canonical_id

        self.session.commit()

        return canonical

    def run_deduplication(
        self,
        match_tier: str = "strong"
    ) -> Dict[str, Any]:
        """
        Run full deduplication process.

        Args:
            match_tier: Matching tier to use

        Returns:
            Dictionary with deduplication statistics
        """
        stats = {
            "listings_processed": 0,
            "fingerprints_generated": 0,
            "duplicates_found": 0,
            "canonical_properties_created": 0,
            "errors": [],
        }

        # Step 1: Generate fingerprints for all listings
        logger.info("Generating fingerprints for all listings...")
        stats["fingerprints_generated"] = self.update_fingerprints_for_listings()

        # Step 2: Find duplicates
        logger.info(f"Finding duplicates at {match_tier} tier...")
        duplicates = self.find_duplicates(match_tier)
        stats["duplicates_found"] = len(duplicates)

        # Step 3: Create canonical properties
        logger.info(f"Creating canonical properties for {len(duplicates)} duplicate groups...")
        for hash_value, listings in duplicates:
            try:
                # Check if canonical property already exists
                existing = self.session.query(CanonicalProperty).filter(
                    CanonicalProperty.strong_hash == listings[0].strong_hash
                ).first()

                if existing:
                    # Update existing canonical property
                    for listing in listings:
                        if not listing.canonical_id:
                            listing.canonical_id = existing.canonical_id
                    self.session.commit()
                else:
                    # Create new canonical property
                    self.create_canonical_property(listings, match_tier)
                    stats["canonical_properties_created"] += 1

            except Exception as e:
                logger.error(f"Failed to create canonical property for {hash_value}: {e}")
                stats["errors"].append(str(e))

        # Step 4: Create canonical properties for singletons (no duplicates)
        logger.info("Processing singleton listings...")
        singletons = self.session.query(SourceListing).filter(
            SourceListing.canonical_id == None,
            SourceListing.is_active == True,
            SourceListing.strong_hash != None
        ).all()

        for listing in singletons:
            try:
                self.create_canonical_property([listing], "singleton")
                stats["canonical_properties_created"] += 1
            except Exception as e:
                logger.warning(f"Failed to create canonical for singleton {listing.id}: {e}")

        stats["listings_processed"] = self.session.query(SourceListing).filter(
            SourceListing.canonical_id != None
        ).count()

        logger.info(f"Deduplication complete: {stats}")
        return stats

    def get_deduplication_report(self) -> Dict[str, Any]:
        """
        Generate a report on deduplication status.

        Returns:
            Dictionary with deduplication statistics
        """
        # Count by platform
        platform_counts = self.session.query(
            SourceListing.source_platform,
            func.count(SourceListing.id).label("count")
        ).filter(SourceListing.is_active == True).group_by(
            SourceListing.source_platform
        ).all()

        # Count canonical properties
        canonical_count = self.session.query(func.count(CanonicalProperty.canonical_id)).scalar()

        # Count by quality grade
        grade_counts = self.session.query(
            CanonicalProperty.data_quality_grade,
            func.count(CanonicalProperty.canonical_id).label("count")
        ).group_by(CanonicalProperty.data_quality_grade).all()

        # Count by source count
        source_count_dist = self.session.query(
            CanonicalProperty.source_count,
            func.count(CanonicalProperty.canonical_id).label("count")
        ).group_by(CanonicalProperty.source_count).all()

        return {
            "platform_listings": {p: c for p, c in platform_counts},
            "canonical_properties": canonical_count,
            "quality_grades": {g: c for g, c in grade_counts if g},
            "source_count_distribution": {s: c for s, c in source_count_dist},
        }


# =============================================================================
# Convenience Functions
# =============================================================================

def run_full_deduplication(db_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Run full deduplication on all listings.

    Args:
        db_path: Path to database (uses default if None)

    Returns:
        Deduplication statistics
    """
    if db_path is None:
        db_path = get_database_path("test_listings_multi.db")

    init_database(db_path)
    session = get_session(db_path)

    try:
        engine = DeduplicationEngine(session)
        return engine.run_deduplication(match_tier="strong")
    finally:
        session.close()


def generate_deduplication_report(db_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Generate deduplication report.

    Args:
        db_path: Path to database (uses default if None)

    Returns:
        Report dictionary
    """
    if db_path is None:
        db_path = get_database_path("test_listings_multi.db")

    session = get_session(db_path)

    try:
        engine = DeduplicationEngine(session)
        return engine.get_deduplication_report()
    finally:
        session.close()
