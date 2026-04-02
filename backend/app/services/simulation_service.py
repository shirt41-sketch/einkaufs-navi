from datetime import datetime, timedelta

from sqlalchemy.orm import Session, joinedload

from app.models.schemas import (
    BasketItem,
    BasketModel,
    DaySimulation,
    Offer,
    Store,
)


class SimulationService:
    """Simulate shopping trips across stores and days."""

    def run_simulation(self, basket: BasketModel, db: Session) -> list[DaySimulation]:
        """Simulate costs for each store over the next 7 days."""
        existing = (
            db.query(DaySimulation)
            .filter(DaySimulation.basket_model_id == basket.id)
            .all()
        )
        if existing:
            return existing

        stores = db.query(Store).all()
        basket_items = (
            db.query(BasketItem)
            .filter(BasketItem.basket_model_id == basket.id)
            .options(joinedload(BasketItem.cluster))
            .all()
        )

        simulations: list[DaySimulation] = []
        today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

        for store in stores:
            for day_offset in range(7):
                sim_date = today + timedelta(days=day_offset)
                total_cost, covered, total_items = self._compute_day_cost(
                    basket_items, store.id, sim_date, db
                )
                baseline = basket.total_baseline_cost or 1.0
                saving = round(baseline - total_cost, 2)
                coverage = round(covered / max(total_items, 1), 2)

                sim = DaySimulation(
                    basket_model_id=basket.id,
                    store_id=store.id,
                    simulation_date=sim_date,
                    day_of_week=sim_date.weekday(),
                    total_cost=round(total_cost, 2),
                    saving=max(saving, 0.0),
                    coverage=coverage,
                    confidence=round(0.7 + coverage * 0.3, 2),
                )
                db.add(sim)
                simulations.append(sim)

        db.flush()
        return simulations

    def _compute_day_cost(
        self,
        basket_items: list[BasketItem],
        store_id: int,
        sim_date: datetime,
        db: Session,
    ) -> tuple[float, int, int]:
        """Compute total cost for a basket at a store on a given date."""
        total_cost = 0.0
        covered = 0
        total_items = len(basket_items)

        for bi in basket_items:
            offer = (
                db.query(Offer)
                .filter(
                    Offer.store_id == store_id,
                    Offer.cluster_id == bi.cluster_id,
                    Offer.valid_from <= sim_date,
                    Offer.valid_to >= sim_date,
                )
                .order_by(Offer.price.asc())
                .first()
            )
            if offer:
                total_cost += offer.price * bi.expected_units
                covered += 1
            else:
                total_cost += bi.baseline_price * bi.expected_units

        return total_cost, covered, total_items
