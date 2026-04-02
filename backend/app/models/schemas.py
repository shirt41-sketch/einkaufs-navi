import enum
from datetime import date, datetime

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Boolean,
    func,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class RecommendationMode(str, enum.Enum):
    store_switch = "store_switch"
    in_store = "in_store"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)

    receipts = relationship("Receipt", back_populates="user", cascade="all, delete-orphan")
    cluster_stats = relationship("UserClusterStats", back_populates="user", cascade="all, delete-orphan")
    basket_models = relationship("BasketModel", back_populates="user", cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="user", cascade="all, delete-orphan")


class Store(Base):
    __tablename__ = "stores"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    chain = Column(String(50), nullable=False, index=True)
    address = Column(String(500), nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    receipts = relationship("Receipt", back_populates="store")
    offers = relationship("Offer", back_populates="store")
    day_simulations = relationship("DaySimulation", back_populates="store")

    __table_args__ = (
        Index("ix_stores_chain_name", "chain", "name"),
    )


class Receipt(Base):
    __tablename__ = "receipts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    store_id = Column(Integer, ForeignKey("stores.id", ondelete="SET NULL"), nullable=True, index=True)
    receipt_date = Column(DateTime, nullable=False, index=True)
    total_amount = Column(Float, nullable=True)
    currency = Column(String(3), default="EUR", nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    user = relationship("User", back_populates="receipts")
    store = relationship("Store", back_populates="receipts")
    images = relationship("ReceiptImage", back_populates="receipt", cascade="all, delete-orphan")
    lines = relationship("ReceiptLine", back_populates="receipt", cascade="all, delete-orphan")
    parsed_items = relationship("ParsedItem", back_populates="receipt", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_receipts_user_date", "user_id", "receipt_date"),
    )


class ReceiptImage(Base):
    __tablename__ = "receipt_images"

    id = Column(Integer, primary_key=True, index=True)
    receipt_id = Column(Integer, ForeignKey("receipts.id", ondelete="CASCADE"), nullable=False, index=True)
    file_path = Column(String(500), nullable=False)
    uploaded_at = Column(DateTime, server_default=func.now(), nullable=False)

    receipt = relationship("Receipt", back_populates="images")
    ocr_results = relationship("OCRRaw", back_populates="receipt_image", cascade="all, delete-orphan")


class OCRRaw(Base):
    __tablename__ = "ocr_raw"

    id = Column(Integer, primary_key=True, index=True)
    receipt_image_id = Column(Integer, ForeignKey("receipt_images.id", ondelete="CASCADE"), nullable=False, index=True)
    raw_text = Column(Text, nullable=False)
    ocr_engine = Column(String(50), default="tesseract", nullable=False)
    processing_time_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    receipt_image = relationship("ReceiptImage", back_populates="ocr_results")
    receipt_lines = relationship("ReceiptLine", back_populates="ocr_raw", cascade="all, delete-orphan")


class ReceiptLine(Base):
    __tablename__ = "receipt_lines"

    id = Column(Integer, primary_key=True, index=True)
    receipt_id = Column(Integer, ForeignKey("receipts.id", ondelete="CASCADE"), nullable=False, index=True)
    ocr_raw_id = Column(Integer, ForeignKey("ocr_raw.id", ondelete="SET NULL"), nullable=True, index=True)
    line_number = Column(Integer, nullable=False)
    raw_text = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    receipt = relationship("Receipt", back_populates="lines")
    ocr_raw = relationship("OCRRaw", back_populates="receipt_lines")
    parsed_item = relationship("ParsedItem", back_populates="receipt_line", uselist=False)

    __table_args__ = (
        Index("ix_receipt_lines_receipt_line", "receipt_id", "line_number"),
    )


class ParsedItem(Base):
    __tablename__ = "parsed_items"

    id = Column(Integer, primary_key=True, index=True)
    receipt_line_id = Column(Integer, ForeignKey("receipt_lines.id", ondelete="SET NULL"), nullable=True, index=True)
    receipt_id = Column(Integer, ForeignKey("receipts.id", ondelete="CASCADE"), nullable=False, index=True)
    product_label = Column(String(300), nullable=False)
    price = Column(Float, nullable=False)
    quantity = Column(Float, default=1.0, nullable=False)
    unit = Column(String(20), nullable=True)
    weight = Column(Float, nullable=True)
    confidence = Column(Float, nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    receipt_line = relationship("ReceiptLine", back_populates="parsed_item")
    receipt = relationship("Receipt", back_populates="parsed_items")

    __table_args__ = (
        Index("ix_parsed_items_receipt_confidence", "receipt_id", "confidence"),
    )


class ProductCluster(Base):
    __tablename__ = "product_clusters"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(100), nullable=False, index=True)
    name = Column(String(200), nullable=False, index=True)
    normalized_unit = Column(String(20), nullable=True)
    size_min = Column(Float, nullable=True)
    size_max = Column(Float, nullable=True)
    required_keywords = Column(JSON, nullable=True)
    optional_keywords = Column(JSON, nullable=True)
    excluded_keywords = Column(JSON, nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    rules = relationship("ClusterRule", back_populates="cluster", cascade="all, delete-orphan")
    offers = relationship("Offer", back_populates="cluster")
    user_stats = relationship("UserClusterStats", back_populates="cluster")
    basket_items = relationship("BasketItem", back_populates="cluster")
    recommendation_drivers = relationship("RecommendationDriver", back_populates="cluster")

    __table_args__ = (
        Index("ix_product_clusters_category_name", "category", "name"),
    )


class ClusterRule(Base):
    __tablename__ = "cluster_rules"

    id = Column(Integer, primary_key=True, index=True)
    cluster_id = Column(Integer, ForeignKey("product_clusters.id", ondelete="CASCADE"), nullable=False, index=True)
    rule_type = Column(String(50), nullable=False)
    rule_value = Column(String(500), nullable=False)
    priority = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    cluster = relationship("ProductCluster", back_populates="rules")


class Offer(Base):
    __tablename__ = "offers"

    id = Column(Integer, primary_key=True, index=True)
    store_id = Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True)
    cluster_id = Column(Integer, ForeignKey("product_clusters.id", ondelete="SET NULL"), nullable=True, index=True)
    product_name = Column(String(300), nullable=False)
    price = Column(Float, nullable=False)
    unit_price = Column(Float, nullable=True)
    unit = Column(String(20), nullable=True)
    valid_from = Column(DateTime, nullable=False)
    valid_to = Column(DateTime, nullable=False)
    source = Column(String(100), nullable=True)
    confidence = Column(Float, default=1.0, nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    store = relationship("Store", back_populates="offers")
    cluster = relationship("ProductCluster", back_populates="offers")

    __table_args__ = (
        Index("ix_offers_store_valid", "store_id", "valid_from", "valid_to"),
        Index("ix_offers_cluster_valid", "cluster_id", "valid_from", "valid_to"),
    )


class UserClusterStats(Base):
    __tablename__ = "user_cluster_stats"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    cluster_id = Column(Integer, ForeignKey("product_clusters.id", ondelete="CASCADE"), nullable=False)
    purchase_count = Column(Integer, default=0, nullable=False)
    total_spent = Column(Float, default=0.0, nullable=False)
    avg_price = Column(Float, default=0.0, nullable=False)
    last_purchase = Column(DateTime, nullable=True)
    first_purchase = Column(DateTime, nullable=True)
    monthly_demand = Column(Float, default=0.0, nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)

    user = relationship("User", back_populates="cluster_stats")
    cluster = relationship("ProductCluster", back_populates="user_stats")

    __table_args__ = (
        Index("ix_user_cluster_stats_user_cluster", "user_id", "cluster_id", unique=True),
    )


class BasketModel(Base):
    __tablename__ = "basket_models"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    generated_at = Column(DateTime, server_default=func.now(), nullable=False)
    total_baseline_cost = Column(Float, nullable=False)
    item_count = Column(Integer, nullable=False)
    coverage_ratio = Column(Float, nullable=False)

    user = relationship("User", back_populates="basket_models")
    items = relationship("BasketItem", back_populates="basket_model", cascade="all, delete-orphan")
    day_simulations = relationship("DaySimulation", back_populates="basket_model", cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="basket_model", cascade="all, delete-orphan")


class BasketItem(Base):
    __tablename__ = "basket_items"

    id = Column(Integer, primary_key=True, index=True)
    basket_model_id = Column(Integer, ForeignKey("basket_models.id", ondelete="CASCADE"), nullable=False, index=True)
    cluster_id = Column(Integer, ForeignKey("product_clusters.id", ondelete="CASCADE"), nullable=False, index=True)
    expected_units = Column(Float, nullable=False)
    baseline_price = Column(Float, nullable=False)
    weekly_demand = Column(Float, nullable=False)

    basket_model = relationship("BasketModel", back_populates="items")
    cluster = relationship("ProductCluster", back_populates="basket_items")

    __table_args__ = (
        Index("ix_basket_items_basket_cluster", "basket_model_id", "cluster_id"),
    )


class DaySimulation(Base):
    __tablename__ = "day_simulations"

    id = Column(Integer, primary_key=True, index=True)
    basket_model_id = Column(Integer, ForeignKey("basket_models.id", ondelete="CASCADE"), nullable=False, index=True)
    store_id = Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True)
    simulation_date = Column(DateTime, nullable=False)
    day_of_week = Column(Integer, nullable=False)
    total_cost = Column(Float, nullable=False)
    saving = Column(Float, nullable=False)
    coverage = Column(Float, nullable=False)
    confidence = Column(Float, nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    basket_model = relationship("BasketModel", back_populates="day_simulations")
    store = relationship("Store", back_populates="day_simulations")

    __table_args__ = (
        Index("ix_day_simulations_basket_store_date", "basket_model_id", "store_id", "simulation_date"),
    )


class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    basket_model_id = Column(Integer, ForeignKey("basket_models.id", ondelete="CASCADE"), nullable=False, index=True)
    mode = Column(Enum(RecommendationMode), nullable=False)
    best_store_id = Column(Integer, ForeignKey("stores.id", ondelete="SET NULL"), nullable=True)
    best_day = Column(String(20), nullable=True)
    estimated_cost = Column(Float, nullable=False)
    saving = Column(Float, nullable=False)
    coverage = Column(Float, nullable=False)
    confidence = Column(Float, nullable=False)
    is_valid = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)

    user = relationship("User", back_populates="recommendations")
    basket_model = relationship("BasketModel", back_populates="recommendations")
    best_store = relationship("Store", foreign_keys=[best_store_id])
    drivers = relationship("RecommendationDriver", back_populates="recommendation", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_recommendations_user_valid", "user_id", "is_valid"),
    )


class RecommendationDriver(Base):
    __tablename__ = "recommendation_drivers"

    id = Column(Integer, primary_key=True, index=True)
    recommendation_id = Column(Integer, ForeignKey("recommendations.id", ondelete="CASCADE"), nullable=False, index=True)
    cluster_id = Column(Integer, ForeignKey("product_clusters.id", ondelete="SET NULL"), nullable=True, index=True)
    cluster_name = Column(String(200), nullable=False)
    baseline_price = Column(Float, nullable=False)
    offer_price = Column(Float, nullable=False)
    saving = Column(Float, nullable=False)
    store_name = Column(String(200), nullable=False)

    recommendation = relationship("Recommendation", back_populates="drivers")
    cluster = relationship("ProductCluster", back_populates="recommendation_drivers")
