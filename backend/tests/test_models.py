import os

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_engine
from app.models import Bin, Depot, OptimizationRun

pytestmark = pytest.mark.skipif(
    "DATABASE_URL" not in os.environ, reason="keine Datenbank"
)


@pytest.fixture
def session():
    engine = get_engine()
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(
            bind=connection, join_transaction_mode="create_savepoint"
        ) as session:
            yield session
        # Alles zurückrollen: Die Tests hinterlassen keine Daten.
        transaction.rollback()
    engine.dispose()


@pytest.fixture
def depot(session):
    depot = Depot(name="Test-Deponie Models", x=10.0, y=20.0)
    session.add(depot)
    session.flush()
    return depot


def test_duplicate_bin_code_is_rejected(session):
    session.add(Bin(code="TEST-BIN-001", district="Mitte", x=1.0, y=2.0, fill_kg=120.0))
    session.flush()
    session.add(Bin(code="TEST-BIN-001", district="Nord", x=3.0, y=4.0, fill_kg=80.0))

    with pytest.raises(IntegrityError):
        session.flush()


def test_negative_fill_kg_is_rejected(session):
    session.add(Bin(code="TEST-BIN-002", district="Süd", x=5.0, y=6.0, fill_kg=-10.0))

    with pytest.raises(IntegrityError):
        session.flush()


def test_optimization_run_requires_valid_depot(session):
    run = OptimizationRun(
        depot_id=999999,
        truck_capacity_kg=5000.0,
        max_iterations=50,
        tabu_tenure=10,
        initial_distance_km=120.5,
        optimized_distance_km=85.2,
        route_json=[],
    )
    session.add(run)

    with pytest.raises(IntegrityError):
        session.flush()


def test_optimization_run_rejects_non_positive_capacity(session, depot):
    run = OptimizationRun(
        depot_id=depot.id,
        truck_capacity_kg=0.0,
        max_iterations=50,
        tabu_tenure=10,
        initial_distance_km=120.5,
        optimized_distance_km=85.2,
        route_json=[],
    )
    session.add(run)

    with pytest.raises(IntegrityError):
        session.flush()
