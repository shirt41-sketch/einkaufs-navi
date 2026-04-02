from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field


class ReceiptUploadResponse(BaseModel):
    id: int
    status: str
    items_count: int

    model_config = {"from_attributes": True}


class ParsedItemResponse(BaseModel):
    product_label: str
    price: float
    quantity: float = 1.0
    unit: Optional[str] = None
    confidence: float
    cluster_name: Optional[str] = None

    model_config = {"from_attributes": True}


class ClusterStatsEntry(BaseModel):
    cluster_name: str
    purchase_count: int
    total_spent: float
    avg_price: float

    model_config = {"from_attributes": True}


class UserStatsResponse(BaseModel):
    total_receipts: int
    total_items: int
    total_spent: float
    top_clusters: list[ClusterStatsEntry]
    avg_weekly_spend: float

    model_config = {"from_attributes": True}


class OfferResponse(BaseModel):
    store: str
    product_name: str
    price: float
    unit_price: Optional[float] = None
    valid_from: datetime
    valid_to: datetime
    cluster_name: Optional[str] = None

    model_config = {"from_attributes": True}


class RecommendationDriverResponse(BaseModel):
    cluster_name: str
    baseline_price: float
    offer_price: float
    saving: float
    store_name: str

    model_config = {"from_attributes": True}


class RecommendationResponse(BaseModel):
    mode: str
    best_store: Optional[str] = None
    best_day: Optional[str] = None
    estimated_cost: float
    saving: float
    coverage: float
    confidence: float
    drivers: list[RecommendationDriverResponse]
    message: str

    model_config = {"from_attributes": True}


class DashboardResponse(BaseModel):
    user_stats: UserStatsResponse
    active_offers_count: int
    recommendation: Optional[RecommendationResponse] = None
    recent_items: list[ParsedItemResponse]

    model_config = {"from_attributes": True}
