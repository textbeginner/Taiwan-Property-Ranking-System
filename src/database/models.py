"""
SQLAlchemy database models for the Taiwan Property Ranking System.

This module provides ORM models for:
- Source listings from multiple platforms
- Canonical (deduplicated) properties
- Field confidence tracking
- Inference audit trails
"""

import os
import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from pathlib import Path

from sqlalchemy import (
    create_engine, Column, Integer, Float, String, Text, Boolean,
    DateTime, ForeignKey, UniqueConstraint, Index, event
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker, Session, validates
import logging

# Configure logging for validation warnings
validation_logger = logging.getLogger("property_validation")
validation_logger.setLevel(logging.WARNING)
from sqlalchemy.pool import StaticPool

Base = declarative_base()


# =============================================================================
# Database Connection
# =============================================================================

def get_database_path(db_name: str = "test_listings_multi.db") -> str:
    """Get the path to the database file."""
    project_root = Path(__file__).parent.parent.parent
    data_dir = project_root / "data"
    data_dir.mkdir(exist_ok=True)
    return str(data_dir / db_name)


def create_db_engine(db_path: Optional[str] = None, echo: bool = False):
    """
    Create a SQLAlchemy engine.

    Args:
        db_path: Path to SQLite database (uses default if None)
        echo: Whether to log SQL statements

    Returns:
        SQLAlchemy Engine
    """
    if db_path is None:
        db_path = get_database_path()

    # Use StaticPool for SQLite to avoid threading issues
    engine = create_engine(
        f"sqlite:///{db_path}",
        echo=echo,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    return engine


def get_session(db_path: Optional[str] = None) -> Session:
    """
    Get a database session.

    Args:
        db_path: Path to SQLite database

    Returns:
        SQLAlchemy Session
    """
    engine = create_db_engine(db_path)
    SessionLocal = sessionmaker(bind=engine)
    return SessionLocal()


def init_database(db_path: Optional[str] = None) -> None:
    """
    Initialize the database with all tables.

    Args:
        db_path: Path to SQLite database
    """
    engine = create_db_engine(db_path)
    Base.metadata.create_all(engine)


# =============================================================================
# Source Listings Model
# =============================================================================

class SourceListing(Base):
    """
    Model for raw listings from each platform.

    Stores the original data before deduplication and merging.
    """
    __tablename__ = "source_listings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    canonical_id = Column(String(64), ForeignKey("canonical_properties.canonical_id"), nullable=True)
    source_platform = Column(String(20), nullable=False)
    source_listing_id = Column(String(50), nullable=False)

    # Raw values from platform
    raw_address = Column(Text, default="")
    raw_community = Column(String(100), nullable=True)
    district = Column(String(20), nullable=True)
    asking_price_wan = Column(Float, nullable=False)
    building_area_ping = Column(Float, nullable=False)
    floor = Column(Integer, nullable=True)
    total_floors = Column(Integer, nullable=True)
    rooms = Column(Integer, nullable=True)
    halls = Column(Integer, nullable=True)
    bathrooms = Column(Integer, nullable=True)
    building_age_years = Column(Integer, nullable=True)
    building_type = Column(String(20), nullable=True)

    # Geolocation
    lat = Column(Float, nullable=True)
    lon = Column(Float, nullable=True)

    # Data quality indicators
    has_photos = Column(Boolean, default=False)
    photo_count = Column(Integer, default=0)
    agent_verified = Column(Boolean, default=False)
    has_complete_address = Column(Boolean, default=False)
    has_floor_plan = Column(Boolean, default=False)
    listing_url = Column(Text, nullable=True)
    agent_name = Column(String(50), nullable=True)

    # New fields: Listing details
    listing_title = Column(String(200), nullable=True)       # 廣告標題
    cover_photo_url = Column(Text, nullable=True)            # 封面照片URL

    # New fields: Agent company details (for inference)
    agent_company = Column(String(100), nullable=True)       # 公司品牌 (e.g., "永慶不動產")
    agent_brokerage = Column(String(100), nullable=True)     # 經紀業 (licensed brokerage)
    agent_branch = Column(String(100), nullable=True)        # 分公司/加盟店
    agent_phone = Column(String(30), nullable=True)          # 聯絡電話

    # New fields: Parking information
    has_parking = Column(Boolean, nullable=True)             # 是否有車位
    parking_type = Column(String(30), nullable=True)         # 車位類型 (坡道平面, 機械式, etc.)
    parking_price_wan = Column(Float, nullable=True)         # 車位價格 (萬)

    # New fields: Property description
    property_description = Column(Text, nullable=True)       # 屋況特色介紹

    # Field availability bitmap
    field_availability_mask = Column(Integer, default=0)

    # Tracking
    first_seen_at = Column(DateTime, default=datetime.now)
    last_seen_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    is_active = Column(Boolean, default=True)

    # Raw data preservation
    raw_data_json = Column(Text, nullable=False)

    # Derived
    price_per_ping = Column(Float, nullable=True)

    # Fingerprints
    strong_hash = Column(String(32), nullable=True)
    medium_hash = Column(String(32), nullable=True)
    weak_hash = Column(String(32), nullable=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # Constraints
    __table_args__ = (
        UniqueConstraint("source_platform", "source_listing_id", name="uix_platform_listing"),
        Index("idx_source_platform", "source_platform"),
        Index("idx_district", "district"),
        Index("idx_strong_hash", "strong_hash"),
        Index("idx_medium_hash", "medium_hash"),
        Index("idx_weak_hash", "weak_hash"),
        Index("idx_is_active", "is_active"),
    )

    # Relationships
    canonical_property = relationship("CanonicalProperty", back_populates="source_listings")
    price_history = relationship("PriceHistory", back_populates="source_listing")
    extended_fields = relationship("SourceListingExtendedField", back_populates="source_listing")

    def __repr__(self):
        return (
            f"<SourceListing(id={self.id}, platform={self.source_platform}, "
            f"listing_id={self.source_listing_id}, price={self.asking_price_wan}萬)>"
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "canonical_id": self.canonical_id,
            "source_platform": self.source_platform,
            "source_listing_id": self.source_listing_id,
            "raw_address": self.raw_address,
            "raw_community": self.raw_community,
            "district": self.district,
            "asking_price_wan": self.asking_price_wan,
            "building_area_ping": self.building_area_ping,
            "floor": self.floor,
            "total_floors": self.total_floors,
            "rooms": self.rooms,
            "building_age_years": self.building_age_years,
            "building_type": self.building_type,
            "lat": self.lat,
            "lon": self.lon,
            "listing_url": self.listing_url,
            "listing_title": self.listing_title,
            "cover_photo_url": self.cover_photo_url,
            "agent_company": self.agent_company,
            "agent_brokerage": self.agent_brokerage,
            "agent_branch": self.agent_branch,
            "agent_phone": self.agent_phone,
            "has_parking": self.has_parking,
            "parking_type": self.parking_type,
            "parking_price_wan": self.parking_price_wan,
            "property_description": self.property_description,
            "is_active": self.is_active,
            "first_seen_at": self.first_seen_at.isoformat() if self.first_seen_at else None,
            "last_seen_at": self.last_seen_at.isoformat() if self.last_seen_at else None,
        }

    # =========================================================================
    # Validation Hooks
    # =========================================================================

    @validates('asking_price_wan')
    def validate_price(self, key: str, value: Optional[float]) -> Optional[float]:
        """
        Validate asking price with logging for unusual values.

        Normal range: 50萬 - 100,000萬 (500K - 1B TWD)
        """
        if value is None:
            return value

        if value < 0:
            validation_logger.error(
                f"Negative price rejected: {value}萬 for listing {self.source_listing_id}"
            )
            raise ValueError(f"Price cannot be negative: {value}萬")

        if value < 50:
            validation_logger.warning(
                f"Unusually low price: {value}萬 for listing {self.source_listing_id} "
                f"(platform: {self.source_platform})"
            )
        elif value > 100000:
            validation_logger.warning(
                f"Unusually high price: {value}萬 for listing {self.source_listing_id} "
                f"(platform: {self.source_platform})"
            )

        return value

    @validates('building_area_ping')
    def validate_area(self, key: str, value: Optional[float]) -> Optional[float]:
        """
        Validate building area with logging for unusual values.

        Normal range: 3坪 - 500坪
        """
        if value is None:
            return value

        if value < 0:
            validation_logger.error(
                f"Negative area rejected: {value}坪 for listing {self.source_listing_id}"
            )
            raise ValueError(f"Area cannot be negative: {value}坪")

        if value < 3:
            validation_logger.warning(
                f"Unusually small area: {value}坪 for listing {self.source_listing_id}"
            )
        elif value > 500:
            validation_logger.warning(
                f"Unusually large area: {value}坪 for listing {self.source_listing_id}"
            )

        return value

    @validates('floor')
    def validate_floor(self, key: str, value: Optional[int]) -> Optional[int]:
        """
        Validate floor number.

        Normal range: -5 (basement) to 100 (high-rise)
        """
        if value is None:
            return value

        if value < -5:
            validation_logger.warning(
                f"Deep basement floor: {value}F for listing {self.source_listing_id}"
            )
        elif value > 100:
            validation_logger.warning(
                f"Unusually high floor: {value}F for listing {self.source_listing_id}"
            )

        return value

    @validates('total_floors')
    def validate_total_floors(self, key: str, value: Optional[int]) -> Optional[int]:
        """
        Validate total floors.

        Normal range: 1 to 100
        """
        if value is None:
            return value

        if value < 1:
            validation_logger.error(
                f"Invalid total_floors: {value} for listing {self.source_listing_id}"
            )
            raise ValueError(f"Total floors must be at least 1: {value}")

        if value > 100:
            validation_logger.warning(
                f"Unusually tall building: {value} floors for listing {self.source_listing_id}"
            )

        return value

    @validates('building_age_years')
    def validate_building_age(self, key: str, value: Optional[int]) -> Optional[int]:
        """
        Validate building age.

        Normal range: 0 to 100 years
        """
        if value is None:
            return value

        if value < 0:
            validation_logger.warning(
                f"Negative building age (future construction?): {value} years "
                f"for listing {self.source_listing_id}"
            )
            # Allow negative (pre-sale/under construction) but log it
            return value

        if value > 100:
            validation_logger.warning(
                f"Very old building: {value} years for listing {self.source_listing_id}"
            )

        return value

    @validates('lat')
    def validate_latitude(self, key: str, value: Optional[float]) -> Optional[float]:
        """
        Validate latitude for Taiwan region.

        Taiwan latitude range: ~21.9 to ~25.3
        """
        if value is None:
            return value

        if not (21.5 <= value <= 26.0):
            validation_logger.warning(
                f"Latitude outside Taiwan: {value} for listing {self.source_listing_id}"
            )

        return value

    @validates('lon')
    def validate_longitude(self, key: str, value: Optional[float]) -> Optional[float]:
        """
        Validate longitude for Taiwan region.

        Taiwan longitude range: ~119.5 to ~122.0
        """
        if value is None:
            return value

        if not (119.0 <= value <= 122.5):
            validation_logger.warning(
                f"Longitude outside Taiwan: {value} for listing {self.source_listing_id}"
            )

        return value

    def check_data_consistency(self) -> List[str]:
        """
        Check for logical consistency issues in the listing data.

        Returns:
            List of consistency issue descriptions (empty if all valid)
        """
        issues = []

        # Floor vs total_floors consistency
        if self.floor is not None and self.total_floors is not None:
            # Positive floor should not exceed total floors
            if self.floor > 0 and self.floor > self.total_floors:
                issues.append(
                    f"floor ({self.floor}) exceeds total_floors ({self.total_floors})"
                )
            # Total floors should be positive
            if self.total_floors < 1:
                issues.append(
                    f"total_floors ({self.total_floors}) must be at least 1"
                )

        # Price per ping calculation check
        if (self.asking_price_wan is not None and
            self.building_area_ping is not None and
            self.building_area_ping > 0):

            price_per_ping = self.asking_price_wan / self.building_area_ping

            # Taoyuan typical range: 10-80萬/坪
            if price_per_ping < 5:
                issues.append(
                    f"price_per_ping ({price_per_ping:.1f}萬/坪) unusually low"
                )
            elif price_per_ping > 150:
                issues.append(
                    f"price_per_ping ({price_per_ping:.1f}萬/坪) unusually high"
                )

        # Room count vs area consistency
        if (self.rooms is not None and
            self.building_area_ping is not None and
            self.building_area_ping > 0):

            area_per_room = self.building_area_ping / self.rooms if self.rooms > 0 else 0

            # Very small rooms (< 3坪/room) or very large (> 30坪/room)
            if self.rooms > 0:
                if area_per_room < 2:
                    issues.append(
                        f"area_per_room ({area_per_room:.1f}坪) suspiciously small"
                    )
                elif area_per_room > 50:
                    issues.append(
                        f"area_per_room ({area_per_room:.1f}坪) unusually large"
                    )

        # Coordinate consistency
        if (self.lat is not None) != (self.lon is not None):
            issues.append("incomplete coordinates (lat/lon mismatch)")

        # Building type vs floor consistency
        if self.building_type and self.floor is not None:
            # Transparent floor (ground floor apartment) should typically be floor 1-3
            if "透天" in str(self.building_type) and self.floor > 5:
                issues.append(
                    f"透天厝 (townhouse) with high floor ({self.floor}F) is unusual"
                )

        return issues

    def get_validation_summary(self) -> Dict[str, Any]:
        """
        Get a summary of validation status for this listing.

        Returns:
            Dictionary with validation status and any issues
        """
        issues = self.check_data_consistency()

        # Check field completeness
        required_fields = ['asking_price_wan', 'building_area_ping', 'district']
        optional_fields = ['floor', 'total_floors', 'rooms', 'building_age_years', 'lat', 'lon']

        missing_required = [f for f in required_fields if getattr(self, f) is None]
        missing_optional = [f for f in optional_fields if getattr(self, f) is None]

        completeness = 1.0 - (len(missing_required) / len(required_fields))
        optional_completeness = 1.0 - (len(missing_optional) / len(optional_fields))

        return {
            "listing_id": self.source_listing_id,
            "platform": self.source_platform,
            "is_valid": len(issues) == 0 and len(missing_required) == 0,
            "consistency_issues": issues,
            "missing_required": missing_required,
            "missing_optional": missing_optional,
            "required_completeness": completeness,
            "optional_completeness": optional_completeness,
            "overall_completeness": (completeness + optional_completeness) / 2,
        }


# =============================================================================
# Canonical Properties Model
# =============================================================================

class CanonicalProperty(Base):
    """
    Model for deduplicated/merged properties.

    Combines data from multiple sources with confidence tracking.
    """
    __tablename__ = "canonical_properties"

    canonical_id = Column(String(64), primary_key=True)

    # Fingerprints
    strong_hash = Column(String(32), nullable=False)
    medium_hash = Column(String(32), nullable=False)
    weak_hash = Column(String(32), nullable=False)

    # Inferred address
    inferred_address = Column(Text, nullable=True)
    address_confidence = Column(Float, nullable=True)
    address_source_method = Column(String(30), nullable=True)

    # Inferred community
    inferred_community = Column(String(100), nullable=True)
    community_confidence = Column(Float, nullable=True)
    community_match_type = Column(String(20), nullable=True)

    # District
    district = Column(String(20), nullable=True)

    # Reconciled price
    reconciled_price_wan = Column(Float, nullable=True)
    reconciled_price_std = Column(Float, nullable=True)
    price_confidence = Column(String(10), nullable=True)
    price_variance_pct = Column(Float, nullable=True)
    price_source_weights_json = Column(Text, nullable=True)

    # Property attributes with confidences
    building_area_ping = Column(Float, nullable=True)
    building_area_confidence = Column(Float, nullable=True)

    floor = Column(Integer, nullable=True)
    floor_confidence = Column(Float, nullable=True)

    total_floors = Column(Integer, nullable=True)
    total_floors_confidence = Column(Float, nullable=True)

    rooms = Column(Integer, nullable=True)
    rooms_confidence = Column(Float, nullable=True)

    halls = Column(Integer, nullable=True)
    bathrooms = Column(Integer, nullable=True)

    building_age_years = Column(Integer, nullable=True)
    building_age_confidence = Column(Float, nullable=True)
    building_age_source = Column(String(20), nullable=True)

    building_type = Column(String(20), nullable=True)
    building_type_confidence = Column(Float, nullable=True)

    # Geolocation
    lat = Column(Float, nullable=True)
    lon = Column(Float, nullable=True)
    geolocation_confidence = Column(Float, nullable=True)

    # Data quality
    field_completeness_score = Column(Float, nullable=True)
    data_quality_grade = Column(String(1), nullable=True)

    # Source tracking
    source_count = Column(Integer, default=1)
    source_platforms_json = Column(Text, nullable=True)
    earliest_first_seen = Column(DateTime, nullable=True)
    true_listing_age_days = Column(Integer, nullable=True)

    # Urgency
    urgency_tier = Column(String(20), nullable=True)

    # ML readiness
    ml_ready = Column(Boolean, default=False)
    ml_feature_availability_score = Column(Float, nullable=True)

    # Best URL
    best_listing_url = Column(Text, nullable=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    last_reconciliation_at = Column(DateTime, nullable=True)

    # Indexes
    __table_args__ = (
        Index("idx_cp_strong_hash", "strong_hash"),
        Index("idx_cp_medium_hash", "medium_hash"),
        Index("idx_cp_weak_hash", "weak_hash"),
        Index("idx_cp_district", "district"),
        Index("idx_cp_quality_grade", "data_quality_grade"),
    )

    # Relationships
    source_listings = relationship("SourceListing", back_populates="canonical_property")
    field_confidences = relationship("FieldConfidence", back_populates="canonical_property")
    audit_trails = relationship("InferenceAuditTrail", back_populates="canonical_property")

    def __repr__(self):
        return (
            f"<CanonicalProperty(id={self.canonical_id}, "
            f"price={self.reconciled_price_wan}萬, grade={self.data_quality_grade})>"
        )

    @property
    def source_platforms(self) -> List[str]:
        """Get list of source platforms."""
        if self.source_platforms_json:
            return json.loads(self.source_platforms_json)
        return []

    # =========================================================================
    # Validation Hooks
    # =========================================================================

    @validates('reconciled_price_wan')
    def validate_reconciled_price(self, key: str, value: Optional[float]) -> Optional[float]:
        """Validate reconciled price."""
        if value is None:
            return value

        if value < 0:
            validation_logger.error(
                f"Negative reconciled price: {value}萬 for canonical {self.canonical_id}"
            )
            raise ValueError(f"Reconciled price cannot be negative: {value}萬")

        if value < 50 or value > 100000:
            validation_logger.warning(
                f"Unusual reconciled price: {value}萬 for canonical {self.canonical_id}"
            )

        return value

    @validates('price_variance_pct')
    def validate_price_variance(self, key: str, value: Optional[float]) -> Optional[float]:
        """Validate price variance percentage."""
        if value is None:
            return value

        if value > 50:
            validation_logger.warning(
                f"High price variance: {value}% for canonical {self.canonical_id} "
                "(indicates significant disagreement between sources)"
            )

        return value

    @validates('data_quality_grade')
    def validate_quality_grade(self, key: str, value: Optional[str]) -> Optional[str]:
        """Validate data quality grade."""
        if value is None:
            return value

        valid_grades = ['A', 'B', 'C', 'D', 'F']
        if value.upper() not in valid_grades:
            validation_logger.warning(
                f"Unknown quality grade: {value} for canonical {self.canonical_id}"
            )

        return value.upper() if value else value

    def check_data_consistency(self) -> List[str]:
        """
        Check for logical consistency issues in canonical property data.

        Returns:
            List of consistency issue descriptions
        """
        issues = []

        # Check source count vs source platforms
        if self.source_platforms_json:
            platforms = json.loads(self.source_platforms_json)
            if len(platforms) != self.source_count:
                issues.append(
                    f"source_count ({self.source_count}) doesn't match "
                    f"platforms list length ({len(platforms)})"
                )

        # Check floor consistency
        if self.floor is not None and self.total_floors is not None:
            if self.floor > 0 and self.floor > self.total_floors:
                issues.append(
                    f"floor ({self.floor}) exceeds total_floors ({self.total_floors})"
                )

        # Check confidence values are in valid range
        confidence_fields = [
            ('address_confidence', self.address_confidence),
            ('community_confidence', self.community_confidence),
            ('building_area_confidence', self.building_area_confidence),
            ('floor_confidence', self.floor_confidence),
            ('rooms_confidence', self.rooms_confidence),
            ('building_age_confidence', self.building_age_confidence),
            ('building_type_confidence', self.building_type_confidence),
            ('geolocation_confidence', self.geolocation_confidence),
        ]

        for field_name, confidence in confidence_fields:
            if confidence is not None:
                if not (0.0 <= confidence <= 1.0):
                    issues.append(
                        f"{field_name} ({confidence}) outside valid range [0, 1]"
                    )

        # Check completeness score
        if self.field_completeness_score is not None:
            if not (0.0 <= self.field_completeness_score <= 1.0):
                issues.append(
                    f"field_completeness_score ({self.field_completeness_score}) "
                    "outside valid range [0, 1]"
                )

        # Check ML readiness consistency
        if self.ml_ready and self.data_quality_grade in ['D', 'F']:
            issues.append(
                f"ml_ready=True but quality_grade={self.data_quality_grade} is low"
            )

        return issues

    def get_validation_summary(self) -> Dict[str, Any]:
        """
        Get a summary of validation status for this canonical property.

        Returns:
            Dictionary with validation status and any issues
        """
        issues = self.check_data_consistency()

        # Calculate average confidence
        confidence_values = [
            v for v in [
                self.address_confidence,
                self.community_confidence,
                self.building_area_confidence,
                self.floor_confidence,
                self.rooms_confidence,
                self.building_age_confidence,
                self.geolocation_confidence,
            ] if v is not None
        ]

        avg_confidence = sum(confidence_values) / len(confidence_values) if confidence_values else 0.0

        return {
            "canonical_id": self.canonical_id,
            "is_valid": len(issues) == 0,
            "consistency_issues": issues,
            "source_count": self.source_count,
            "data_quality_grade": self.data_quality_grade,
            "field_completeness": self.field_completeness_score,
            "average_confidence": round(avg_confidence, 3),
            "ml_ready": self.ml_ready,
        }


# =============================================================================
# Field Confidence Model
# =============================================================================

class FieldConfidence(Base):
    """
    Model for per-field confidence tracking.
    """
    __tablename__ = "field_confidences"

    canonical_id = Column(String(64), ForeignKey("canonical_properties.canonical_id"), primary_key=True)
    field_name = Column(String(50), primary_key=True)
    value = Column(Text, nullable=True)
    confidence = Column(Float, nullable=True)
    source_platforms = Column(Text, nullable=True)
    inference_method = Column(String(30), nullable=True)
    inferred_at = Column(DateTime, default=datetime.now)

    # Relationships
    canonical_property = relationship("CanonicalProperty", back_populates="field_confidences")


# =============================================================================
# Inference Audit Trail Model
# =============================================================================

class InferenceAuditTrail(Base):
    """
    Model for tracking inference decisions.
    """
    __tablename__ = "inference_audit_trail"

    id = Column(Integer, primary_key=True, autoincrement=True)
    canonical_id = Column(String(64), ForeignKey("canonical_properties.canonical_id"), nullable=True)
    source_listing_id = Column(Integer, ForeignKey("source_listings.id"), nullable=True)
    inference_type = Column(String(30), nullable=False)
    input_data_json = Column(Text, nullable=True)
    output_value = Column(Text, nullable=True)
    confidence = Column(Float, nullable=True)
    strategy_used = Column(String(50), nullable=True)
    alternatives_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.now)

    # Relationships
    canonical_property = relationship("CanonicalProperty", back_populates="audit_trails")


# =============================================================================
# Price History Model
# =============================================================================

class PriceHistory(Base):
    """
    Model for tracking price changes over time.
    """
    __tablename__ = "price_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_listing_id = Column(Integer, ForeignKey("source_listings.id"), nullable=False)
    recorded_price_wan = Column(Float, nullable=False)
    recorded_at = Column(DateTime, default=datetime.now)
    price_change_wan = Column(Float, nullable=True)
    price_change_pct = Column(Float, nullable=True)

    # Relationships
    source_listing = relationship("SourceListing", back_populates="price_history")


# =============================================================================
# Community Name Mapping Model
# =============================================================================

class CommunityNameMapping(Base):
    """
    Model for mapping platform-specific community names to canonical names.
    """
    __tablename__ = "community_name_mapping"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_name = Column(String(100), nullable=False)
    source_platform = Column(String(20), nullable=False)
    canonical_name = Column(String(100), nullable=True)
    district = Column(String(20), nullable=True)
    match_confidence = Column(Float, nullable=True)
    match_method = Column(String(20), nullable=True)
    validated_by = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        UniqueConstraint("source_name", "source_platform", name="uix_source_name_platform"),
    )


# =============================================================================
# Agent Company Models (for company-based inference)
# =============================================================================

class AgentBrokerage(Base):
    """
    Model for licensed real estate brokerages (經紀業).

    This is the top-level company that holds the real estate license.
    Multiple brands/franchises may operate under one brokerage.
    """
    __tablename__ = "agent_brokerages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    brokerage_name = Column(String(100), nullable=False, unique=True)  # 經紀業名稱
    license_number = Column(String(50), nullable=True)                  # 營業執照號碼
    normalized_name = Column(String(100), nullable=True)               # 標準化名稱 (for matching)

    # Statistics for inference
    total_listings_count = Column(Integer, default=0)
    active_listings_count = Column(Integer, default=0)
    avg_price_per_ping = Column(Float, nullable=True)
    primary_districts_json = Column(Text, nullable=True)  # JSON array of main operating districts

    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # Relationships
    companies = relationship("AgentCompany", back_populates="brokerage")

    __table_args__ = (
        Index("idx_brokerage_normalized", "normalized_name"),
    )


class AgentCompany(Base):
    """
    Model for real estate company brands (公司品牌).

    A brand like "永慶不動產" or "信義房屋" that may have multiple branches.
    """
    __tablename__ = "agent_companies"

    id = Column(Integer, primary_key=True, autoincrement=True)
    company_name = Column(String(100), nullable=False)          # 公司品牌名稱
    normalized_name = Column(String(100), nullable=True)        # 標準化名稱
    brokerage_id = Column(Integer, ForeignKey("agent_brokerages.id"), nullable=True)

    # Brand type
    brand_type = Column(String(20), nullable=True)  # 'franchise', 'direct', 'independent'
    is_franchise = Column(Boolean, default=False)   # 是否為加盟店系統

    # Statistics
    total_listings_count = Column(Integer, default=0)
    branch_count = Column(Integer, default=0)

    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # Relationships
    brokerage = relationship("AgentBrokerage", back_populates="companies")
    branches = relationship("AgentBranch", back_populates="company")

    __table_args__ = (
        Index("idx_company_normalized", "normalized_name"),
        UniqueConstraint("company_name", "brokerage_id", name="uix_company_brokerage"),
    )


class AgentBranch(Base):
    """
    Model for branch offices (分公司/加盟店).

    Individual office locations under a company brand.
    """
    __tablename__ = "agent_branches"

    id = Column(Integer, primary_key=True, autoincrement=True)
    branch_name = Column(String(100), nullable=False)           # 分公司/加盟店名稱
    normalized_name = Column(String(100), nullable=True)        # 標準化名稱
    company_id = Column(Integer, ForeignKey("agent_companies.id"), nullable=True)

    # Location
    district = Column(String(20), nullable=True)
    address = Column(Text, nullable=True)
    phone = Column(String(30), nullable=True)

    # Statistics
    total_listings_count = Column(Integer, default=0)
    active_listings_count = Column(Integer, default=0)
    agent_count = Column(Integer, default=0)

    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # Relationships
    company = relationship("AgentCompany", back_populates="branches")
    agents = relationship("Agent", back_populates="branch")

    __table_args__ = (
        Index("idx_branch_normalized", "normalized_name"),
        Index("idx_branch_district", "district"),
    )


class Agent(Base):
    """
    Model for individual real estate agents.

    Tracks individual agents for deduplication and inference.
    """
    __tablename__ = "agents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    agent_name = Column(String(50), nullable=False)
    normalized_name = Column(String(50), nullable=True)
    branch_id = Column(Integer, ForeignKey("agent_branches.id"), nullable=True)

    # Contact info
    phone = Column(String(30), nullable=True)
    phone_normalized = Column(String(20), nullable=True)  # Digits only for matching

    # Platform presence
    platforms_json = Column(Text, nullable=True)  # JSON: {"591": "agent_id", "rakuya": "agent_id"}

    # Verification status
    is_verified = Column(Boolean, default=False)

    # Statistics
    total_listings_count = Column(Integer, default=0)
    active_listings_count = Column(Integer, default=0)
    avg_price_per_ping = Column(Float, nullable=True)
    primary_district = Column(String(20), nullable=True)

    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # Relationships
    branch = relationship("AgentBranch", back_populates="agents")

    __table_args__ = (
        Index("idx_agent_normalized", "normalized_name"),
        Index("idx_agent_phone", "phone_normalized"),
    )


class AgentCompanyMapping(Base):
    """
    Model for mapping raw agent/company strings to canonical entities.

    Similar to CommunityNameMapping, this helps standardize company names
    across different platforms.
    """
    __tablename__ = "agent_company_mapping"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_platform = Column(String(20), nullable=False)
    source_text = Column(String(200), nullable=False)     # Raw text from platform
    field_type = Column(String(20), nullable=False)       # 'company', 'brokerage', 'branch', 'agent'

    # Matched entity
    brokerage_id = Column(Integer, ForeignKey("agent_brokerages.id"), nullable=True)
    company_id = Column(Integer, ForeignKey("agent_companies.id"), nullable=True)
    branch_id = Column(Integer, ForeignKey("agent_branches.id"), nullable=True)
    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=True)

    # Matching metadata
    match_confidence = Column(Float, nullable=True)
    match_method = Column(String(30), nullable=True)  # 'exact', 'fuzzy', 'phone_match', 'manual'
    validated_by = Column(String(20), nullable=True)  # 'auto', 'manual'

    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        UniqueConstraint("source_platform", "source_text", "field_type",
                         name="uix_agent_mapping"),
        Index("idx_agent_mapping_source", "source_platform", "source_text"),
    )


# =============================================================================
# Scraping Session Model
# =============================================================================

class ScrapingSession(Base):
    """
    Model for tracking scraping activity.
    """
    __tablename__ = "scraping_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    platform = Column(String(20), nullable=False)
    region = Column(String(50), nullable=True)
    started_at = Column(DateTime, default=datetime.now)
    completed_at = Column(DateTime, nullable=True)
    status = Column(String(20), nullable=True)
    listings_scraped = Column(Integer, default=0)
    listings_new = Column(Integer, default=0)
    listings_updated = Column(Integer, default=0)
    errors_count = Column(Integer, default=0)
    error_details_json = Column(Text, nullable=True)


# =============================================================================
# Extended Fields Model
# =============================================================================

class SourceListingExtendedField(Base):
    """
    Model for platform-specific extended fields.
    """
    __tablename__ = "source_listing_extended_fields"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_listing_id = Column(Integer, ForeignKey("source_listings.id"), nullable=False)
    field_name = Column(String(50), nullable=False)
    field_value = Column(Text, nullable=True)
    field_type = Column(String(20), nullable=True)
    platform_specific = Column(Boolean, default=True)

    __table_args__ = (
        UniqueConstraint("source_listing_id", "field_name", name="uix_listing_field"),
    )

    # Relationships
    source_listing = relationship("SourceListing", back_populates="extended_fields")


# =============================================================================
# Database Utilities
# =============================================================================

class ListingRepository:
    """
    Repository for managing listings in the database.
    """

    def __init__(self, session: Session):
        self.session = session

    def upsert_source_listing(
        self,
        platform: str,
        listing_id: str,
        data: Dict[str, Any],
        raw_json: str
    ) -> SourceListing:
        """
        Insert or update a source listing.

        Args:
            platform: Platform identifier
            listing_id: Platform-specific listing ID
            data: Parsed listing data
            raw_json: Original JSON response

        Returns:
            SourceListing instance
        """
        # Check if exists
        existing = self.session.query(SourceListing).filter_by(
            source_platform=platform,
            source_listing_id=listing_id
        ).first()

        if existing:
            # Update existing
            for key, value in data.items():
                if hasattr(existing, key) and value is not None:
                    setattr(existing, key, value)
            existing.raw_data_json = raw_json
            existing.last_seen_at = datetime.now()
            existing.is_active = True

            # Check for price change
            if existing.asking_price_wan != data.get("asking_price_wan"):
                old_price = existing.asking_price_wan
                new_price = data.get("asking_price_wan", old_price)
                if old_price and new_price and old_price != new_price:
                    price_change = PriceHistory(
                        source_listing_id=existing.id,
                        recorded_price_wan=new_price,
                        price_change_wan=new_price - old_price,
                        price_change_pct=((new_price - old_price) / old_price) * 100
                    )
                    self.session.add(price_change)

            return existing
        else:
            # Create new
            listing = SourceListing(
                source_platform=platform,
                source_listing_id=listing_id,
                raw_address=data.get("raw_address", ""),
                raw_community=data.get("raw_community"),
                district=data.get("district"),
                asking_price_wan=data.get("asking_price_wan", 0),
                building_area_ping=data.get("building_area_ping", 0),
                floor=data.get("floor"),
                total_floors=data.get("total_floors"),
                rooms=data.get("rooms"),
                halls=data.get("halls"),
                bathrooms=data.get("bathrooms"),
                building_age_years=data.get("building_age_years"),
                building_type=data.get("building_type"),
                lat=data.get("lat"),
                lon=data.get("lon"),
                has_photos=data.get("has_photos", False),
                photo_count=data.get("photo_count", 0),
                agent_verified=data.get("agent_verified", False),
                has_complete_address=data.get("has_complete_address", False),
                has_floor_plan=data.get("has_floor_plan", False),
                listing_url=data.get("listing_url"),
                agent_name=data.get("agent_name"),
                # New fields
                listing_title=data.get("listing_title"),
                cover_photo_url=data.get("cover_photo_url"),
                agent_company=data.get("agent_company"),
                agent_brokerage=data.get("agent_brokerage"),
                agent_branch=data.get("agent_branch"),
                agent_phone=data.get("agent_phone"),
                has_parking=data.get("has_parking"),
                parking_type=data.get("parking_type"),
                parking_price_wan=data.get("parking_price_wan"),
                property_description=data.get("property_description"),
                raw_data_json=raw_json,
            )
            self.session.add(listing)
            return listing

    def get_active_listings(
        self,
        platform: Optional[str] = None,
        district: Optional[str] = None,
        limit: int = 100
    ) -> List[SourceListing]:
        """
        Get active listings with optional filters.

        Args:
            platform: Filter by platform
            district: Filter by district
            limit: Maximum number of results

        Returns:
            List of SourceListing instances
        """
        query = self.session.query(SourceListing).filter(SourceListing.is_active == True)

        if platform:
            query = query.filter(SourceListing.source_platform == platform)
        if district:
            query = query.filter(SourceListing.district == district)

        return query.order_by(SourceListing.last_seen_at.desc()).limit(limit).all()

    def mark_stale_listings(self, platform: str, active_ids: List[str]) -> int:
        """
        Mark listings as inactive if not in the active list.

        Args:
            platform: Platform identifier
            active_ids: List of currently active listing IDs

        Returns:
            Number of listings marked inactive
        """
        count = self.session.query(SourceListing).filter(
            SourceListing.source_platform == platform,
            SourceListing.is_active == True,
            ~SourceListing.source_listing_id.in_(active_ids)
        ).update({"is_active": False}, synchronize_session=False)

        return count

    def get_platform_stats(self, platform: str) -> Dict[str, Any]:
        """
        Get statistics for a platform.

        Args:
            platform: Platform identifier

        Returns:
            Dictionary with statistics
        """
        from sqlalchemy import func

        stats = self.session.query(
            func.count(SourceListing.id).label("total"),
            func.sum(SourceListing.is_active.cast(Integer)).label("active"),
            func.avg(SourceListing.asking_price_wan).label("avg_price"),
            func.avg(SourceListing.building_area_ping).label("avg_area"),
        ).filter(SourceListing.source_platform == platform).first()

        return {
            "platform": platform,
            "total_listings": stats.total or 0,
            "active_listings": stats.active or 0,
            "avg_price_wan": round(stats.avg_price or 0, 2),
            "avg_area_ping": round(stats.avg_area or 0, 2),
        }
