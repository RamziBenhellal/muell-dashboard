import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import get_engine, get_session
from app.main import app
from app.models import Bin, Depot

pytestmark = pytest.mark.skipif(
    "DATABASE_URL" not in os.environ, reason="keine Datenbank"
)


@pytest.fixture
def session():
    with get_engine().connect() as connection:
        transaction = connection.begin()
        with Session(
            bind=connection, join_transaction_mode="create_savepoint"
        ) as session:
            yield session
        transaction.rollback()


@pytest.fixture
def client(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def sample_data(session):
    depots = [
        Depot(name="Test Deponie Nord", x=10.0, y=18.0),
        Depot(name="Test Deponie Süd", x=2.0, y=2.0),
        Depot(name="Test Deponie Ost", x=18.0, y=6.0),
    ]
    bins = [
        Bin(code="T-001", district="Nord", x=17.0, y=17.0, fill_kg=200.0, active=True),
        Bin(code="T-002", district="Süd", x=3.0, y=3.0, fill_kg=250.0, active=True),
        Bin(code="T-003", district="Nord", x=16.0, y=16.0, fill_kg=150.0, active=True),
        Bin(code="T-004", district="Süd", x=4.0, y=4.0, fill_kg=300.0, active=True),
    ]
    session.add_all(depots + bins)
    session.commit()
    return depots, bins


def test_lists_depots_and_bins(client, sample_data):
    depots_resp = client.get("/depots")
    bins_resp = client.get("/bins")

    assert depots_resp.status_code == 200
    assert bins_resp.status_code == 200
    assert len(depots_resp.json()) >= 3
    assert len(bins_resp.json()) >= 4


def test_toggle_bin_status(client, sample_data):
    _, bins = sample_data
    target = bins[0]

    response = client.patch(f"/bins/{target.id}/status", json={"active": False})

    assert response.status_code == 200
    assert response.json()["active"] is False


def test_toggle_unknown_bin_returns_404(client):
    response = client.patch("/bins/999999/status", json={"active": False})

    assert response.status_code == 404


def test_distance_matrix_matches_node_count(client, sample_data):
    depots_count = len(client.get("/depots").json())
    bins_count = len(client.get("/bins").json())

    response = client.get("/distance-matrix")

    assert response.status_code == 200
    data = response.json()
    expected = depots_count + bins_count
    assert len(data["labels"]) == expected
    assert len(data["matrix_km"]) == expected
    assert len(data["matrix_km"][0]) == expected


def test_optimize_skips_blocked_bins_and_persists_run(client, sample_data):
    depots, bins = sample_data
    blocked_bin = bins[0]
    client.patch(f"/bins/{blocked_bin.id}/status", json={"active": False})

    response = client.post(
        "/optimize",
        json={
            "depot_id": depots[0].id,
            "truck_capacity_kg": 1000.0,
            "max_iterations": 30,
            "tabu_tenure": 5,
        },
    )

    assert response.status_code == 201
    run = response.json()
    collected_labels = [
        stop["label"] for stop in run["route_json"] if stop["action"] == "collect"
    ]
    assert blocked_bin.code not in collected_labels
    assert run["optimized_distance_km"] <= run["initial_distance_km"]

    runs_resp = client.get("/runs")
    assert runs_resp.status_code == 200
    assert any(item["id"] == run["id"] for item in runs_resp.json())


def test_optimize_returns_404_for_unknown_depot(client, sample_data):
    response = client.post("/optimize", json={"depot_id": 999999})

    assert response.status_code == 404


def test_optimize_returns_422_when_capacity_too_small(client, sample_data):
    depots, _ = sample_data
    response = client.post(
        "/optimize",
        json={"depot_id": depots[0].id, "truck_capacity_kg": 50.0},
    )

    assert response.status_code == 422
