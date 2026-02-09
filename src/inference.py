"""
Inference System for Property Data.

This module provides inference capabilities for:
1. Address resolution (geocoding, cross-platform validation)
2. Community name matching (fuzzy matching with confidence)
3. Building age inference
4. Missing field imputation

All inference decisions are logged to the audit trail for transparency.
"""

import hashlib
import json
import logging
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple

from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_

from src.database.models import (
    SourceListing, CanonicalProperty, InferenceAuditTrail,
    CommunityNameMapping, FieldConfidence
)

logger = logging.getLogger(__name__)


# =============================================================================
# Constants
# =============================================================================

# Confidence thresholds
AUTO_MATCH_THRESHOLD = 0.85
MANUAL_REVIEW_THRESHOLD = 0.70

# Taiwan address patterns
TAIWAN_CITIES = ["台北市", "新北市", "桃園市", "台中市", "台南市", "高雄市",
                 "新竹市", "新竹縣", "基隆市", "苗栗縣", "彰化縣", "南投縣",
                 "雲林縣", "嘉義市", "嘉義縣", "屏東縣", "宜蘭縣", "花蓮縣",
                 "台東縣", "澎湖縣", "金門縣", "連江縣"]

TAOYUAN_DISTRICTS = [
    "桃園區", "中壢區", "平鎮區", "龍潭區", "楊梅區", "新屋區",
    "觀音區", "龜山區", "八德區", "大溪區", "復興區", "大園區", "蘆竹區"
]


# =============================================================================
# Text Similarity Functions
# =============================================================================

def jaro_winkler_similarity(s1: str, s2: str) -> float:
    """
    Calculate Jaro-Winkler similarity between two strings.

    Args:
        s1: First string
        s2: Second string

    Returns:
        Similarity score between 0 and 1
    """
    if not s1 or not s2:
        return 0.0

    if s1 == s2:
        return 1.0

    len1, len2 = len(s1), len(s2)
    match_distance = max(len1, len2) // 2 - 1
    if match_distance < 0:
        match_distance = 0

    s1_matches = [False] * len1
    s2_matches = [False] * len2

    matches = 0
    transpositions = 0

    for i in range(len1):
        start = max(0, i - match_distance)
        end = min(i + match_distance + 1, len2)

        for j in range(start, end):
            if s2_matches[j] or s1[i] != s2[j]:
                continue
            s1_matches[i] = True
            s2_matches[j] = True
            matches += 1
            break

    if matches == 0:
        return 0.0

    k = 0
    for i in range(len1):
        if not s1_matches[i]:
            continue
        while not s2_matches[k]:
            k += 1
        if s1[i] != s2[k]:
            transpositions += 1
        k += 1

    jaro = (matches / len1 + matches / len2 +
            (matches - transpositions / 2) / matches) / 3

    # Winkler modification for common prefix
    prefix = 0
    for i in range(min(len1, len2, 4)):
        if s1[i] == s2[i]:
            prefix += 1
        else:
            break

    return jaro + prefix * 0.1 * (1 - jaro)


def token_set_ratio(s1: str, s2: str) -> float:
    """
    Calculate token set ratio similarity.

    This is useful for comparing names where word order may differ.

    Args:
        s1: First string
        s2: Second string

    Returns:
        Similarity score between 0 and 1
    """
    if not s1 or not s2:
        return 0.0

    # Tokenize
    tokens1 = set(s1.lower().split())
    tokens2 = set(s2.lower().split())

    intersection = tokens1 & tokens2
    union = tokens1 | tokens2

    if not union:
        return 0.0

    return len(intersection) / len(union)


def partial_ratio(s1: str, s2: str) -> float:
    """
    Calculate partial string matching ratio.

    Useful when one string is a substring of another.

    Args:
        s1: First string
        s2: Second string

    Returns:
        Similarity score between 0 and 1
    """
    if not s1 or not s2:
        return 0.0

    shorter, longer = (s1, s2) if len(s1) <= len(s2) else (s2, s1)

    # Check if shorter is substring
    if shorter in longer:
        return len(shorter) / len(longer)

    # Otherwise use character overlap
    chars1 = set(shorter)
    chars2 = set(longer)
    intersection = chars1 & chars2

    return len(intersection) / len(chars2) if chars2 else 0.0


# =============================================================================
# Community Name Matcher
# =============================================================================

@dataclass
class MatchResult:
    """Result of a community name match."""
    canonical_name: str
    similarity_score: float
    confidence: float
    match_method: str
    alternatives: List[Tuple[str, float]]


class CommunityNameMatcher:
    """
    Matcher for community names across platforms.

    Uses 3-level fuzzy matching:
    - Level 1: Jaro-Winkler similarity
    - Level 2: Token set ratio (word-based)
    - Level 3: Partial ratio + character-level matching

    Confidence thresholds:
    - Auto-match: >= 0.85
    - Manual review: 0.70-0.85
    - No match: < 0.70
    """

    def __init__(self, session: Session):
        """
        Initialize the matcher.

        Args:
            session: Database session
        """
        self.session = session
        self._canonical_names: Optional[List[str]] = None

    def _load_canonical_names(self) -> List[str]:
        """Load all known canonical community names."""
        if self._canonical_names is None:
            # Get from mapping table
            mappings = self.session.query(
                CommunityNameMapping.canonical_name
            ).distinct().all()

            self._canonical_names = [m[0] for m in mappings if m[0]]

            # Also get from canonical properties
            properties = self.session.query(
                CanonicalProperty.inferred_community
            ).filter(
                CanonicalProperty.inferred_community != None,
                CanonicalProperty.community_confidence >= AUTO_MATCH_THRESHOLD
            ).distinct().all()

            for p in properties:
                if p[0] and p[0] not in self._canonical_names:
                    self._canonical_names.append(p[0])

        return self._canonical_names

    def normalize_name(self, name: str) -> str:
        """
        Normalize a community name for comparison.

        Args:
            name: Raw community name

        Returns:
            Normalized name
        """
        if not name:
            return ""

        # Remove common suffixes
        name = re.sub(r'(社區|大樓|花園|別墅|公寓|華廈|大廈)$', '', name)

        # Remove parenthetical info
        name = re.sub(r'\([^)]*\)', '', name)

        # Remove special characters
        name = re.sub(r'[^\w\s]', '', name)

        # Normalize whitespace
        name = ' '.join(name.split())

        return name.strip()

    def calculate_similarity(
        self,
        name1: str,
        name2: str
    ) -> Tuple[float, str]:
        """
        Calculate weighted similarity between two names.

        Uses multiple matching strategies and returns the best match.

        Args:
            name1: First name
            name2: Second name

        Returns:
            Tuple of (similarity_score, match_method)
        """
        # Normalize names
        n1 = self.normalize_name(name1)
        n2 = self.normalize_name(name2)

        if not n1 or not n2:
            return 0.0, "no_input"

        if n1 == n2:
            return 1.0, "exact"

        scores = {}

        # Level 1: Jaro-Winkler
        scores["jaro_winkler"] = jaro_winkler_similarity(n1, n2)

        # Level 2: Token set ratio
        scores["token_set"] = token_set_ratio(n1, n2)

        # Level 3: Partial ratio
        scores["partial"] = partial_ratio(n1, n2)

        # Weighted combination
        weighted_score = (
            scores["jaro_winkler"] * 0.5 +
            scores["token_set"] * 0.3 +
            scores["partial"] * 0.2
        )

        # Find best individual method
        best_method = max(scores, key=scores.get)
        best_score = max(scores.values())

        # Use best individual if significantly better
        if best_score > weighted_score + 0.1:
            return best_score, best_method

        return weighted_score, "combined"

    def find_match(
        self,
        name: str,
        district: Optional[str] = None,
        top_k: int = 5
    ) -> Optional[MatchResult]:
        """
        Find the best matching canonical community name.

        Uses blocking by district + first character to speed up.

        Args:
            name: Raw community name to match
            district: Optional district for filtering
            top_k: Number of alternatives to return

        Returns:
            MatchResult or None if no match found
        """
        if not name:
            return None

        normalized = self.normalize_name(name)
        if not normalized:
            return None

        canonical_names = self._load_canonical_names()
        if not canonical_names:
            return None

        # Calculate similarity with all candidates
        candidates = []
        for canonical in canonical_names:
            score, method = self.calculate_similarity(name, canonical)
            if score >= MANUAL_REVIEW_THRESHOLD:
                candidates.append((canonical, score, method))

        if not candidates:
            return None

        # Sort by score
        candidates.sort(key=lambda x: x[1], reverse=True)

        best = candidates[0]
        alternatives = [(c[0], c[1]) for c in candidates[1:top_k]]

        # Determine confidence
        confidence = best[1]
        if best[1] >= AUTO_MATCH_THRESHOLD:
            # High confidence - auto-match
            pass
        elif best[1] >= MANUAL_REVIEW_THRESHOLD:
            # Medium confidence - flag for review
            confidence *= 0.9

        return MatchResult(
            canonical_name=best[0],
            similarity_score=best[1],
            confidence=confidence,
            match_method=best[2],
            alternatives=alternatives
        )

    def add_mapping(
        self,
        raw_name: str,
        canonical_name: str,
        platform: str,
        confidence: float = 1.0,
        is_manual: bool = False
    ) -> None:
        """
        Add a community name mapping.

        Args:
            raw_name: Raw name from platform
            canonical_name: Canonical name to map to
            platform: Source platform
            confidence: Confidence score
            is_manual: Whether this is a manual mapping
        """
        # Check if mapping exists
        existing = self.session.query(CommunityNameMapping).filter(
            CommunityNameMapping.source_name == raw_name,
            CommunityNameMapping.source_platform == platform
        ).first()

        if existing:
            existing.canonical_name = canonical_name
            existing.match_confidence = confidence
            existing.validated_by = "manual" if is_manual else "auto"
        else:
            mapping = CommunityNameMapping(
                source_name=raw_name,
                canonical_name=canonical_name,
                source_platform=platform,
                match_confidence=confidence,
                validated_by="manual" if is_manual else "auto"
            )
            self.session.add(mapping)

        self.session.commit()

        # Invalidate cache
        self._canonical_names = None


# =============================================================================
# Address Resolver
# =============================================================================

class AddressResolver:
    """
    Resolver for property addresses.

    Methods:
    1. Direct extraction from listing data
    2. Geocoding (if coordinates available)
    3. Community address lookup
    4. Cross-platform validation
    """

    def __init__(self, session: Session):
        """
        Initialize the resolver.

        Args:
            session: Database session
        """
        self.session = session

    def normalize_address(self, address: str) -> str:
        """
        Normalize an address for comparison.

        Args:
            address: Raw address

        Returns:
            Normalized address
        """
        if not address:
            return ""

        # Standardize characters
        replacements = {
            '臺': '台',
            '巿': '市',
            '號': '号',
        }
        for old, new in replacements.items():
            address = address.replace(old, new)

        # Remove spaces and common separators
        address = re.sub(r'[\s\-,\.]+', '', address)

        return address.strip()

    def extract_district(self, address: str) -> Optional[str]:
        """
        Extract district from an address.

        Args:
            address: Address string

        Returns:
            District name or None
        """
        for district in TAOYUAN_DISTRICTS:
            if district in address:
                return district
        return None

    def extract_road(self, address: str) -> Optional[str]:
        """
        Extract road/street from an address.

        Args:
            address: Address string

        Returns:
            Road name or None
        """
        # Pattern: {road_name}{路|街|巷|弄}
        match = re.search(r'([^\d區]+)(路|街|大道|巷|弄)', address)
        if match:
            return match.group(0)
        return None

    def resolve_from_listings(
        self,
        listings: List[SourceListing]
    ) -> Tuple[Optional[str], float, str]:
        """
        Resolve address from multiple listings.

        Prioritizes by platform reliability.

        Args:
            listings: List of source listings

        Returns:
            Tuple of (address, confidence, method)
        """
        from src.deduplication import PLATFORM_RELIABILITY

        # Collect all addresses with reliability
        addresses = []
        for listing in listings:
            if listing.raw_address:
                reliability = PLATFORM_RELIABILITY.get(
                    listing.source_platform, 0.5
                )
                addresses.append((
                    self.normalize_address(listing.raw_address),
                    reliability,
                    listing.source_platform
                ))

        if not addresses:
            return None, 0.0, "no_address"

        # Sort by reliability
        addresses.sort(key=lambda x: x[1], reverse=True)

        # Use highest reliability address
        best = addresses[0]

        # Calculate confidence based on agreement
        if len(addresses) == 1:
            confidence = best[1] * 0.9
            method = f"single_source:{best[2]}"
        else:
            # Check if addresses agree
            normalized = [a[0] for a in addresses]
            if all(a == normalized[0] for a in normalized):
                confidence = 0.95
                method = "cross_validated"
            else:
                confidence = best[1] * 0.8
                method = f"priority:{best[2]}"

        return best[0], confidence, method

    def resolve_from_geocode(
        self,
        lat: float,
        lon: float
    ) -> Tuple[Optional[str], float, str]:
        """
        Resolve address from coordinates using geocoding.

        Args:
            lat: Latitude
            lon: Longitude

        Returns:
            Tuple of (address, confidence, method)
        """
        try:
            from geopy.geocoders import Nominatim

            geolocator = Nominatim(user_agent="property_ranking_system")
            location = geolocator.reverse(f"{lat}, {lon}", language="zh-TW")

            if location and location.address:
                address = self.normalize_address(location.address)
                return address, 0.75, "geocoding"

        except ImportError:
            logger.warning("geopy not installed, geocoding unavailable")
        except Exception as e:
            logger.warning(f"Geocoding failed: {e}")

        return None, 0.0, "geocoding_failed"


# =============================================================================
# Inference Engine
# =============================================================================

@dataclass
class InferenceResult:
    """Result of an inference operation."""
    value: Any
    confidence: float
    method: str
    alternatives: List[Tuple[Any, float]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "value": self.value,
            "confidence": self.confidence,
            "method": self.method,
            "alternatives": self.alternatives
        }


class InferenceEngine:
    """
    Main inference engine for property data.

    Provides:
    - Address inference
    - Community name matching
    - Building age inference
    - Missing field imputation
    - Audit trail logging
    """

    def __init__(self, session: Session):
        """
        Initialize the inference engine.

        Args:
            session: Database session
        """
        self.session = session
        self.community_matcher = CommunityNameMatcher(session)
        self.address_resolver = AddressResolver(session)

    def _log_inference(
        self,
        inference_type: str,
        canonical_id: Optional[str],
        input_data: Dict[str, Any],
        output_value: Any,
        confidence: float,
        strategy: str,
        alternatives: Optional[List] = None
    ) -> None:
        """Log an inference decision to the audit trail."""
        try:
            audit = InferenceAuditTrail(
                inference_type=inference_type,
                canonical_id=canonical_id,
                input_data_json=json.dumps(input_data, ensure_ascii=False, default=str),
                output_value=str(output_value) if output_value else None,
                confidence=confidence,
                strategy_used=strategy,
                alternatives_json=json.dumps(alternatives, ensure_ascii=False) if alternatives else None,
                # created_at uses default=datetime.now in model
            )
            self.session.add(audit)
            self.session.commit()
        except Exception as e:
            logger.warning(f"Failed to log inference: {e}")

    def infer_address(
        self,
        canonical: CanonicalProperty
    ) -> InferenceResult:
        """
        Infer address for a canonical property.

        Args:
            canonical: Canonical property

        Returns:
            InferenceResult with address
        """
        # Get all source listings
        listings = self.session.query(SourceListing).filter(
            SourceListing.canonical_id == canonical.canonical_id
        ).all()

        if not listings:
            return InferenceResult(None, 0.0, "no_sources")

        # Try to resolve from listings
        address, confidence, method = self.address_resolver.resolve_from_listings(
            listings
        )

        if address:
            # Log inference
            self._log_inference(
                inference_type="address",
                canonical_id=canonical.canonical_id,
                input_data={"listing_count": len(listings)},
                output_value=address,
                confidence=confidence,
                strategy=method
            )

            return InferenceResult(address, confidence, method)

        # Try geocoding if coordinates available
        if canonical.lat and canonical.lon:
            address, confidence, method = self.address_resolver.resolve_from_geocode(
                canonical.lat, canonical.lon
            )

            if address:
                self._log_inference(
                    inference_type="address",
                    canonical_id=canonical.canonical_id,
                    input_data={"lat": canonical.lat, "lon": canonical.lon},
                    output_value=address,
                    confidence=confidence,
                    strategy=method
                )

                return InferenceResult(address, confidence, method)

        return InferenceResult(None, 0.0, "no_resolution")

    def infer_community(
        self,
        canonical: CanonicalProperty
    ) -> InferenceResult:
        """
        Infer community name for a canonical property.

        Args:
            canonical: Canonical property

        Returns:
            InferenceResult with community name
        """
        # Get all source listings
        listings = self.session.query(SourceListing).filter(
            SourceListing.canonical_id == canonical.canonical_id
        ).all()

        if not listings:
            return InferenceResult(None, 0.0, "no_sources")

        # Collect all community names from listings
        community_names = []
        for listing in listings:
            if listing.raw_community:
                community_names.append((
                    listing.raw_community,
                    listing.source_platform
                ))

        if not community_names:
            return InferenceResult(None, 0.0, "no_community_names")

        # Use the most frequent name as primary
        name_counts = {}
        for name, platform in community_names:
            normalized = self.community_matcher.normalize_name(name)
            if normalized not in name_counts:
                name_counts[normalized] = {"count": 0, "names": [], "platforms": []}
            name_counts[normalized]["count"] += 1
            name_counts[normalized]["names"].append(name)
            name_counts[normalized]["platforms"].append(platform)

        # Get most frequent
        most_frequent = max(name_counts.items(), key=lambda x: x[1]["count"])
        primary_name = most_frequent[1]["names"][0]
        agreement_count = most_frequent[1]["count"]

        # Try to match to canonical name
        match = self.community_matcher.find_match(
            primary_name,
            district=canonical.district
        )

        if match and match.confidence >= MANUAL_REVIEW_THRESHOLD:
            # Good match found
            confidence = match.confidence
            if agreement_count > 1:
                confidence = min(1.0, confidence * 1.1)

            self._log_inference(
                inference_type="community",
                canonical_id=canonical.canonical_id,
                input_data={
                    "raw_names": [n for n, _ in community_names],
                    "primary_name": primary_name
                },
                output_value=match.canonical_name,
                confidence=confidence,
                strategy=match.match_method,
                alternatives=match.alternatives
            )

            return InferenceResult(
                value=match.canonical_name,
                confidence=confidence,
                method=match.match_method,
                alternatives=match.alternatives
            )

        # No good match - use primary name as-is
        confidence = 0.6 if agreement_count > 1 else 0.4

        self._log_inference(
            inference_type="community",
            canonical_id=canonical.canonical_id,
            input_data={"raw_names": [n for n, _ in community_names]},
            output_value=primary_name,
            confidence=confidence,
            strategy="no_match_primary"
        )

        return InferenceResult(
            value=primary_name,
            confidence=confidence,
            method="no_match_primary"
        )

    def infer_building_age(
        self,
        canonical: CanonicalProperty
    ) -> InferenceResult:
        """
        Infer building age for a canonical property.

        Args:
            canonical: Canonical property

        Returns:
            InferenceResult with building age
        """
        # Get all source listings
        listings = self.session.query(SourceListing).filter(
            SourceListing.canonical_id == canonical.canonical_id
        ).all()

        if not listings:
            return InferenceResult(None, 0.0, "no_sources")

        # Collect all ages
        ages = []
        for listing in listings:
            if listing.building_age_years is not None:
                ages.append(listing.building_age_years)

        if not ages:
            return InferenceResult(None, 0.0, "no_age_data")

        # If single source
        if len(ages) == 1:
            return InferenceResult(ages[0], 0.7, "single_source")

        # Calculate median and check agreement
        median_age = sorted(ages)[len(ages) // 2]
        max_diff = max(abs(a - median_age) for a in ages)

        if max_diff <= 1:
            confidence = 0.95
            method = "cross_validated"
        elif max_diff <= 3:
            confidence = 0.85
            method = "median_agreement"
        else:
            confidence = 0.70
            method = "median_divergent"

        self._log_inference(
            inference_type="building_age",
            canonical_id=canonical.canonical_id,
            input_data={"ages": ages},
            output_value=median_age,
            confidence=confidence,
            strategy=method
        )

        return InferenceResult(median_age, confidence, method)

    def infer_addresses(self) -> Dict[str, Any]:
        """
        Run address inference for all canonical properties without addresses.

        Returns:
            Statistics dictionary
        """
        stats = {"inferred": 0, "failed": 0, "skipped": 0}

        # Get canonical properties without address
        properties = self.session.query(CanonicalProperty).filter(
            or_(
                CanonicalProperty.inferred_address == None,
                CanonicalProperty.address_confidence < MANUAL_REVIEW_THRESHOLD
            )
        ).all()

        for prop in properties:
            try:
                result = self.infer_address(prop)

                if result.confidence >= MANUAL_REVIEW_THRESHOLD:
                    prop.inferred_address = result.value
                    prop.address_confidence = result.confidence
                    prop.address_source_method = result.method
                    stats["inferred"] += 1
                else:
                    stats["failed"] += 1

            except Exception as e:
                logger.warning(f"Address inference failed for {prop.canonical_id}: {e}")
                stats["failed"] += 1

        self.session.commit()

        logger.info(f"Address inference: {stats}")
        return stats

    def match_communities(self) -> Dict[str, Any]:
        """
        Run community matching for all canonical properties.

        Returns:
            Statistics dictionary
        """
        stats = {"matched": 0, "no_match": 0, "failed": 0}

        # Get canonical properties without community match
        properties = self.session.query(CanonicalProperty).filter(
            or_(
                CanonicalProperty.inferred_community == None,
                CanonicalProperty.community_confidence < MANUAL_REVIEW_THRESHOLD
            )
        ).all()

        for prop in properties:
            try:
                result = self.infer_community(prop)

                if result.confidence >= MANUAL_REVIEW_THRESHOLD:
                    prop.inferred_community = result.value
                    prop.community_confidence = result.confidence
                    prop.community_match_type = result.method
                    stats["matched"] += 1
                else:
                    if result.value:
                        # Save as-is with lower confidence
                        prop.inferred_community = result.value
                        prop.community_confidence = result.confidence
                        prop.community_match_type = result.method
                    stats["no_match"] += 1

            except Exception as e:
                logger.warning(f"Community matching failed for {prop.canonical_id}: {e}")
                stats["failed"] += 1

        self.session.commit()

        logger.info(f"Community matching: {stats}")
        return stats

    def run_all_inferences(self) -> Dict[str, Any]:
        """
        Run all inference operations.

        Returns:
            Combined statistics
        """
        return {
            "addresses": self.infer_addresses(),
            "communities": self.match_communities(),
        }


# =============================================================================
# Convenience Functions
# =============================================================================

def run_inference(db_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Run all inferences on the database.

    Args:
        db_path: Path to database (uses default if None)

    Returns:
        Statistics dictionary
    """
    from src.database.models import get_session, get_database_path, init_database

    if db_path is None:
        db_path = get_database_path("listings_multi.db")

    init_database(db_path)
    session = get_session(db_path)

    try:
        engine = InferenceEngine(session)
        return engine.run_all_inferences()
    finally:
        session.close()


if __name__ == "__main__":
    result = run_inference()
    print(f"Inference results: {result}")
