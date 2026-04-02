from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.schemas import BasketItem, BasketModel, UserClusterStats


class BasketService:
    """Service for generating and managing weekly shopping baskets."""

    WEEKS_PER_MONTH = 4.33
    MIN_MONTHLY_DEMAND = 0.5

    def generate_basket(self, db: Session, user_id: int) -> BasketModel:
        """Generate a weekly basket for a user from their UserClusterStats.

        Only clusters with monthly_demand >= 0.5 are included.
        weekly_demand = monthly_demand / 4.33
        baseline_price = avg_price from stats
        total_baseline_cost = SUM(expected_units * baseline_price)
        coverage_ratio = included_clusters / total_user_clusters
        """
        stats: List[UserClusterStats] = (
            db.query(UserClusterStats)
            .filter(UserClusterStats.user_id == user_id)
            .all()
        )

        total_clusters = len(stats)
        basket_items_data = self._build_basket_items(stats)
        matched_clusters = len(basket_items_data)
        coverage_ratio = (
            matched_clusters / total_clusters if total_clusters > 0 else 0.0
        )

        total_baseline_cost = sum(
            item["expected_units"] * item["baseline_price"]
            for item in basket_items_data
        )

        basket = BasketModel(
            user_id=user_id,
            total_baseline_cost=round(total_baseline_cost, 2),
            item_count=matched_clusters,
            coverage_ratio=round(coverage_ratio, 4),
        )
        db.add(basket)
        db.flush()  # get basket.id

        for item_data in basket_items_data:
            basket_item = BasketItem(
                basket_model_id=basket.id,
                cluster_id=item_data["cluster_id"],
                expected_units=round(item_data["expected_units"], 4),
                baseline_price=round(item_data["baseline_price"], 2),
                weekly_demand=round(item_data["weekly_demand"], 4),
            )
            db.add(basket_item)

        db.commit()
        db.refresh(basket)
        return basket

    def get_latest_basket(
        self, db: Session, user_id: int
    ) -> Optional[BasketModel]:
        """Return the most recently generated basket for a user."""
        return (
            db.query(BasketModel)
            .filter(BasketModel.user_id == user_id)
            .order_by(BasketModel.generated_at.desc())
            .first()
        )

    def _build_basket_items(
        self, stats: List[UserClusterStats]
    ) -> List[dict]:
        """Build basket item dicts from user cluster stats.

        Filters to clusters with monthly_demand >= MIN_MONTHLY_DEMAND.
        Computes weekly_demand and expected_units (same as weekly_demand,
        representing the expected number of units to buy per week).
        """
        items: List[dict] = []
        for stat in stats:
            if stat.monthly_demand < self.MIN_MONTHLY_DEMAND:
                continue
            weekly_demand = stat.monthly_demand / self.WEEKS_PER_MONTH
            items.append(
                {
                    "cluster_id": stat.cluster_id,
                    "expected_units": weekly_demand,
                    "baseline_price": stat.avg_price,
                    "weekly_demand": weekly_demand,
                }
            )
        return items
