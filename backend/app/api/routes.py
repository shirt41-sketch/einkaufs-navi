import os
import uuid
from datetime import date, datetime

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models.pydantic_schemas import (
    DashboardResponse,
    OfferResponse,
    ParsedItemResponse,
    RecommendationDriverResponse,
    RecommendationResponse,
    ReceiptUploadResponse,
    UserStatsResponse,
    ClusterStatsEntry,
)
from app.models.schemas import (
    Offer,
    ParsedItem,
    Receipt,
    ReceiptImage,
    Store,
    User,
    UserClusterStats,
)
from app.services.analytics_service import AnalyticsService
from app.services.basket_service import BasketService
from app.services.decision_service import DecisionService
from app.services.matching_service import MatchingService
from app.services.ocr_service import OCRService
from app.services.offer_service import OfferService
from app.services.parser_service import ParserService
from app.services.simulation_service import SimulationService

router = APIRouter()

ocr_service = OCRService()
parser_service = ParserService()
matching_service = MatchingService()
offer_service = OfferService()
analytics_service = AnalyticsService()
basket_service = BasketService()
simulation_service = SimulationService()
decision_service = DecisionService()

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/receipts/upload", response_model=ReceiptUploadResponse)
async def upload_receipt(
    file: UploadFile = File(...),
    user_id: int = Query(default=1),
    store_id: int = Query(default=1),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    ext = os.path.splitext(file.filename or "img.jpg")[1]
    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)

    content = await file.read()
    with open(filepath, "wb") as f:
        f.write(content)

    receipt = Receipt(
        user_id=user_id,
        store_id=store_id,
        receipt_date=datetime.utcnow(),
        total_amount=0.0,
    )
    db.add(receipt)
    db.flush()

    receipt_image = ReceiptImage(receipt_id=receipt.id, file_path=filepath)
    db.add(receipt_image)
    db.flush()

    ocr_raw = ocr_service.run_ocr(filepath, receipt_image, db)
    parsed_items = parser_service.parse(ocr_raw, receipt, db)
    matching_service.match_items(parsed_items, db)

    total = sum(item.price * item.quantity for item in parsed_items)
    receipt.total_amount = round(total, 2)

    db.commit()

    analytics_service.refresh_user_stats(db, user_id)

    return ReceiptUploadResponse(
        id=receipt.id, status="processed", items_count=len(parsed_items)
    )


@router.get("/users/{user_id}/stats", response_model=UserStatsResponse)
def get_user_stats(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    total_receipts = db.query(Receipt).filter(Receipt.user_id == user_id).count()
    total_items = (
        db.query(ParsedItem)
        .join(Receipt)
        .filter(Receipt.user_id == user_id)
        .count()
    )
    total_spent_row = (
        db.query(Receipt.total_amount)
        .filter(Receipt.user_id == user_id)
        .all()
    )
    total_spent = sum(r[0] or 0 for r in total_spent_row)

    top_stats = analytics_service.get_top_clusters(db, user_id, limit=5)
    top_clusters = []
    for s in top_stats:
        cluster = s.cluster
        top_clusters.append(
            ClusterStatsEntry(
                cluster_name=cluster.name if cluster else f"Cluster {s.cluster_id}",
                purchase_count=s.purchase_count,
                total_spent=s.total_spent,
                avg_price=s.avg_price,
            )
        )

    weeks_active = max(1, total_receipts / 1.5)
    avg_weekly = round(total_spent / weeks_active, 2) if total_spent else 0.0

    return UserStatsResponse(
        total_receipts=total_receipts,
        total_items=total_items,
        total_spent=round(total_spent, 2),
        top_clusters=top_clusters,
        avg_weekly_spend=avg_weekly,
    )


@router.get("/offers", response_model=list[OfferResponse])
def get_offers(
    store_id: int = Query(default=None),
    target_date: str = Query(default=None),
    db: Session = Depends(get_db),
):
    d = date.today()
    if target_date:
        try:
            d = date.fromisoformat(target_date)
        except ValueError:
            pass

    if store_id:
        offers = offer_service.get_store_offers(db, store_id, d)
    else:
        offers = offer_service.get_active_offers(db, d)

    result = []
    for o in offers:
        store = o.store
        cluster = o.cluster
        result.append(
            OfferResponse(
                store=store.name if store else "Unknown",
                product_name=o.product_name,
                price=o.price,
                unit_price=o.unit_price,
                valid_from=o.valid_from,
                valid_to=o.valid_to,
                cluster_name=cluster.name if cluster else None,
            )
        )
    return result


@router.post("/offers/import")
def import_offers(offers: list[dict], db: Session = Depends(get_db)):
    parsed = []
    for o in offers:
        vf = o.get("valid_from")
        vt = o.get("valid_to")
        if isinstance(vf, str):
            o["valid_from"] = datetime.fromisoformat(vf)
        if isinstance(vt, str):
            o["valid_to"] = datetime.fromisoformat(vt)
        parsed.append(o)

    count = offer_service.bulk_import(db, parsed)
    return {"imported": count}


@router.get("/recommendations/{user_id}", response_model=list[RecommendationResponse])
def get_recommendation(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    stats = analytics_service.get_user_stats(db, user_id)
    if not stats:
        analytics_service.refresh_user_stats(db, user_id)
        stats = analytics_service.get_user_stats(db, user_id)

    basket = basket_service.get_latest_basket(db, user_id)
    if not basket:
        if not stats:
            return [
                RecommendationResponse(
                    mode="store_switch",
                    best_store=None,
                    best_day=None,
                    estimated_cost=0,
                    saving=0,
                    coverage=0,
                    confidence=0,
                    drivers=[],
                    message="Noch keine Daten vorhanden. Bitte lade zuerst Kassenbons hoch.",
                )
            ]
        basket = basket_service.generate_basket(db, user_id)

    simulations = simulation_service.run_simulation(basket, db)
    recommendations = decision_service.generate_recommendation(user_id, basket, simulations, db)
    db.commit()

    results = []
    for rec in recommendations:
        db.refresh(rec)
        store = rec.best_store
        drivers = []
        for d in rec.drivers:
            drivers.append(
                RecommendationDriverResponse(
                    cluster_name=d.cluster_name,
                    baseline_price=d.baseline_price,
                    offer_price=d.offer_price,
                    saving=d.saving,
                    store_name=d.store_name,
                )
            )

        saving = rec.saving
        coverage = rec.coverage
        confidence = rec.confidence
        is_valid = (
            saving >= settings.MIN_SAVING_THRESHOLD
            and coverage >= settings.MIN_COVERAGE
            and len(drivers) >= settings.MIN_CLUSTERS
        )

        if rec.mode.value == "store_switch":
            if is_valid:
                day = rec.best_day or "diese Woche"
                store_name = store.name if store else "einem anderen Markt"
                message = (
                    f"{day} ist dein bester Einkaufstag bei {store_name}. "
                    f"Du sparst {saving:.2f} EUR. "
                    f"Abdeckung: {coverage*100:.0f}%. "
                    f"Vertrauen: {'Hoch' if confidence >= 0.8 else 'Mittel'}."
                )
            else:
                message = "Noch keine zuverlässige Empfehlung möglich. Mehr Kassenbons hochladen für bessere Ergebnisse."
        else:
            if drivers:
                message = (
                    f"Bleib in deinem Laden und tausche {len(drivers)} Produkte. "
                    f"Spare {saving:.2f} EUR ohne den Markt zu wechseln."
                )
            else:
                message = "Aktuell keine günstigeren Alternativen gefunden."

        results.append(
            RecommendationResponse(
                mode=rec.mode.value,
                best_store=store.name if store else None,
                best_day=rec.best_day,
                estimated_cost=round(rec.estimated_cost, 2),
                saving=round(saving, 2),
                coverage=round(coverage, 4),
                confidence=round(confidence, 4),
                drivers=drivers,
                message=message,
            )
        )

    return results


@router.get("/dashboard/{user_id}", response_model=DashboardResponse)
def get_dashboard(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user_stats = get_user_stats(user_id, db)
    active_offers = offer_service.get_active_offers(db)

    recent_parsed = (
        db.query(ParsedItem)
        .join(Receipt)
        .filter(Receipt.user_id == user_id)
        .order_by(ParsedItem.created_at.desc())
        .limit(10)
        .all()
    )
    recent_items = [
        ParsedItemResponse(
            product_label=p.product_label,
            price=p.price,
            quantity=p.quantity,
            unit=p.unit,
            confidence=p.confidence,
            cluster_name=None,
        )
        for p in recent_parsed
    ]

    recs = get_recommendation(user_id, db)
    rec = recs[0] if recs else None

    return DashboardResponse(
        user_stats=user_stats,
        active_offers_count=len(active_offers),
        recommendation=rec,
        recent_items=recent_items,
    )


@router.post("/users")
def create_user(data: dict, db: Session = Depends(get_db)):
    user = User(
        username=data.get("username", "user"),
        email=data.get("email", "user@example.com"),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"id": user.id, "username": user.username, "email": user.email}


@router.get("/stores")
def list_stores(db: Session = Depends(get_db)):
    stores = db.query(Store).all()
    return [{"id": s.id, "name": s.name, "chain": s.chain, "address": s.address} for s in stores]


@router.post("/stores")
def create_store(data: dict, db: Session = Depends(get_db)):
    store = Store(
        name=data.get("name", "Store"),
        chain=data.get("chain", "unknown"),
        address=data.get("address"),
    )
    db.add(store)
    db.commit()
    db.refresh(store)
    return {"id": store.id, "name": store.name, "chain": store.chain}
