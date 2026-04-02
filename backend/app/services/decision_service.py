from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.models.schemas import (
    BasketModel,
    DaySimulation,
    Recommendation,
    RecommendationDriver,
    RecommendationMode,
    Store,
)


class DecisionService:
    """Generate shopping recommendations from simulation results."""

    def generate_recommendation(
        self, user_id: int, basket: BasketModel, simulations: list[DaySimulation], db: Session
    ) -> list[Recommendation]:
        """Create store_switch and in_store recommendations."""
        # Invalidate previous recommendations
        (
            db.query(Recommendation)
            .filter(Recommendation.user_id == user_id, Recommendation.is_valid == True)
            .update({"is_valid": False})
        )
        db.flush()

        recommendations: list[Recommendation] = []

        # --- Mode 1: store_switch (best single store + day) ---
        best_sim = self._find_best_simulation(simulations)
        if best_sim:
            store = db.query(Store).filter(Store.id == best_sim.store_id).first()
            days = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
            day_name = days[best_sim.day_of_week] if 0 <= best_sim.day_of_week <= 6 else "Unbekannt"

            rec = Recommendation(
                user_id=user_id,
                basket_model_id=basket.id,
                mode=RecommendationMode.store_switch,
                best_store_id=best_sim.store_id,
                best_day=day_name,
                estimated_cost=best_sim.total_cost,
                saving=best_sim.saving,
                coverage=best_sim.coverage,
                confidence=best_sim.confidence,
                is_valid=True,
            )
            db.add(rec)
            db.flush()

            # Add drivers
            self._add_drivers(rec, best_sim, basket, db)
            recommendations.append(rec)

        # --- Mode 2: in_store (cherry-pick best items across stores) ---
        in_store_rec = self._generate_in_store(user_id, basket, simulations, db)
        if in_store_rec:
            recommendations.append(in_store_rec)

        db.flush()
        return recommendations

    def _find_best_simulation(self, simulations: list[DaySimulation]) -> DaySimulation | None:
        if not simulations:
            return None
        return max(simulations, key=lambda s: s.saving)

    def _add_drivers(
        self,
        rec: Recommendation,
        sim: DaySimulation,
        basket: BasketModel,
        db: Session,
    ) -> None:
        from app.models.schemas import BasketItem, Offer

        basket_items = (
            db.query(BasketItem)
            .filter(BasketItem.basket_model_id == basket.id)
            .options(joinedload(BasketItem.cluster))
            .all()
        )
        store = db.query(Store).filter(Store.id == sim.store_id).first()
        store_name = store.name if store else "Unknown"

        for bi in basket_items:
            if not bi.cluster:
                continue
            offer = (
                db.query(Offer)
                .filter(
                    Offer.store_id == sim.store_id,
                    Offer.cluster_id == bi.cluster_id,
                    Offer.valid_from <= sim.simulation_date,
                    Offer.valid_to >= sim.simulation_date,
                )
                .order_by(Offer.price.asc())
                .first()
            )
            if offer and offer.price < bi.baseline_price:
                driver = RecommendationDriver(
                    recommendation_id=rec.id,
                    cluster_id=bi.cluster_id,
                    cluster_name=bi.cluster.name,
                    baseline_price=bi.baseline_price,
                    offer_price=offer.price,
                    saving=round(bi.baseline_price - offer.price, 2),
                    store_name=store_name,
                )
                db.add(driver)

    def _generate_in_store(
        self,
        user_id: int,
        basket: BasketModel,
        simulations: list[DaySimulation],
        db: Session,
    ) -> Recommendation | None:
        """In-store mode: stay at your usual store, highlight substitutions."""
        if not simulations:
            return None

        # Pick the simulation with best coverage as in-store baseline
        best_coverage = max(simulations, key=lambda s: s.coverage)
        store = db.query(Store).filter(Store.id == best_coverage.store_id).first()

        rec = Recommendation(
            user_id=user_id,
            basket_model_id=basket.id,
            mode=RecommendationMode.in_store,
            best_store_id=best_coverage.store_id,
            best_day=None,
            estimated_cost=best_coverage.total_cost,
            saving=best_coverage.saving,
            coverage=best_coverage.coverage,
            confidence=best_coverage.confidence,
            is_valid=True,
        )
        db.add(rec)
        db.flush()

        self._add_drivers(rec, best_coverage, basket, db)
        return rec
