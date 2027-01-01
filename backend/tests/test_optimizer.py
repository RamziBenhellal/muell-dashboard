import pytest

from app.optimizer import LocationNode, build_distance_matrix, optimize_routes


def sample_depots() -> list[LocationNode]:
    return [
        LocationNode("depot", 1, "Deponie Nord", 0.0, 10.0),
        LocationNode("depot", 2, "Deponie Süd", 0.0, 0.0),
        LocationNode("depot", 3, "Deponie Ost", 10.0, 5.0),
    ]


def test_distance_matrix_is_symmetric():
    nodes = sample_depots()
    matrix = build_distance_matrix(nodes)

    assert len(matrix) == 3
    for i in range(3):
        assert matrix[i][i] == 0.0
        for j in range(3):
            assert matrix[i][j] == matrix[j][i]


def test_tabu_search_reduces_crossed_route_distance():
    depots = sample_depots()
    # Bewusst stark verkreuzte Reihenfolge
    bins = [
        LocationNode("bin", 1, "BIN-001", 10.0, 10.0, 100.0),
        LocationNode("bin", 2, "BIN-002", 1.0, 1.0, 100.0),
        LocationNode("bin", 3, "BIN-003", 9.0, 9.0, 100.0),
        LocationNode("bin", 4, "BIN-004", 2.0, 2.0, 100.0),
        LocationNode("bin", 5, "BIN-005", 8.0, 8.0, 100.0),
        LocationNode("bin", 6, "BIN-006", 3.0, 3.0, 100.0),
    ]

    result = optimize_routes(
        depots=depots,
        bins=bins,
        start_depot_index=0,
        truck_capacity_kg=5000.0,
        max_iterations=50,
        tabu_tenure=7,
    )

    assert result.optimized_distance_km < result.initial_distance_km
    collected = [step for step in result.route if step["action"] == "collect"]
    assert len(collected) == len(bins)


def test_capacity_limit_triggers_depot_unload_stop():
    depots = sample_depots()
    bins = [
        LocationNode("bin", 1, "BIN-001", 9.0, 5.0, 300.0),
        LocationNode("bin", 2, "BIN-002", 9.5, 5.0, 300.0),
        LocationNode("bin", 3, "BIN-003", 10.0, 5.5, 300.0),
    ]

    result = optimize_routes(
        depots=depots,
        bins=bins,
        start_depot_index=0,
        truck_capacity_kg=500.0,
        max_iterations=20,
        tabu_tenure=5,
    )

    unloads = [step for step in result.route if step["action"] == "unload"]
    assert result.depot_stops == 2
    assert len(unloads) == 2
    # Nahe bei (9.5, 5.0) liegt Deponie Ost (10.0, 5.0)
    assert unloads[0]["label"] == "Deponie Ost"


def test_bin_exceeding_capacity_raises_error():
    depots = sample_depots()
    bins = [LocationNode("bin", 1, "BIN-001", 5.0, 5.0, 800.0)]

    with pytest.raises(ValueError, match="übersteigt die LKW-Kapazität"):
        optimize_routes(
            depots=depots,
            bins=bins,
            start_depot_index=0,
            truck_capacity_kg=500.0,
        )
