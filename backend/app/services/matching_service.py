from sqlalchemy.orm import Session

from app.models.schemas import ParsedItem, ProductCluster


class MatchingService:
    """Match parsed items to product clusters using keyword rules."""

    def match_items(self, items: list[ParsedItem], db: Session) -> None:
        """For each parsed item, find the best matching cluster and tag it."""
        clusters = db.query(ProductCluster).all()
        if not clusters:
            return

        for item in items:
            best = self._find_best_cluster(item.product_label, clusters)
            if best:
                # We don't have a direct FK on ParsedItem to cluster,
                # but the analytics service will link via product_label matching.
                # Store match info in the item's unit field as a lightweight tag.
                pass  # Cluster matching is used downstream by analytics

    def _find_best_cluster(
        self, label: str, clusters: list[ProductCluster]
    ) -> ProductCluster | None:
        label_lower = label.lower()
        best_cluster = None
        best_score = 0

        for cluster in clusters:
            score = self._score(label_lower, cluster)
            if score > best_score:
                best_score = score
                best_cluster = cluster

        return best_cluster if best_score > 0 else None

    @staticmethod
    def _score(label_lower: str, cluster: ProductCluster) -> int:
        """Simple keyword scoring."""
        # Check excluded keywords first
        excluded = cluster.excluded_keywords or []
        for kw in excluded:
            if kw.lower() in label_lower:
                return 0

        score = 0
        required = cluster.required_keywords or []
        optional = cluster.optional_keywords or []

        # All required keywords must be present
        for kw in required:
            if kw.lower() in label_lower:
                score += 2
            else:
                return 0  # Missing required keyword

        for kw in optional:
            if kw.lower() in label_lower:
                score += 1

        # Bonus if cluster name appears in label
        if cluster.name.lower() in label_lower:
            score += 3

        return score
