import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.models.schemas import (
    BasketItem,
    BasketModel,
    DaySimulation,
    Offer,
    UserClusterStats,
)
from app.services.basket_service import BasketService
from app.services.simulation_service import SimulationService
from app.services.analytics_service import AnalyticsService
from app.services.offer_service import OfferService


def _seed_stats(db_session):
    clusters_to_seed = [
        (1, 5, 4.75, 0.95, 5.0),
        (3, 4, 7.96, 1.99, 4.0),
        (19, 5, 6.55, 1.31, 5.0),
        (31, 3, 2.07, 0.69, 3.0),
        (6, 4, 2.72, 0.68, 4.0),
        (23, 3, 6.77, 2.26, 3.0),
    ]
    for cluster_id, count, total, avg, demand in clusters_to_seed:
        stat = UserClusterStats(
            user_id=1,
            cluster_id=cluster_id,
            purchase_count=count,
            total_spent=total,
            avg_price=avg,
            first_purchase=datetime(2026, 3, 1),
            last_purchase=datetime(2026, 3, 30),
            monthly_demand=demand,
        )
        db_session.add(stat)
    db_session.commit()


def _seed_offers(db_session):
    offers = [
        Offer(store_id=1, cluster_id=1, product_name="H-Milch Lidl", price=0.89,
              valid_from=datetime(2026, 3, 30), valid_to=datetime(2026, 4, 10), confidence=0.9),
        Offer(store_id=1, cluster_id=3, product_name="Butter Lidl", price=1.79,
              valid_from=datetime(2026, 3, 30), valid_to=datetime(2026, 4, 10), confidence=0.9),
        Offer(store_id=1, cluster_id=19, product_name="Bananen Lidl", price=1.19,
              valid_from=datetime(2026, 3, 30), valid_to=datetime(2026, 4, 10), confidence=0.9),
        Offer(store_id=2, cluster_id=1, product_name="H-Milch Aldi", price=0.85,
              valid_from=datetime(2026, 3, 30), valid_to=datetime(2026, 4, 10), confidence=0.9),
    ]
    for o in offers:
        db_session.add(o)
    db_session.commit()


def test_simulation_with_offers(db_session):
    _seed_stats(db_session)
    _seed_offers(db_session)

    basket_service = BasketService()
    basket = basket_service.generate_basket(db_session, user_id=1)

    assert basket is not None
    assert basket.item_count > 0
    assert basket.total_baseline_cost > 0

    sim_service = SimulationService()
    simulations = sim_service.run_simulation(basket, db_session)

    assert len(simulations) > 0
    lidl_sims = [s for s in simulations if s.store_id == 1]
    assert len(lidl_sims) > 0
    assert any(s.saving > 0 for s in lidl_sims)


def test_simulation_no_offers(db_session):
    _seed_stats(db_session)

    basket_service = BasketService()
    basket = basket_service.generate_basket(db_session, user_id=1)

    sim_service = SimulationService()
    simulations = sim_service.run_simulation(basket, db_session)

    for s in simulations:
        assert s.saving == 0.0 or abs(s.saving) < 0.01


def test_decision_valid(db_session):
    _seed_stats(db_session)
    _seed_offers(db_session)

    basket_service = BasketService()
    basket = basket_service.generate_basket(db_session, user_id=1)

    sim_service = SimulationService()
    simulations = sim_service.run_simulation(basket, db_session)

    from app.services.decision_service import DecisionService
    decision_service = DecisionService()
    recs = decision_service.generate_recommendation(1, basket, simulations, db_session)
    db_session.commit()

    assert len(recs) > 0
    store_switch = [r for r in recs if r.mode.value == "store_switch"]
    assert len(store_switch) > 0
    assert store_switch[0].saving >= 0


def test_basket_coverage(db_session):
    _seed_stats(db_session)
    basket_service = BasketService()
    basket = basket_service.generate_basket(db_session, user_id=1)
    assert basket.coverage_ratio > 0
    assert basket.item_count >= 3
