# Geospatial Processing

Spatial queries, coordinate handling, and geocoding for property data.

## Coordinate Systems

### Taiwan Coordinates

```python
# Taiwan geographic bounds
TAIWAN_BOUNDS = {
    "min_lat": 21.5,   # Southernmost
    "max_lat": 25.5,   # Northernmost
    "min_lon": 119.5,  # Westernmost
    "max_lon": 122.5,  # Easternmost
}

# Major city centers
CITY_CENTERS = {
    "台北市": (25.0330, 121.5654),
    "新北市": (25.0169, 121.4628),
    "桃園市": (24.9936, 121.3010),
    "台中市": (24.1477, 120.6736),
    "台南市": (22.9998, 120.2270),
    "高雄市": (22.6273, 120.3014),
}


def validate_taiwan_coordinates(lat: float, lon: float) -> bool:
    """Validate coordinates are within Taiwan."""
    return (
        TAIWAN_BOUNDS["min_lat"] <= lat <= TAIWAN_BOUNDS["max_lat"]
        and TAIWAN_BOUNDS["min_lon"] <= lon <= TAIWAN_BOUNDS["max_lon"]
    )
```

## Distance Calculations

### Haversine Formula

```python
import math
from typing import Tuple

def haversine_distance(
    coord1: Tuple[float, float],
    coord2: Tuple[float, float],
) -> float:
    """
    Calculate distance between two coordinates in kilometers.

    Uses Haversine formula for great-circle distance.
    """
    lat1, lon1 = coord1
    lat2, lon2 = coord2

    R = 6371  # Earth's radius in km

    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2
    )
    c = 2 * math.asin(math.sqrt(a))

    return R * c


def haversine_meters(coord1: Tuple[float, float], coord2: Tuple[float, float]) -> float:
    """Distance in meters."""
    return haversine_distance(coord1, coord2) * 1000
```

### Vectorized Distance

```python
import numpy as np

def haversine_vectorized(
    lat1: np.ndarray,
    lon1: np.ndarray,
    lat2: float,
    lon2: float,
) -> np.ndarray:
    """
    Vectorized Haversine for calculating distance from many points to one point.

    Returns distances in meters.
    """
    R = 6371000  # meters

    lat1_rad = np.radians(lat1)
    lat2_rad = np.radians(lat2)
    delta_lat = np.radians(lat2 - lat1)
    delta_lon = np.radians(lon2 - lon1)

    a = (
        np.sin(delta_lat / 2) ** 2
        + np.cos(lat1_rad) * np.cos(lat2_rad) * np.sin(delta_lon / 2) ** 2
    )
    c = 2 * np.arcsin(np.sqrt(a))

    return R * c


# Usage
distances = haversine_vectorized(
    df["lat"].values,
    df["lon"].values,
    target_lat,
    target_lon,
)
df["distance_m"] = distances
```

## Bounding Box Queries

### Fast Pre-filtering

```python
def get_bounding_box(
    lat: float,
    lon: float,
    radius_km: float,
) -> Tuple[float, float, float, float]:
    """
    Get bounding box for radius query.

    Returns (min_lat, max_lat, min_lon, max_lon)
    """
    # Approximate degrees per km at this latitude
    lat_delta = radius_km / 111.0  # ~111 km per degree latitude
    lon_delta = radius_km / (111.0 * math.cos(math.radians(lat)))

    return (
        lat - lat_delta,
        lat + lat_delta,
        lon - lon_delta,
        lon + lon_delta,
    )


def query_within_radius(
    df: pd.DataFrame,
    target_lat: float,
    target_lon: float,
    radius_m: float,
) -> pd.DataFrame:
    """
    Query points within radius using bounding box pre-filter.

    Two-stage approach:
    1. Fast bounding box filter (eliminates most points)
    2. Precise Haversine filter (for remaining candidates)
    """
    radius_km = radius_m / 1000

    # Stage 1: Bounding box
    min_lat, max_lat, min_lon, max_lon = get_bounding_box(
        target_lat, target_lon, radius_km
    )

    candidates = df[
        (df["lat"] >= min_lat) & (df["lat"] <= max_lat)
        & (df["lon"] >= min_lon) & (df["lon"] <= max_lon)
    ]

    if len(candidates) == 0:
        return candidates

    # Stage 2: Precise distance
    distances = haversine_vectorized(
        candidates["lat"].values,
        candidates["lon"].values,
        target_lat,
        target_lon,
    )

    mask = distances <= radius_m
    result = candidates[mask].copy()
    result["distance_m"] = distances[mask]

    return result.sort_values("distance_m")
```

## Spatial Indexing

### R-Tree Index

```python
from rtree import index

class SpatialIndex:
    """R-tree spatial index for fast radius queries."""

    def __init__(self):
        self.idx = index.Index()
        self.data = {}

    def insert(self, id: str, lat: float, lon: float, data: dict = None):
        """Insert point with optional data."""
        # rtree uses (minx, miny, maxx, maxy) format
        # For points: (lon, lat, lon, lat)
        self.idx.insert(hash(id), (lon, lat, lon, lat))
        self.data[id] = {"lat": lat, "lon": lon, "data": data}

    def insert_bulk(self, records: list[dict]):
        """Bulk insert from list of dicts."""
        for r in records:
            self.insert(r["id"], r["lat"], r["lon"], r)

    def query_radius(
        self,
        lat: float,
        lon: float,
        radius_m: float,
    ) -> list[dict]:
        """Query all points within radius."""
        radius_km = radius_m / 1000
        min_lat, max_lat, min_lon, max_lon = get_bounding_box(lat, lon, radius_km)

        # Query bounding box
        candidates = list(self.idx.intersection((min_lon, min_lat, max_lon, max_lat)))

        # Filter by exact distance
        results = []
        for candidate_hash in candidates:
            for id, record in self.data.items():
                if hash(id) == candidate_hash:
                    dist = haversine_meters((lat, lon), (record["lat"], record["lon"]))
                    if dist <= radius_m:
                        results.append({**record, "distance_m": dist})
                    break

        return sorted(results, key=lambda x: x["distance_m"])

    def query_nearest(self, lat: float, lon: float, n: int = 10) -> list[dict]:
        """Query n nearest neighbors."""
        candidates = list(self.idx.nearest((lon, lat, lon, lat), n))
        # ... similar filtering
```

### KD-Tree Alternative

```python
from scipy.spatial import KDTree
import numpy as np

class KDTreeIndex:
    """KD-tree for fast nearest neighbor queries."""

    def __init__(self, df: pd.DataFrame):
        self.df = df.reset_index(drop=True)
        coords = df[["lat", "lon"]].values
        # Convert to radians for haversine-like distance
        self.coords_rad = np.radians(coords)
        self.tree = KDTree(self.coords_rad)

    def query_radius(self, lat: float, lon: float, radius_m: float) -> pd.DataFrame:
        """Query within radius."""
        # Approximate radius in radians
        radius_rad = radius_m / 6371000

        point = np.radians([[lat, lon]])
        indices = self.tree.query_ball_point(point[0], radius_rad)

        return self.df.iloc[indices]

    def query_nearest(self, lat: float, lon: float, k: int = 10) -> pd.DataFrame:
        """Query k nearest neighbors."""
        point = np.radians([[lat, lon]])
        distances, indices = self.tree.query(point, k=k)

        result = self.df.iloc[indices[0]].copy()
        result["distance_rad"] = distances[0]
        result["distance_m"] = distances[0] * 6371000

        return result
```

## Geocoding

### Address to Coordinates

```python
import httpx
from functools import lru_cache

class TaiwanGeocoder:
    """Geocoder for Taiwan addresses."""

    def __init__(self):
        self.session = httpx.Client(timeout=10)
        self.base_url = "https://nominatim.openstreetmap.org/search"

    @lru_cache(maxsize=10000)
    def geocode(self, address: str) -> Tuple[float, float] | None:
        """
        Geocode Taiwan address to coordinates.

        Uses OpenStreetMap Nominatim (free, rate-limited).
        """
        params = {
            "q": address,
            "format": "json",
            "countrycodes": "tw",
            "limit": 1,
        }

        try:
            response = self.session.get(
                self.base_url,
                params=params,
                headers={"User-Agent": "PropertyRankingSystem/1.0"},
            )
            response.raise_for_status()

            results = response.json()
            if results:
                return float(results[0]["lat"]), float(results[0]["lon"])

        except Exception as e:
            print(f"Geocoding failed for {address}: {e}")

        return None

    def geocode_batch(
        self,
        addresses: list[str],
        delay: float = 1.0,
    ) -> dict[str, Tuple[float, float] | None]:
        """Batch geocode with rate limiting."""
        import time

        results = {}
        for addr in addresses:
            results[addr] = self.geocode(addr)
            time.sleep(delay)  # Respect rate limits

        return results
```

## Road Section Matching

```python
def extract_road_section(address: str) -> str | None:
    """
    Extract road section from Taiwan address.

    Examples:
    - "桃園市桃園區中正路100號" → "桃園區中正路"
    - "台北市大安區忠孝東路四段100號" → "大安區忠孝東路四段"
    """
    import re

    # Pattern: district + road name + optional section
    pattern = r"(.{2,3}區)([^0-9號樓]+)"
    match = re.search(pattern, address)

    if match:
        district = match.group(1)
        road = match.group(2).strip()
        return f"{district}{road}"

    return None


def group_by_road_section(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Group transactions by road section."""
    df = df.copy()
    df["road_section"] = df["address"].apply(extract_road_section)

    groups = {}
    for section, group in df.groupby("road_section"):
        if section and len(group) >= 5:  # Minimum sample size
            groups[section] = group

    return groups
```

## Community Detection

```python
def detect_communities(
    df: pd.DataFrame,
    distance_threshold: float = 50,  # meters
    min_buildings: int = 3,
) -> pd.DataFrame:
    """
    Detect building communities by spatial clustering.

    Buildings within distance_threshold are considered same community.
    """
    from sklearn.cluster import DBSCAN

    # Use coordinates
    coords = df[["lat", "lon"]].values

    # Convert threshold to approximate degrees
    eps = distance_threshold / 111000  # ~111km per degree

    clustering = DBSCAN(eps=eps, min_samples=min_buildings, metric="haversine")
    df = df.copy()
    df["community_id"] = clustering.fit_predict(np.radians(coords))

    # -1 means no community (isolated building)
    return df
```

## Related Topics

- `database-design.md` - Spatial indexing in SQLite
- `kernel-regression.md` - Radius-based predictions
