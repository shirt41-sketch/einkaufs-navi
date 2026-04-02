from datetime import date, datetime
from typing import Dict, List, Optional

from sqlalchemy import and_
from sqlalchemy.orm import Session

from app.models.schemas import Offer, Store


class OfferService:
    """Service for managing grocery store offers."""

    def add_offer(
        self,
        db: Session,
        store_id: int,
        product_name: str,
        price: float,
        valid_from: date,
        valid_to: date,
        cluster_id: Optional[int] = None,
        unit_price: Optional[float] = None,
        unit: Optional[str] = None,
        source: Optional[str] = None,
        confidence: float = 1.0,
    ) -> Offer:
        """Add a single offer to the database."""
        offer = Offer(
            store_id=store_id,
            cluster_id=cluster_id,
            product_name=product_name,
            price=price,
            unit_price=unit_price,
            unit=unit,
            valid_from=datetime.combine(valid_from, datetime.min.time())
            if isinstance(valid_from, date) and not isinstance(valid_from, datetime)
            else valid_from,
            valid_to=datetime.combine(valid_to, datetime.max.time().replace(microsecond=0))
            if isinstance(valid_to, date) and not isinstance(valid_to, datetime)
            else valid_to,
            source=source,
            confidence=confidence,
        )
        db.add(offer)
        db.commit()
        db.refresh(offer)
        return offer

    def get_active_offers(
        self, db: Session, target_date: Optional[date] = None
    ) -> List[Offer]:
        """Get all offers valid on a given date."""
        if target_date is None:
            target_date = date.today()
        target_dt = datetime.combine(target_date, datetime.min.time())
        return (
            db.query(Offer)
            .filter(
                and_(
                    Offer.valid_from <= target_dt,
                    Offer.valid_to >= target_dt,
                )
            )
            .all()
        )

    def get_store_offers(
        self, db: Session, store_id: int, target_date: Optional[date] = None
    ) -> List[Offer]:
        """Get active offers for a specific store on a given date."""
        if target_date is None:
            target_date = date.today()
        target_dt = datetime.combine(target_date, datetime.min.time())
        return (
            db.query(Offer)
            .filter(
                and_(
                    Offer.store_id == store_id,
                    Offer.valid_from <= target_dt,
                    Offer.valid_to >= target_dt,
                )
            )
            .all()
        )

    def get_best_offers_by_cluster(
        self, db: Session, target_date: Optional[date] = None
    ) -> Dict[int, Offer]:
        """Get the best (cheapest) offer per cluster across all stores for a date."""
        active = self.get_active_offers(db, target_date)
        best: Dict[int, Offer] = {}
        for offer in active:
            if offer.cluster_id is None:
                continue
            cid = offer.cluster_id
            if cid not in best or offer.price < best[cid].price:
                best[cid] = offer
        return best

    def bulk_import(self, db: Session, offers: List[dict]) -> int:
        """Import multiple offers from a list of dicts. Returns count of imported offers."""
        count = 0
        for data in offers:
            valid_from = data.get("valid_from")
            valid_to = data.get("valid_to")
            if isinstance(valid_from, date) and not isinstance(valid_from, datetime):
                valid_from = datetime.combine(valid_from, datetime.min.time())
            if isinstance(valid_to, date) and not isinstance(valid_to, datetime):
                valid_to = datetime.combine(valid_to, datetime.max.time().replace(microsecond=0))

            offer = Offer(
                store_id=data["store_id"],
                cluster_id=data.get("cluster_id"),
                product_name=data["product_name"],
                price=data["price"],
                unit_price=data.get("unit_price"),
                unit=data.get("unit"),
                valid_from=valid_from,
                valid_to=valid_to,
                source=data.get("source"),
                confidence=data.get("confidence", 1.0),
            )
            db.add(offer)
            count += 1
        db.commit()
        return count

    def cleanup_expired(
        self, db: Session, before_date: Optional[date] = None
    ) -> int:
        """Delete offers that expired before the given date. Returns count of deleted offers."""
        if before_date is None:
            before_date = date.today()
        before_dt = datetime.combine(before_date, datetime.min.time())
        count = db.query(Offer).filter(Offer.valid_to < before_dt).delete()
        db.commit()
        return count
