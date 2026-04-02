import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.matching_service import MatchingService


def test_match_vollmilch(db_session, matching_service):
    from app.models.schemas import ParsedItem, ProductCluster

    clusters = db_session.query(ProductCluster).all()
    assert len(clusters) == 50

    result = matching_service._find_best_cluster("Vollmilch 3,5% 1L", clusters)
    assert result is not None
    assert "milch" in result.name.lower() or "Vollmilch" in result.name


def test_match_butter(db_session, matching_service):
    from app.models.schemas import ProductCluster

    clusters = db_session.query(ProductCluster).all()
    result = matching_service._find_best_cluster("Deutsche Markenbutter 250g", clusters)
    assert result is not None
    assert "butter" in result.name.lower()


def test_no_match_random(db_session, matching_service):
    from app.models.schemas import ProductCluster

    clusters = db_session.query(ProductCluster).all()
    result = matching_service._find_best_cluster("XYZABC UNKNOWN PRODUCT", clusters)
    assert result is None


def test_exclusion_laktosefrei(db_session, matching_service):
    from app.models.schemas import ProductCluster

    clusters = db_session.query(ProductCluster).all()
    vollmilch_cluster = next(c for c in clusters if c.id == 2)
    score = matching_service._score("laktosefreie milch 1l", vollmilch_cluster)
    # Should score 0 or not match vollmilch cluster due to no exclusion for laktosefrei,
    # but it won't match due to excluded "haltbar" or "h-milch"
    # The key is it doesn't match vollmilch specifically
    result = matching_service._find_best_cluster("Laktosefreie Milch 1L", clusters)
    if result:
        assert result.id != 2 or result.id == 1  # should match h-milch or another, not vollmilch


def test_batch_matching(db_session, matching_service):
    from app.models.schemas import ProductCluster, ParsedItem

    clusters = db_session.query(ProductCluster).all()
    labels = [
        "Vollmilch 3,5% 1L",
        "Deutsche Markenbutter 250g",
        "Bananen 1kg",
        "Spaghetti 500g",
        "XYZABC",
    ]
    results = [matching_service._find_best_cluster(l, clusters) for l in labels]
    matched = sum(1 for r in results if r is not None)
    assert matched >= 3
