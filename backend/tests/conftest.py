import json
import os
import sys

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.core.database import Base
from app.models.schemas import ProductCluster, Store, User


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    session.add(User(id=1, username="test", email="test@test.de"))
    for i, s in enumerate(
        [("Lidl", "lidl"), ("Aldi", "aldi"), ("Rewe", "rewe"), ("Edeka", "edeka"), ("Penny", "penny"), ("Netto", "netto")],
        start=1,
    ):
        session.add(Store(id=i, name=s[0], chain=s[1]))
    session.commit()

    clusters_path = os.path.join(os.path.dirname(__file__), "..", "data", "clusters.json")
    if os.path.exists(clusters_path):
        with open(clusters_path) as f:
            clusters = json.load(f)
        for c in clusters:
            session.add(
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
        session.commit()

    yield session
    session.close()


@pytest.fixture
def sample_clusters():
    clusters_path = os.path.join(os.path.dirname(__file__), "..", "data", "clusters.json")
    with open(clusters_path) as f:
        return json.load(f)


@pytest.fixture
def parser_service():
    from app.services.parser_service import ParserService
    return ParserService()


@pytest.fixture
def matching_service():
    from app.services.matching_service import MatchingService
    return MatchingService()
