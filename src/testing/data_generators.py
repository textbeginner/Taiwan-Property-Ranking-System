"""
Data generators for testing the property listing pipeline.

Generates simulated property listings for testing validation,
deduplication, price reconciliation, and feature engineering.
"""

import json
import random
import string
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
import hashlib

# Import from parent module when available
try:
    from ..scrapers.base import RawListing, PLATFORM_RELIABILITY
except ImportError:
    # Fallback for standalone testing
    RawListing = None
    PLATFORM_RELIABILITY = {
        "591": 0.90,
        "rakuya": 0.85,
        "leju": 0.80,
        "houseprice": 0.75,
        "housefun": 0.70,
    }


# =============================================================================
# Constants and Configuration
# =============================================================================

# Taoyuan districts with approximate coordinates
TAOYUAN_DISTRICTS = {
    "桃園區": {"lat": 24.9936, "lon": 121.3010, "price_factor": 1.0},
    "中壢區": {"lat": 24.9656, "lon": 121.2249, "price_factor": 0.95},
    "平鎮區": {"lat": 24.9238, "lon": 121.2179, "price_factor": 0.85},
    "八德區": {"lat": 24.9286, "lon": 121.2847, "price_factor": 0.90},
    "楊梅區": {"lat": 24.9078, "lon": 121.1460, "price_factor": 0.75},
    "蘆竹區": {"lat": 25.0456, "lon": 121.2939, "price_factor": 0.92},
    "龜山區": {"lat": 25.0256, "lon": 121.3564, "price_factor": 0.88},
    "龍潭區": {"lat": 24.8636, "lon": 121.2196, "price_factor": 0.70},
    "大溪區": {"lat": 24.8802, "lon": 121.2866, "price_factor": 0.72},
    "大園區": {"lat": 25.0636, "lon": 121.1958, "price_factor": 0.78},
    "觀音區": {"lat": 25.0336, "lon": 121.0789, "price_factor": 0.65},
    "新屋區": {"lat": 24.9686, "lon": 121.0669, "price_factor": 0.60},
    "復興區": {"lat": 24.8186, "lon": 121.3528, "price_factor": 0.55},
}

# Common community name patterns
COMMUNITY_NAMES = [
    "台北花園", "陽光城", "綠之堡", "富貴名邸", "大樓家園",
    "皇家特區", "領袖天下", "文化新城", "科技園區", "悅來春天",
    "水岸風情", "森之丘", "翠堤春曉", "美麗人生", "帝王行館",
    "中央公園", "國際新城", "都會學府", "雲頂大廈", "翡翠森林",
]

# Road name patterns for address generation
ROAD_NAMES = [
    "中正路", "中山路", "民生路", "復興路", "和平路",
    "文化路", "建國路", "中華路", "光明路", "大同路",
    "民權路", "新生路", "延平路", "成功路", "自由路",
    "忠孝路", "仁愛路", "信義路", "永安路", "經國路",
]

# Building types with distribution weights
BUILDING_TYPES = {
    "電梯大樓": 0.40,
    "公寓": 0.25,
    "透天厝": 0.15,
    "華廈": 0.10,
    "套房": 0.07,
    "別墅": 0.03,
}

# Platform list
PLATFORMS = list(PLATFORM_RELIABILITY.keys())


# =============================================================================
# Helper Functions
# =============================================================================

def _weighted_choice(choices: Dict[str, float]) -> str:
    """Make a weighted random choice from a dictionary."""
    items = list(choices.keys())
    weights = list(choices.values())
    return random.choices(items, weights=weights, k=1)[0]


def _generate_listing_id(platform: str) -> str:
    """Generate a realistic-looking listing ID for a platform."""
    if platform == "591":
        return str(random.randint(10000000, 99999999))
    elif platform == "rakuya":
        return f"RK{random.randint(100000, 999999)}"
    elif platform == "leju":
        return f"LJ-{random.randint(10000, 99999)}"
    elif platform == "houseprice":
        return f"HP{random.randint(100000, 999999)}"
    elif platform == "housefun":
        return f"HF-{random.randint(10000, 99999)}"
    else:
        return f"{platform[:2].upper()}{random.randint(100000, 999999)}"


def _generate_address(district: str) -> str:
    """Generate a realistic Taoyuan address."""
    road = random.choice(ROAD_NAMES)
    section = random.randint(1, 3) if random.random() > 0.5 else None
    lane = random.randint(1, 200) if random.random() > 0.3 else None
    alley = random.randint(1, 30) if lane and random.random() > 0.5 else None
    number = random.randint(1, 300)
    floor = random.randint(1, 15) if random.random() > 0.4 else None

    parts = [f"桃園市{district}"]

    if section:
        parts.append(f"{road}{section}段")
    else:
        parts.append(road)

    if lane:
        parts.append(f"{lane}巷")
    if alley:
        parts.append(f"{alley}弄")

    parts.append(f"{number}號")

    if floor:
        parts.append(f"{floor}樓")

    return "".join(parts)


def _generate_community_name() -> Optional[str]:
    """Generate a community name (sometimes None)."""
    if random.random() > 0.6:  # 60% chance of having a community name
        base_name = random.choice(COMMUNITY_NAMES)
        # Sometimes add suffix
        if random.random() > 0.7:
            suffix = random.choice(["社區", "大廈", "新城", "花園", ""])
            return f"{base_name}{suffix}"
        return base_name
    return None


# =============================================================================
# Base Generator Class
# =============================================================================

@dataclass
class GeneratedListing:
    """Container for a generated listing with metadata."""
    data: Dict[str, Any]
    category: str  # "normal", "edge_case", "conflict", "error"
    subcategory: str  # More specific classification
    notes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary with full metadata."""
        return {
            **self.data,
            "_generation_metadata": {
                "category": self.category,
                "subcategory": self.subcategory,
                "notes": self.notes,
            }
        }


class BaseListingGenerator(ABC):
    """Abstract base class for listing generators."""

    def __init__(self, seed: Optional[int] = None):
        """
        Initialize the generator.

        Args:
            seed: Random seed for reproducibility
        """
        if seed is not None:
            random.seed(seed)
        self.generated_count = 0

    @abstractmethod
    def generate(self, count: int = 1) -> List[GeneratedListing]:
        """
        Generate listings.

        Args:
            count: Number of listings to generate

        Returns:
            List of GeneratedListing objects
        """
        pass

    def _base_listing(self, platform: str, district: str) -> Dict[str, Any]:
        """Create a base listing with common fields."""
        district_info = TAOYUAN_DISTRICTS.get(district, TAOYUAN_DISTRICTS["桃園區"])

        # Add some randomness to coordinates
        lat = district_info["lat"] + random.uniform(-0.02, 0.02)
        lon = district_info["lon"] + random.uniform(-0.02, 0.02)

        return {
            "source_platform": platform,
            "source_listing_id": _generate_listing_id(platform),
            "raw_address": _generate_address(district),
            "raw_community": _generate_community_name(),
            "district": district,
            "lat": lat,
            "lon": lon,
            "scraped_at": datetime.now().isoformat(),
            "listing_url": f"https://{platform}.com.tw/sale/{_generate_listing_id(platform)}",
        }


# =============================================================================
# Normal Listing Generator
# =============================================================================

class NormalListingGenerator(BaseListingGenerator):
    """
    Generates realistic, complete property listings.

    Creates listings that represent typical Taoyuan properties with
    realistic prices, areas, and complete field coverage.
    """

    def generate(self, count: int = 1) -> List[GeneratedListing]:
        """Generate normal, complete listings."""
        listings = []

        for _ in range(count):
            platform = random.choice(PLATFORMS)
            district = random.choice(list(TAOYUAN_DISTRICTS.keys()))
            building_type = _weighted_choice(BUILDING_TYPES)

            listing = self._generate_normal_listing(platform, district, building_type)
            listings.append(listing)
            self.generated_count += 1

        return listings

    def _generate_normal_listing(
        self,
        platform: str,
        district: str,
        building_type: str
    ) -> GeneratedListing:
        """Generate a single normal listing."""
        district_info = TAOYUAN_DISTRICTS[district]
        base = self._base_listing(platform, district)

        # Generate realistic values based on building type
        if building_type == "電梯大樓":
            area = random.uniform(25, 60)
            total_floors = random.randint(8, 25)
            floor = random.randint(2, total_floors - 1)
            rooms = random.randint(2, 4)
            age = random.randint(0, 25)
        elif building_type == "公寓":
            area = random.uniform(20, 45)
            total_floors = random.randint(4, 7)
            floor = random.randint(1, total_floors)
            rooms = random.randint(2, 3)
            age = random.randint(20, 50)
        elif building_type == "透天厝":
            area = random.uniform(40, 100)
            total_floors = random.randint(2, 5)
            floor = 1  # Ground floor
            rooms = random.randint(3, 6)
            age = random.randint(5, 40)
        elif building_type == "華廈":
            area = random.uniform(30, 55)
            total_floors = random.randint(6, 12)
            floor = random.randint(2, total_floors - 1)
            rooms = random.randint(2, 3)
            age = random.randint(10, 30)
        elif building_type == "套房":
            area = random.uniform(8, 20)
            total_floors = random.randint(5, 15)
            floor = random.randint(2, total_floors)
            rooms = 1
            age = random.randint(5, 20)
        else:  # 別墅
            area = random.uniform(80, 200)
            total_floors = random.randint(2, 4)
            floor = 1
            rooms = random.randint(4, 8)
            age = random.randint(0, 30)

        # Calculate price based on area, district, and age
        base_price_per_ping = 35  # Base price in 萬/坪
        price_per_ping = base_price_per_ping * district_info["price_factor"]

        # Adjust for age
        age_factor = max(0.7, 1 - (age * 0.005))  # 0.5% discount per year, min 70%
        price_per_ping *= age_factor

        # Adjust for building type
        type_factors = {
            "電梯大樓": 1.0,
            "公寓": 0.85,
            "透天厝": 0.90,
            "華廈": 0.95,
            "套房": 0.80,
            "別墅": 1.20,
        }
        price_per_ping *= type_factors.get(building_type, 1.0)

        # Add random variance (±10%)
        price_per_ping *= random.uniform(0.90, 1.10)

        total_price = area * price_per_ping

        # Compile the listing
        data = {
            **base,
            "asking_price_wan": round(total_price, 2),
            "building_area_ping": round(area, 2),
            "building_type": building_type,
            "floor": floor,
            "total_floors": total_floors,
            "rooms": rooms,
            "halls": 1 if rooms <= 2 else 2,
            "bathrooms": max(1, rooms // 2),
            "building_age_years": age,
            "photos_count": random.randint(5, 20),
            "agent_name": f"王{random.choice(['小明', '大華', '美麗', '建國', '文雄'])}",
            "agent_verified": random.random() > 0.3,
            "has_floor_plan": random.random() > 0.5,
            "raw_data_json": json.dumps({"generated": True}),
        }

        return GeneratedListing(
            data=data,
            category="normal",
            subcategory=building_type,
            notes=[f"Normal {building_type} listing in {district}"]
        )


# =============================================================================
# Edge Case Generator
# =============================================================================

class EdgeCaseGenerator(BaseListingGenerator):
    """
    Generates boundary condition and edge case data.

    Creates listings that test the limits of validation and processing:
    - Extreme prices (very high/low)
    - Unusual floor configurations
    - Missing optional fields
    - Very old or very new buildings
    """

    def generate(self, count: int = 1) -> List[GeneratedListing]:
        """Generate edge case listings."""
        listings = []

        # Distribution of edge case types
        edge_case_types = [
            "extreme_low_price",
            "extreme_high_price",
            "basement_floor",
            "penthouse",
            "very_old_building",
            "new_construction",
            "minimal_fields",
            "tiny_unit",
            "huge_unit",
            "top_floor_equals_total",
        ]

        for i in range(count):
            case_type = edge_case_types[i % len(edge_case_types)]
            listing = self._generate_edge_case(case_type)
            listings.append(listing)
            self.generated_count += 1

        return listings

    def _generate_edge_case(self, case_type: str) -> GeneratedListing:
        """Generate a specific edge case listing."""
        platform = random.choice(PLATFORMS)
        district = random.choice(list(TAOYUAN_DISTRICTS.keys()))
        base = self._base_listing(platform, district)

        if case_type == "extreme_low_price":
            data = {
                **base,
                "asking_price_wan": 55,  # Just above minimum
                "building_area_ping": 15,
                "building_type": "套房",
                "floor": 3,
                "total_floors": 10,
                "rooms": 1,
                "halls": 0,
                "bathrooms": 1,
                "building_age_years": 40,
                "raw_data_json": json.dumps({"edge_case": case_type}),
            }
            notes = ["Extremely low price, near validation minimum"]

        elif case_type == "extreme_high_price":
            data = {
                **base,
                "asking_price_wan": 50000,  # 5億
                "building_area_ping": 200,
                "building_type": "別墅",
                "floor": 1,
                "total_floors": 4,
                "rooms": 8,
                "halls": 3,
                "bathrooms": 6,
                "building_age_years": 0,
                "raw_data_json": json.dumps({"edge_case": case_type}),
            }
            notes = ["Extremely high price luxury property"]

        elif case_type == "basement_floor":
            data = {
                **base,
                "asking_price_wan": 800,
                "building_area_ping": 25,
                "building_type": "電梯大樓",
                "floor": -1,  # Basement
                "total_floors": 15,
                "rooms": 1,
                "halls": 0,
                "bathrooms": 1,
                "building_age_years": 10,
                "raw_data_json": json.dumps({"edge_case": case_type}),
            }
            notes = ["Basement level unit (B1)"]

        elif case_type == "penthouse":
            total = 50
            data = {
                **base,
                "asking_price_wan": 8000,
                "building_area_ping": 80,
                "building_type": "電梯大樓",
                "floor": total,
                "total_floors": total,
                "rooms": 4,
                "halls": 2,
                "bathrooms": 3,
                "building_age_years": 5,
                "raw_data_json": json.dumps({"edge_case": case_type}),
            }
            notes = [f"Penthouse on floor {total} of {total}"]

        elif case_type == "very_old_building":
            data = {
                **base,
                "asking_price_wan": 600,
                "building_area_ping": 35,
                "building_type": "公寓",
                "floor": 3,
                "total_floors": 5,
                "rooms": 3,
                "halls": 1,
                "bathrooms": 1,
                "building_age_years": 70,  # Very old
                "raw_data_json": json.dumps({"edge_case": case_type}),
            }
            notes = ["70-year-old building, approaching age limit"]

        elif case_type == "new_construction":
            data = {
                **base,
                "asking_price_wan": 1500,
                "building_area_ping": 35,
                "building_type": "電梯大樓",
                "floor": 10,
                "total_floors": 20,
                "rooms": 2,
                "halls": 1,
                "bathrooms": 1,
                "building_age_years": 0,  # Brand new
                "raw_data_json": json.dumps({"edge_case": case_type}),
            }
            notes = ["Brand new construction, age = 0"]

        elif case_type == "minimal_fields":
            # Only required fields
            data = {
                **base,
                "asking_price_wan": 1000,
                "building_area_ping": 30,
                "raw_data_json": json.dumps({"edge_case": case_type}),
                # Explicitly None for optional fields
                "building_type": None,
                "floor": None,
                "total_floors": None,
                "rooms": None,
                "halls": None,
                "bathrooms": None,
                "building_age_years": None,
                "raw_community": None,
            }
            notes = ["Minimal fields - only required data present"]

        elif case_type == "tiny_unit":
            data = {
                **base,
                "asking_price_wan": 150,
                "building_area_ping": 5,  # Very small, near minimum
                "building_type": "套房",
                "floor": 5,
                "total_floors": 10,
                "rooms": 1,
                "halls": 0,
                "bathrooms": 1,
                "building_age_years": 25,
                "raw_data_json": json.dumps({"edge_case": case_type}),
            }
            notes = ["Tiny unit, 5坪, near area minimum"]

        elif case_type == "huge_unit":
            data = {
                **base,
                "asking_price_wan": 20000,
                "building_area_ping": 400,  # Very large
                "building_type": "透天厝",
                "floor": 1,
                "total_floors": 4,
                "rooms": 10,
                "halls": 3,
                "bathrooms": 8,
                "building_age_years": 10,
                "raw_data_json": json.dumps({"edge_case": case_type}),
            }
            notes = ["Very large unit, 400坪"]

        else:  # top_floor_equals_total
            total = 25
            data = {
                **base,
                "asking_price_wan": 2000,
                "building_area_ping": 45,
                "building_type": "電梯大樓",
                "floor": total,
                "total_floors": total,
                "rooms": 3,
                "halls": 2,
                "bathrooms": 2,
                "building_age_years": 3,
                "raw_data_json": json.dumps({"edge_case": case_type}),
            }
            notes = ["Top floor exactly equals total floors"]

        return GeneratedListing(
            data=data,
            category="edge_case",
            subcategory=case_type,
            notes=notes
        )


# =============================================================================
# Conflict Scenario Generator
# =============================================================================

class ConflictScenarioGenerator(BaseListingGenerator):
    """
    Generates cross-platform conflict data.

    Creates sets of listings that represent the same property
    with varying degrees of data conflict:
    - Same property, different prices
    - Community name variations
    - Address format differences
    - Partial field mismatches
    """

    def generate(self, count: int = 1) -> List[GeneratedListing]:
        """Generate conflict scenario listings (returns pairs/groups)."""
        listings = []

        conflict_types = [
            "price_variance_minor",
            "price_variance_major",
            "community_name_variant",
            "address_format_diff",
            "field_subset_diff",
            "multi_platform_conflict",
        ]

        for i in range(count):
            conflict_type = conflict_types[i % len(conflict_types)]
            conflict_set = self._generate_conflict_set(conflict_type)
            listings.extend(conflict_set)
            self.generated_count += len(conflict_set)

        return listings

    def _generate_conflict_set(self, conflict_type: str) -> List[GeneratedListing]:
        """Generate a set of conflicting listings."""
        # Start with a base property
        district = random.choice(list(TAOYUAN_DISTRICTS.keys()))
        base_address = _generate_address(district)
        base_community = _generate_community_name()
        base_area = round(random.uniform(25, 50), 2)
        base_price = round(base_area * random.uniform(30, 45), 2)
        base_floor = random.randint(2, 15)
        base_total = base_floor + random.randint(1, 10)
        base_rooms = random.randint(2, 4)
        base_age = random.randint(5, 25)

        if conflict_type == "price_variance_minor":
            # Same property on two platforms, 5% price difference
            platforms = random.sample(PLATFORMS, 2)

            listing1 = self._create_conflict_listing(
                platform=platforms[0],
                district=district,
                address=base_address,
                community=base_community,
                area=base_area,
                price=base_price,
                floor=base_floor,
                total_floors=base_total,
                rooms=base_rooms,
                age=base_age,
            )

            listing2 = self._create_conflict_listing(
                platform=platforms[1],
                district=district,
                address=base_address,
                community=base_community,
                area=base_area,
                price=base_price * 1.05,  # 5% higher
                floor=base_floor,
                total_floors=base_total,
                rooms=base_rooms,
                age=base_age,
            )

            listing1.subcategory = "price_variance_minor_a"
            listing2.subcategory = "price_variance_minor_b"
            listing1.notes = ["Primary listing in price variance pair"]
            listing2.notes = ["Secondary listing, 5% higher price"]

            return [listing1, listing2]

        elif conflict_type == "price_variance_major":
            # Same property, 20% price difference
            platforms = random.sample(PLATFORMS, 2)

            listing1 = self._create_conflict_listing(
                platform=platforms[0],
                district=district,
                address=base_address,
                community=base_community,
                area=base_area,
                price=base_price,
                floor=base_floor,
                total_floors=base_total,
                rooms=base_rooms,
                age=base_age,
            )

            listing2 = self._create_conflict_listing(
                platform=platforms[1],
                district=district,
                address=base_address,
                community=base_community,
                area=base_area,
                price=base_price * 1.20,  # 20% higher
                floor=base_floor,
                total_floors=base_total,
                rooms=base_rooms,
                age=base_age,
            )

            listing1.subcategory = "price_variance_major_a"
            listing2.subcategory = "price_variance_major_b"
            listing1.notes = ["Primary listing in major price variance pair"]
            listing2.notes = ["Secondary listing, 20% higher price - needs investigation"]

            return [listing1, listing2]

        elif conflict_type == "community_name_variant":
            # Same property, different community name formats
            platforms = random.sample(PLATFORMS, 2)
            base_name = random.choice(COMMUNITY_NAMES)

            listing1 = self._create_conflict_listing(
                platform=platforms[0],
                district=district,
                address=base_address,
                community=base_name,
                area=base_area,
                price=base_price,
                floor=base_floor,
                total_floors=base_total,
                rooms=base_rooms,
                age=base_age,
            )

            listing2 = self._create_conflict_listing(
                platform=platforms[1],
                district=district,
                address=base_address,
                community=f"{base_name}社區",  # Add suffix
                area=base_area,
                price=base_price,
                floor=base_floor,
                total_floors=base_total,
                rooms=base_rooms,
                age=base_age,
            )

            listing1.subcategory = "community_variant_a"
            listing2.subcategory = "community_variant_b"
            listing1.notes = [f"Community name: {base_name}"]
            listing2.notes = [f"Community name variant: {base_name}社區"]

            return [listing1, listing2]

        elif conflict_type == "address_format_diff":
            # Same property, different address formats
            platforms = random.sample(PLATFORMS, 2)

            # Create variant address (simplified)
            variant_address = base_address.replace("桃園市", "").strip()

            listing1 = self._create_conflict_listing(
                platform=platforms[0],
                district=district,
                address=base_address,
                community=base_community,
                area=base_area,
                price=base_price,
                floor=base_floor,
                total_floors=base_total,
                rooms=base_rooms,
                age=base_age,
            )

            listing2 = self._create_conflict_listing(
                platform=platforms[1],
                district=district,
                address=variant_address,
                community=base_community,
                area=base_area,
                price=base_price,
                floor=base_floor,
                total_floors=base_total,
                rooms=base_rooms,
                age=base_age,
            )

            listing1.subcategory = "address_format_a"
            listing2.subcategory = "address_format_b"
            listing1.notes = ["Full address format"]
            listing2.notes = ["Abbreviated address (no city prefix)"]

            return [listing1, listing2]

        elif conflict_type == "field_subset_diff":
            # Same property, one listing has more fields
            platforms = random.sample(PLATFORMS, 2)

            listing1 = self._create_conflict_listing(
                platform=platforms[0],
                district=district,
                address=base_address,
                community=base_community,
                area=base_area,
                price=base_price,
                floor=base_floor,
                total_floors=base_total,
                rooms=base_rooms,
                age=base_age,
            )

            # Create listing with fewer fields
            listing2_data = self._create_conflict_listing(
                platform=platforms[1],
                district=district,
                address=base_address,
                community=base_community,
                area=base_area,
                price=base_price,
                floor=base_floor,
                total_floors=base_total,
                rooms=base_rooms,
                age=base_age,
            )

            # Remove some optional fields
            listing2_data.data["building_age_years"] = None
            listing2_data.data["rooms"] = None
            listing2_data.data["halls"] = None
            listing2_data.data["bathrooms"] = None

            listing1.subcategory = "field_complete"
            listing2_data.subcategory = "field_partial"
            listing1.notes = ["Complete field set"]
            listing2_data.notes = ["Partial fields - missing age, rooms, halls, bathrooms"]

            return [listing1, listing2_data]

        else:  # multi_platform_conflict
            # Same property on 3+ platforms with various conflicts
            platforms = random.sample(PLATFORMS, min(4, len(PLATFORMS)))
            listings = []

            for i, platform in enumerate(platforms):
                # Add increasing price variance
                price_factor = 1.0 + (i * 0.05)  # 0%, 5%, 10%, 15%

                # Vary community name slightly
                comm = base_community
                if i == 1 and comm:
                    comm = f"{comm}社區"
                elif i == 2 and comm:
                    comm = comm.replace("社區", "")

                listing = self._create_conflict_listing(
                    platform=platform,
                    district=district,
                    address=base_address,
                    community=comm,
                    area=base_area + (i * 0.3),  # Slight area variance
                    price=base_price * price_factor,
                    floor=base_floor,
                    total_floors=base_total,
                    rooms=base_rooms,
                    age=base_age,
                )

                listing.subcategory = f"multi_platform_{i+1}"
                listing.notes = [f"Multi-platform conflict set, entry {i+1} of {len(platforms)}"]
                listings.append(listing)

            return listings

    def _create_conflict_listing(
        self,
        platform: str,
        district: str,
        address: str,
        community: Optional[str],
        area: float,
        price: float,
        floor: int,
        total_floors: int,
        rooms: int,
        age: int,
    ) -> GeneratedListing:
        """Create a listing for conflict set."""
        district_info = TAOYUAN_DISTRICTS[district]

        data = {
            "source_platform": platform,
            "source_listing_id": _generate_listing_id(platform),
            "raw_address": address,
            "raw_community": community,
            "district": district,
            "lat": district_info["lat"] + random.uniform(-0.001, 0.001),
            "lon": district_info["lon"] + random.uniform(-0.001, 0.001),
            "asking_price_wan": round(price, 2),
            "building_area_ping": round(area, 2),
            "building_type": "電梯大樓",
            "floor": floor,
            "total_floors": total_floors,
            "rooms": rooms,
            "halls": 1,
            "bathrooms": max(1, rooms // 2),
            "building_age_years": age,
            "scraped_at": datetime.now().isoformat(),
            "listing_url": f"https://{platform}.com.tw/sale/{_generate_listing_id(platform)}",
            "photos_count": random.randint(5, 15),
            "agent_verified": True,
            "raw_data_json": json.dumps({"conflict_set": True}),
        }

        return GeneratedListing(
            data=data,
            category="conflict",
            subcategory="",
            notes=[]
        )


# =============================================================================
# Error-Prone Generator
# =============================================================================

class ErrorProneGenerator(BaseListingGenerator):
    """
    Generates invalid and malformed data.

    Creates listings with intentional errors for testing validation:
    - Null required fields
    - Invalid data types
    - Out-of-range values
    - Malformed Chinese text
    """

    def generate(self, count: int = 1) -> List[GeneratedListing]:
        """Generate error-prone listings."""
        listings = []

        error_types = [
            "null_required_price",
            "null_required_area",
            "negative_price",
            "zero_price",
            "negative_area",
            "floor_exceeds_total",
            "negative_age",
            "extreme_out_of_range",
            "invalid_coordinates",
            "malformed_address",
        ]

        for i in range(count):
            error_type = error_types[i % len(error_types)]
            listing = self._generate_error_listing(error_type)
            listings.append(listing)
            self.generated_count += 1

        return listings

    def _generate_error_listing(self, error_type: str) -> GeneratedListing:
        """Generate a specific error listing."""
        platform = random.choice(PLATFORMS)
        district = random.choice(list(TAOYUAN_DISTRICTS.keys()))
        base = self._base_listing(platform, district)

        # Start with valid data
        data = {
            **base,
            "asking_price_wan": 1500,
            "building_area_ping": 35,
            "building_type": "電梯大樓",
            "floor": 8,
            "total_floors": 15,
            "rooms": 3,
            "halls": 1,
            "bathrooms": 2,
            "building_age_years": 10,
            "raw_data_json": json.dumps({"error_type": error_type}),
        }

        # Apply error
        if error_type == "null_required_price":
            data["asking_price_wan"] = None
            notes = ["Required field asking_price_wan is null"]

        elif error_type == "null_required_area":
            data["building_area_ping"] = None
            notes = ["Required field building_area_ping is null"]

        elif error_type == "negative_price":
            data["asking_price_wan"] = -500
            notes = ["Negative price value"]

        elif error_type == "zero_price":
            data["asking_price_wan"] = 0
            notes = ["Zero price value"]

        elif error_type == "negative_area":
            data["building_area_ping"] = -20
            notes = ["Negative area value"]

        elif error_type == "floor_exceeds_total":
            data["floor"] = 20
            data["total_floors"] = 15
            notes = ["Floor (20) exceeds total_floors (15)"]

        elif error_type == "negative_age":
            data["building_age_years"] = -5
            notes = ["Negative building age"]

        elif error_type == "extreme_out_of_range":
            data["asking_price_wan"] = 999999  # Way above max
            data["building_area_ping"] = 9999  # Way above max
            notes = ["Extreme out-of-range values for price and area"]

        elif error_type == "invalid_coordinates":
            data["lat"] = 45.0  # Outside Taiwan
            data["lon"] = 150.0  # Outside Taiwan
            notes = ["Coordinates outside Taiwan bounds"]

        else:  # malformed_address
            data["raw_address"] = "???桃園市???區???路???號"
            notes = ["Malformed address with invalid characters"]

        return GeneratedListing(
            data=data,
            category="error",
            subcategory=error_type,
            notes=notes
        )


# =============================================================================
# Convenience Function
# =============================================================================

def generate_test_listings(
    normal: int = 100,
    edge_case: int = 20,
    conflict: int = 10,
    error: int = 20,
    seed: Optional[int] = None
) -> Dict[str, List[GeneratedListing]]:
    """
    Generate a comprehensive set of test listings.

    Args:
        normal: Number of normal listings
        edge_case: Number of edge case listings
        conflict: Number of conflict scenarios (each produces 2+ listings)
        error: Number of error-prone listings
        seed: Random seed for reproducibility

    Returns:
        Dictionary with listings grouped by category
    """
    if seed is not None:
        random.seed(seed)

    result = {
        "normal": [],
        "edge_case": [],
        "conflict": [],
        "error": [],
    }

    if normal > 0:
        gen = NormalListingGenerator(seed)
        result["normal"] = gen.generate(normal)

    if edge_case > 0:
        gen = EdgeCaseGenerator(seed)
        result["edge_case"] = gen.generate(edge_case)

    if conflict > 0:
        gen = ConflictScenarioGenerator(seed)
        result["conflict"] = gen.generate(conflict)

    if error > 0:
        gen = ErrorProneGenerator(seed)
        result["error"] = gen.generate(error)

    # Summary
    total = sum(len(v) for v in result.values())
    print(f"Generated {total} test listings:")
    for category, listings in result.items():
        print(f"  - {category}: {len(listings)}")

    return result
