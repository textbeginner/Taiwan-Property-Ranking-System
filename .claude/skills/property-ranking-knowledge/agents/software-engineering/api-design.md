# API Design

RESTful API design with FastAPI and Pydantic for property prediction services.

## FastAPI Application Structure

```python
# src/api/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from .routers import listings, predictions, rankings
from .dependencies import get_db, get_model

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management."""
    # Startup
    await load_ml_models()
    await init_database_pool()
    yield
    # Shutdown
    await close_database_pool()


app = FastAPI(
    title="Taiwan Property Ranking API",
    description="Property price prediction and ranking service",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(listings.router, prefix="/api/v1/listings", tags=["Listings"])
app.include_router(predictions.router, prefix="/api/v1/predictions", tags=["Predictions"])
app.include_router(rankings.router, prefix="/api/v1/rankings", tags=["Rankings"])
```

## Pydantic Models

### Request Models
```python
# src/api/schemas/requests.py
from pydantic import BaseModel, Field, validator
from typing import Optional
from enum import Enum

class BuildingType(str, Enum):
    APARTMENT = "大樓"
    MANSION = "華廈"
    WALK_UP = "公寓"
    TOWNHOUSE = "透天"


class PredictionRequest(BaseModel):
    """Request for price prediction."""

    address: str = Field(..., description="Property address")
    area_ping: float = Field(..., gt=0, description="Area in ping")
    floor: int = Field(..., ge=1, description="Floor number")
    total_floors: int = Field(..., ge=1, description="Total floors")
    building_age: int = Field(..., ge=0, description="Building age in years")
    rooms: int = Field(..., ge=1, description="Number of rooms")
    building_type: BuildingType = Field(..., description="Building type")

    # Optional
    has_elevator: Optional[bool] = None
    has_parking: Optional[bool] = None
    parking_type: Optional[str] = None
    lat: Optional[float] = Field(None, ge=20, le=26, description="Latitude")
    lon: Optional[float] = Field(None, ge=118, le=123, description="Longitude")

    @validator("total_floors")
    def total_floors_gte_floor(cls, v, values):
        if "floor" in values and v < values["floor"]:
            raise ValueError("total_floors must be >= floor")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "address": "桃園市桃園區中正路100號",
                "area_ping": 30.5,
                "floor": 5,
                "total_floors": 12,
                "building_age": 15,
                "rooms": 3,
                "building_type": "大樓",
            }
        }


class RankingRequest(BaseModel):
    """Request for property ranking."""

    district: str = Field(..., description="District name")
    max_price: Optional[float] = Field(None, description="Max asking price (萬)")
    min_area: Optional[float] = Field(None, description="Min area (ping)")
    max_age: Optional[int] = Field(None, description="Max building age")
    limit: int = Field(default=20, ge=1, le=100, description="Results limit")
```

### Response Models
```python
# src/api/schemas/responses.py
from pydantic import BaseModel, Field
from typing import Optional, Dict
from datetime import datetime

class ConfidenceInterval(BaseModel):
    """Confidence interval."""
    lower: float
    upper: float
    level: float = Field(default=0.90, description="Confidence level")


class ScopePrediction(BaseModel):
    """Prediction for a single scope."""
    scope: str
    point_estimate: float
    ci: ConfidenceInterval
    n_eff: float
    quality_grade: str


class PredictionResponse(BaseModel):
    """Response for price prediction."""

    request_id: str
    timestamp: datetime
    address: str

    # Predictions by scope
    predictions: Dict[str, ScopePrediction]

    # Composite
    composite_prediction: float
    composite_ci: ConfidenceInterval
    consistency_score: float
    is_consistent: bool

    # Metadata
    processing_time_ms: float

    class Config:
        json_schema_extra = {
            "example": {
                "request_id": "pred-abc123",
                "timestamp": "2024-01-15T10:30:00Z",
                "address": "桃園市桃園區中正路100號",
                "predictions": {
                    "ML_ENSEMBLE": {
                        "scope": "ML_ENSEMBLE",
                        "point_estimate": 52.5,
                        "ci": {"lower": 48.0, "upper": 57.0, "level": 0.90},
                        "n_eff": 45.2,
                        "quality_grade": "A"
                    }
                },
                "composite_prediction": 53.2,
                "composite_ci": {"lower": 49.0, "upper": 57.5, "level": 0.90},
                "consistency_score": 0.92,
                "is_consistent": True,
                "processing_time_ms": 125.5
            }
        }


class RankedListing(BaseModel):
    """Single ranked listing."""
    rank: int
    listing_id: str
    address: str
    asking_price: float
    predicted_price: float
    diff_pct: float
    consistency_score: float
    is_consistent: bool
    quality_grade: str
    listing_age_days: int
    urgency: str


class RankingResponse(BaseModel):
    """Response for property ranking."""

    request_id: str
    timestamp: datetime
    total_listings: int
    ranked_listings: list[RankedListing]

    # Summary stats
    avg_diff_pct: float
    median_diff_pct: float
```

## Router Implementation

```python
# src/api/routers/predictions.py
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from ..schemas.requests import PredictionRequest
from ..schemas.responses import PredictionResponse
from ..dependencies import get_predictor
from ..services import PredictionService
import uuid
import time

router = APIRouter()


@router.post("/", response_model=PredictionResponse)
async def predict_price(
    request: PredictionRequest,
    predictor: PredictionService = Depends(get_predictor),
    background_tasks: BackgroundTasks = None,
):
    """
    Predict property price with confidence intervals.

    Returns predictions from multiple scopes (ML, community, radius, road)
    along with composite prediction and consistency metrics.
    """
    request_id = f"pred-{uuid.uuid4().hex[:8]}"
    start_time = time.time()

    try:
        result = await predictor.predict(request.dict())

        processing_time = (time.time() - start_time) * 1000

        # Log prediction in background
        if background_tasks:
            background_tasks.add_task(
                log_prediction,
                request_id=request_id,
                request=request.dict(),
                result=result,
            )

        return PredictionResponse(
            request_id=request_id,
            timestamp=datetime.now(),
            address=request.address,
            predictions=result["scope_predictions"],
            composite_prediction=result["composite"],
            composite_ci=result["composite_ci"],
            consistency_score=result["consistency"],
            is_consistent=result["is_consistent"],
            processing_time_ms=processing_time,
        )

    except InsufficientDataError as e:
        raise HTTPException(
            status_code=422,
            detail=f"Insufficient data for prediction: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Prediction failed: {str(e)}"
        )


@router.get("/scopes")
async def list_prediction_scopes():
    """List available prediction scopes."""
    return {
        "scopes": [
            {"id": "ML_ENSEMBLE", "description": "Machine learning ensemble model"},
            {"id": "COMMUNITY", "description": "Same community transactions"},
            {"id": "RADIUS_100M", "description": "Within 100m radius"},
            {"id": "RADIUS_300M", "description": "Within 300m radius"},
            {"id": "RADIUS_500M", "description": "Within 500m radius"},
            {"id": "ROAD_SECTION", "description": "Same road section"},
        ]
    }
```

## Dependency Injection

```python
# src/api/dependencies.py
from fastapi import Depends
from functools import lru_cache
from typing import Generator

from ..database import Database
from ..ml import StackingEnsemble, MultiScopeEstimator
from ..services import PredictionService, RankingService


@lru_cache()
def get_settings():
    """Get cached settings."""
    from ..config import Settings
    return Settings()


def get_db() -> Generator:
    """Database dependency."""
    db = Database()
    try:
        yield db
    finally:
        db.close()


@lru_cache()
def get_model():
    """Get cached ML model."""
    model = StackingEnsemble.load("models/ensemble.pkl")
    return model


def get_predictor(
    db = Depends(get_db),
    model = Depends(get_model),
    settings = Depends(get_settings),
) -> PredictionService:
    """Get prediction service with dependencies."""
    return PredictionService(db=db, model=model, settings=settings)


def get_ranker(
    db = Depends(get_db),
    predictor = Depends(get_predictor),
) -> RankingService:
    """Get ranking service with dependencies."""
    return RankingService(db=db, predictor=predictor)
```

## Error Handling

```python
# src/api/exceptions.py
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse

class APIError(Exception):
    """Base API error."""
    def __init__(self, message: str, code: str, status_code: int = 400):
        self.message = message
        self.code = code
        self.status_code = status_code


class ValidationError(APIError):
    def __init__(self, message: str):
        super().__init__(message, "VALIDATION_ERROR", 422)


class NotFoundError(APIError):
    def __init__(self, resource: str, id: str):
        super().__init__(f"{resource} not found: {id}", "NOT_FOUND", 404)


class InsufficientDataError(APIError):
    def __init__(self, scope: str, n: int, required: int):
        super().__init__(
            f"Insufficient data in {scope}: {n} samples (need {required})",
            "INSUFFICIENT_DATA",
            422
        )


# Exception handler
async def api_error_handler(request: Request, exc: APIError):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
            }
        }
    )


# Register in main.py
app.add_exception_handler(APIError, api_error_handler)
```

## Rate Limiting

```python
from fastapi import Request, HTTPException
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)


@router.post("/", response_model=PredictionResponse)
@limiter.limit("100/minute")  # 100 requests per minute per IP
async def predict_price(request: Request, ...):
    ...


# Register in main.py
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
```

## OpenAPI Documentation

```python
# Custom OpenAPI schema
from fastapi.openapi.utils import get_openapi

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title="Taiwan Property Ranking API",
        version="1.0.0",
        description="""
        ## Property Price Prediction and Ranking API

        ### Features
        - Multi-scope price prediction (ML, community, radius, road)
        - Confidence intervals with quality grades
        - Property ranking by investment opportunity
        - Historical transaction analysis

        ### Authentication
        API key required in `X-API-Key` header.
        """,
        routes=app.routes,
    )

    # Custom tags
    openapi_schema["tags"] = [
        {"name": "Predictions", "description": "Price prediction endpoints"},
        {"name": "Rankings", "description": "Property ranking endpoints"},
        {"name": "Listings", "description": "Listing management"},
    ]

    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi
```

## Testing API

```python
# tests/api/test_predictions.py
from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)


def test_predict_price():
    response = client.post(
        "/api/v1/predictions/",
        json={
            "address": "桃園市桃園區中正路100號",
            "area_ping": 30.5,
            "floor": 5,
            "total_floors": 12,
            "building_age": 15,
            "rooms": 3,
            "building_type": "大樓",
        }
    )

    assert response.status_code == 200
    data = response.json()
    assert "composite_prediction" in data
    assert data["is_consistent"] is True


def test_predict_invalid_floor():
    response = client.post(
        "/api/v1/predictions/",
        json={
            "address": "Test",
            "area_ping": 30,
            "floor": 15,  # Greater than total_floors
            "total_floors": 12,
            "building_age": 10,
            "rooms": 3,
            "building_type": "大樓",
        }
    )

    assert response.status_code == 422
```

## Related Topics

- `python-best-practices.md` - Pydantic models
- `testing-strategies.md` - API testing
