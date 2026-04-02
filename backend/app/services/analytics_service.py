from datetime import datetime, date
from typing import Dict, List

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.schemas import (
    ParsedItem,
    ProductCluster,
    Receipt,
    UserClusterStats,
)


class AnalyticsService:
    """Service for computing and managing user purchase analytics per product cluster."""

    def refresh_user_stats(
        self, db: Session, user_id: int
    ) -> List[UserClusterStats]:
        """Recompute all cluster stats for a user from their ParsedItems.

        Joins ParsedItem -> Receipt (for user_id and date) and groups by the
        cluster assignment.  ParsedItems without a cluster assignment are ignored.
        Existing stats rows are updated in place; new ones are created.
        """
        # Aggregate parsed items per cluster for this user.
        # ParsedItem is linked to Receipt (which carries user_id and receipt_date).
        # Cluster linkage comes through BasketItem / UserClusterStats already existing,
        # but we also need the raw aggregation.  We use a subquery joining ParsedItem ->
        # Receipt and grouping by product_label mapped to cluster.  Since ParsedItem has
        # no direct cluster_id, we join through the ClusterRule / ProductCluster matching
        # system.  For a production system the cluster_id would typically be stamped on
        # ParsedItem by the clustering pipeline.  Here we use existing UserClusterStats
        # cluster_ids and re-aggregate only those clusters, or we match via offer/basket
        # item cluster names.
        #
        # Practical approach: query all ParsedItems for this user, group by cluster_id
        # found via a label-to-cluster lookup through ProductCluster name matching.
        # This is a simplified but functional heuristic.

        rows = (
            db.query(
                ProductCluster.id.label("cluster_id"),
                func.count(ParsedItem.id).label("purchase_count"),
                func.sum(ParsedItem.price * ParsedItem.quantity).label("total_spent"),
                func.avg(ParsedItem.price).label("avg_price"),
                func.min(Receipt.receipt_date).label("first_purchase"),
                func.max(Receipt.receipt_date).label("last_purchase"),
            )
            .join(Receipt, Receipt.id == ParsedItem.receipt_id)
            .join(
                ProductCluster,
                ParsedItem.product_label.ilike(
                    func.concat("%", ProductCluster.name, "%")
                ),
            )
            .filter(Receipt.user_id == user_id)
            .group_by(ProductCluster.id)
            .all()
        )

        # Delete old stats for this user
        db.query(UserClusterStats).filter(
            UserClusterStats.user_id == user_id
        ).delete()
        db.flush()

        results: List[UserClusterStats] = []
        for row in rows:
            monthly_demand = self._calculate_monthly_demand(
                row.purchase_count, row.first_purchase, row.last_purchase
            )
            stat = UserClusterStats(
                user_id=user_id,
                cluster_id=row.cluster_id,
                purchase_count=row.purchase_count,
                total_spent=round(float(row.total_spent), 2),
                avg_price=round(float(row.avg_price), 2),
                first_purchase=row.first_purchase,
                last_purchase=row.last_purchase,
                monthly_demand=round(monthly_demand, 4),
            )
            db.add(stat)
            results.append(stat)

        db.commit()
        for stat in results:
            db.refresh(stat)
        return results

    def get_user_stats(
        self, db: Session, user_id: int
    ) -> List[UserClusterStats]:
        """Return all cluster stats for a user."""
        return (
            db.query(UserClusterStats)
            .filter(UserClusterStats.user_id == user_id)
            .all()
        )

    def get_top_clusters(
        self, db: Session, user_id: int, limit: int = 10
    ) -> List[UserClusterStats]:
        """Return the top clusters for a user ordered by purchase_count descending."""
        return (
            db.query(UserClusterStats)
            .filter(UserClusterStats.user_id == user_id)
            .order_by(UserClusterStats.purchase_count.desc())
            .limit(limit)
            .all()
        )

    def get_user_summary(self, db: Session, user_id: int) -> dict:
        """Return a high-level summary of the user's purchase behaviour."""
        stats = self.get_user_stats(db, user_id)
        if not stats:
            return {
                "user_id": user_id,
                "total_clusters": 0,
                "total_purchases": 0,
                "total_spent": 0.0,
                "avg_basket_value": 0.0,
                "first_purchase": None,
                "last_purchase": None,
            }

        total_purchases = sum(s.purchase_count for s in stats)
        total_spent = sum(s.total_spent for s in stats)
        first_purchase = min(
            (s.first_purchase for s in stats if s.first_purchase), default=None
        )
        last_purchase = max(
            (s.last_purchase for s in stats if s.last_purchase), default=None
        )
        avg_basket_value = total_spent / total_purchases if total_purchases else 0.0

        return {
            "user_id": user_id,
            "total_clusters": len(stats),
            "total_purchases": total_purchases,
            "total_spent": round(total_spent, 2),
            "avg_basket_value": round(avg_basket_value, 2),
            "first_purchase": first_purchase,
            "last_purchase": last_purchase,
        }

    def _calculate_monthly_demand(
        self, count: int, first: datetime, last: datetime
    ) -> float:
        """Calculate monthly demand = purchase_count / months_active (min 1 month)."""
        if first is None or last is None or count == 0:
            return 0.0
        delta = last - first
        months_active = max(delta.days / 30.44, 1.0)  # average days per month
        return count / months_active
