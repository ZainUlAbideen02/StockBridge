
from pydantic import BaseModel, Field


class PredictionRequest(BaseModel):
    recency_days: float = Field(ge=0)
    purchase_frequency: float = Field(ge=0)
    average_quantity: float = Field(gt=0)
    average_price: float = Field(gt=0)
    category_demand_velocity: float = Field(ge=0)
    product_popularity: float = Field(ge=0)
    is_simulated: bool = True


class PredictionResponse(BaseModel):
    prediction: int
    probability: float
    model_version: str
    is_simulated: bool
    source_metadata: dict | None = None
    training_metadata: dict | None = None


class MatchRequest(BaseModel):
    listing_id: str = Field(min_length=1)
    limit: int = Field(default=10, ge=1, le=50)
    is_simulated: bool = True


class MatchResult(BaseModel):
    shop_id: str
    shop_name: str
    listing_id: str
    score: float
    explanation: dict[str, float | str]


class MatchResponse(BaseModel):
    listing_id: str
    matches: list[MatchResult]
    is_simulated: bool


class MetricsResponse(BaseModel):
    model: dict | None
    inventory: dict
    offers: dict
    payments: dict
    deliveries: dict
    predictions: int
    matches: int
