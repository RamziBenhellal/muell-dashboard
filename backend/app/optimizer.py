import math
from collections import deque
from dataclasses import dataclass

ROAD_DETOUR_FACTOR = 1.25


@dataclass(frozen=True)
class LocationNode:
    node_type: str
    id: int
    label: str
    x: float
    y: float
    fill_kg: float = 0.0


@dataclass(frozen=True)
class OptimizationResult:
    initial_distance_km: float
    optimized_distance_km: float
    depot_stops: int
    route: list[dict]


def build_distance_matrix(nodes: list[LocationNode]) -> list[list[float]]:
    """Erzeugt eine symmetrische Distanzmatrix (km) mit Straßen-Umwegfaktor."""
    size = len(nodes)
    matrix = [[0.0] * size for _ in range(size)]
    for i in range(size):
        for j in range(i + 1, size):
            euclid = math.hypot(nodes[i].x - nodes[j].x, nodes[i].y - nodes[j].y)
            dist = round(euclid * ROAD_DETOUR_FACTOR, 3)
            matrix[i][j] = dist
            matrix[j][i] = dist
    return matrix


def build_detailed_route(
    bin_order: list[int],
    depots: list[LocationNode],
    bins: list[LocationNode],
    start_depot_index: int,
    truck_capacity_kg: float,
    dist_matrix: list[list[float]],
) -> tuple[float, list[dict], int]:
    """Wandelt eine Standort-Reihenfolge in eine Tour inkl. Deponie-Zwischenstopps um."""
    num_depots = len(depots)
    start_depot = depots[start_depot_index]
    current_node = start_depot_index
    current_load = 0.0
    total_distance = 0.0
    unload_stops = 0

    route: list[dict] = [
        {
            "type": "depot",
            "id": start_depot.id,
            "label": start_depot.label,
            "x": start_depot.x,
            "y": start_depot.y,
            "action": "start",
            "load_kg": 0.0,
            "distance_from_prev_km": 0.0,
        }
    ]

    for bin_idx in bin_order:
        target_bin = bins[bin_idx]
        if target_bin.fill_kg > truck_capacity_kg:
            raise ValueError(
                f"Standort {target_bin.label} ({target_bin.fill_kg} kg) "
                f"übersteigt die LKW-Kapazität ({truck_capacity_kg} kg)."
            )

        bin_node = num_depots + bin_idx

        # Wenn der LKW voll ist, wähle die günstigste der 3 Deponien zum Abladen.
        if current_load + target_bin.fill_kg > truck_capacity_kg:
            best_depot_idx = min(
                range(num_depots),
                key=lambda d: dist_matrix[current_node][d] + dist_matrix[d][bin_node],
            )
            leg = dist_matrix[current_node][best_depot_idx]
            total_distance += leg
            depot = depots[best_depot_idx]
            route.append(
                {
                    "type": "depot",
                    "id": depot.id,
                    "label": depot.label,
                    "x": depot.x,
                    "y": depot.y,
                    "action": "unload",
                    "load_kg": 0.0,
                    "distance_from_prev_km": round(leg, 3),
                }
            )
            current_load = 0.0
            current_node = best_depot_idx
            unload_stops += 1

        leg = dist_matrix[current_node][bin_node]
        total_distance += leg
        current_load += target_bin.fill_kg
        route.append(
            {
                "type": "bin",
                "id": target_bin.id,
                "label": target_bin.label,
                "x": target_bin.x,
                "y": target_bin.y,
                "action": "collect",
                "load_kg": round(current_load, 2),
                "distance_from_prev_km": round(leg, 3),
            }
        )
        current_node = bin_node

    # Zum Abschluss zur nächstgelegenen Deponie fahren.
    end_depot_idx = min(
        range(num_depots), key=lambda d: dist_matrix[current_node][d]
    )
    leg = dist_matrix[current_node][end_depot_idx]
    total_distance += leg
    end_depot = depots[end_depot_idx]
    route.append(
        {
            "type": "depot",
            "id": end_depot.id,
            "label": end_depot.label,
            "x": end_depot.x,
            "y": end_depot.y,
            "action": "finish",
            "load_kg": 0.0,
            "distance_from_prev_km": round(leg, 3),
        }
    )

    return round(total_distance, 3), route, unload_stops


def _tour_cycle_cost(
    tour: list[int], start_depot_index: int, dist_matrix: list[list[float]]
) -> float:
    cost = dist_matrix[start_depot_index][tour[0]]
    for idx in range(len(tour) - 1):
        cost += dist_matrix[tour[idx]][tour[idx + 1]]
    cost += dist_matrix[tour[-1]][start_depot_index]
    return cost


def optimize_routes(
    depots: list[LocationNode],
    bins: list[LocationNode],
    start_depot_index: int,
    truck_capacity_kg: float,
    max_iterations: int = 150,
    tabu_tenure: int = 15,
) -> OptimizationResult:
    """Optimiert die Sammelreihenfolge mittels Tabu Search (2-Opt mit O(1)-Delta)."""
    if not depots:
        raise ValueError("Mindestens eine Deponie ist erforderlich.")
    if not bins:
        raise ValueError("Mindestens ein aktiver Standort ist erforderlich.")
    if truck_capacity_kg <= 0:
        raise ValueError("LKW-Kapazität muss größer als 0 sein.")

    all_nodes = depots + bins
    dist_matrix = build_distance_matrix(all_nodes)
    num_depots = len(depots)

    initial_order = list(range(len(bins)))
    initial_dist, initial_route, initial_unloads = build_detailed_route(
        initial_order,
        depots,
        bins,
        start_depot_index,
        truck_capacity_kg,
        dist_matrix,
    )

    tour = [num_depots + idx for idx in initial_order]
    current_cost = _tour_cycle_cost(tour, start_depot_index, dist_matrix)
    best_tour = tour.copy()
    best_cost = current_cost

    tabu_queue: deque[tuple[int, int]] = deque(maxlen=tabu_tenure)
    n = len(tour)

    if n >= 3:
        for _ in range(max_iterations):
            best_delta = math.inf
            best_move: tuple[int, int] | None = None
            best_attr: tuple[int, int] | None = None
            tabu_set = set(tabu_queue)

            for i in range(n - 1):
                prev_node = start_depot_index if i == 0 else tour[i - 1]
                node_i = tour[i]
                for j in range(i + 1, n):
                    if i == 0 and j == n - 1:
                        continue
                    node_j = tour[j]
                    next_node = start_depot_index if j == n - 1 else tour[j + 1]

                    # O(1)-Delta-Berechnung für den 2-Opt-Zug
                    delta = (
                        dist_matrix[prev_node][node_j]
                        + dist_matrix[node_i][next_node]
                    ) - (
                        dist_matrix[prev_node][node_i]
                        + dist_matrix[node_j][next_node]
                    )
                    attr = (node_i, node_j) if node_i < node_j else (node_j, node_i)
                    is_tabu = attr in tabu_set
                    aspiration = (current_cost + delta) < (best_cost - 1e-9)

                    if (not is_tabu or aspiration) and delta < best_delta:
                        best_delta = delta
                        best_move = (i, j)
                        best_attr = attr

            if best_move is None or best_attr is None:
                break

            i, j = best_move
            tour[i : j + 1] = reversed(tour[i : j + 1])
            current_cost += best_delta
            tabu_queue.append(best_attr)

            if current_cost < best_cost - 1e-9:
                best_cost = current_cost
                best_tour = tour.copy()

    best_order = [node - num_depots for node in best_tour]
    opt_dist, opt_route, opt_unloads = build_detailed_route(
        best_order,
        depots,
        bins,
        start_depot_index,
        truck_capacity_kg,
        dist_matrix,
    )

    if opt_dist > initial_dist:
        return OptimizationResult(
            initial_distance_km=initial_dist,
            optimized_distance_km=initial_dist,
            depot_stops=initial_unloads,
            route=initial_route,
        )

    return OptimizationResult(
        initial_distance_km=initial_dist,
        optimized_distance_km=opt_dist,
        depot_stops=opt_unloads,
        route=opt_route,
    )