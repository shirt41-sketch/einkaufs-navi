import json
import os
from datetime import datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.core.database import Base, SessionLocal, engine
from app.models.schemas import ProductCluster, Receipt, Store, User

app = FastAPI(title="Einkaufs-Navi", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "frontend", "dist")
if os.path.isdir(FRONTEND_DIR):
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")


DEFAULT_STORES = [
    {"name": "Lidl", "chain": "lidl"},
    {"name": "Aldi Süd", "chain": "aldi"},
    {"name": "Rewe", "chain": "rewe"},
    {"name": "Edeka", "chain": "edeka"},
    {"name": "Penny", "chain": "penny"},
    {"name": "Netto", "chain": "netto"},
]


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Store).count() == 0:
            for s in DEFAULT_STORES:
                db.add(Store(name=s["name"], chain=s["chain"]))
            db.commit()

        if db.query(User).count() == 0:
            db.add(User(username="demo", email="demo@einkaufs-navi.de"))
            db.commit()

        if db.query(ProductCluster).count() == 0:
            clusters_path = os.path.join(
                os.path.dirname(os.path.dirname(__file__)), "data", "clusters.json"
            )
            if os.path.exists(clusters_path):
                with open(clusters_path) as f:
                    clusters = json.load(f)
                for c in clusters:
                    db.add(
                        ProductCluster(
                            id=c["id"],
                            category=c["category"],
                            name=c["name"],
                            normalized_unit=c.get("normalized_unit"),
                            size_min=c.get("size_min"),
                            size_max=c.get("size_max"),
                            required_keywords=c.get("required_keywords"),
                            optional_keywords=c.get("optional_keywords"),
                            excluded_keywords=c.get("excluded_keywords"),
                        )
                    )
                db.commit()

        if db.query(Receipt).count() == 0:
            _seed_sample_data(db)
    finally:
        db.close()


def _seed_sample_data(db):
    from app.services.offer_service import OfferService
    from app.services.analytics_service import AnalyticsService

    data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")

    offers_path = os.path.join(data_dir, "sample_offers.json")
    if os.path.exists(offers_path):
        with open(offers_path) as f:
            offers_data = json.load(f)
        parsed = []
        for o in offers_data:
            vf = o.get("valid_from")
            vt = o.get("valid_to")
            if isinstance(vf, str):
                o["valid_from"] = datetime.fromisoformat(vf)
            if isinstance(vt, str):
                o["valid_to"] = datetime.fromisoformat(vt)
            parsed.append(o)
        OfferService().bulk_import(db, parsed)

    receipts_path = os.path.join(data_dir, "sample_receipts.json")
    if os.path.exists(receipts_path):
        with open(receipts_path) as f:
            receipts_data = json.load(f)

        from app.models.schemas import ParsedItem

        for r in receipts_data:
            receipt = Receipt(
                user_id=1,
                store_id=r["store_id"],
                receipt_date=datetime.fromisoformat(r["receipt_date"]),
                total_amount=r["total_amount"],
            )
            db.add(receipt)
            db.flush()

            for item in r.get("items", []):
                pi = ParsedItem(
                    receipt_id=receipt.id,
                    product_label=item["product_label"],
                    price=item["price"],
                    quantity=item.get("quantity", 1.0),
                    unit=item.get("unit"),
                    confidence=0.85,
                )
                db.add(pi)
        db.commit()

        AnalyticsService().refresh_user_stats(db, 1)
