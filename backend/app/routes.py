from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import Bin, Depot, OptimizationRun
from app.optimizer import LocationNode, build_distance_matrix, optimize_routes
from app.schemas import (
    BinOut,
    BinStatusUpdate,
    DepotOut,
    DistanceMatrixOut,
    OptimizationRunOut,
    OptimizeRequest,
)

router = APIRouter()
SessionDep = Annotated[Session, Depends(get_session)]


def _depot_to_node(depot: Depot) -> LocationNode:
    return LocationNode("depot", depot.id, depot.name, depot.x, depot.y)


def _bin_to_node(bin_item: Bin) -> LocationNode:
    return LocationNode(
        "bin", bin_item.id, bin_item.code, bin_item.x, bin_item.y, bin_item.fill_kg
    )


@router.get("/depots", response_model=list[DepotOut])
def list_depots(session: SessionDep):
    return session.scalars(select(Depot).order_by(Depot.id)).all()


@router.get("/bins", response_model=list[BinOut])
def list_bins(session: SessionDep):
    return session.scalars(select(Bin).order_by(Bin.id)).all()


@router.patch("/bins/{bin_id}/status", response_model=BinOut)
def update_bin_status(bin_id: int, data: BinStatusUpdate, session: SessionDep):
    bin_item = session.get(Bin, bin_id)
    if bin_item is None:
        raise HTTPException(status_code=404, detail="Standort nicht gefunden")
    bin_item.active = data.active
    session.commit()
    session.refresh(bin_item)
    return bin_item


@router.get("/distance-matrix", response_model=DistanceMatrixOut)
def get_distance_matrix(session: SessionDep):
    depots = session.scalars(select(Depot).order_by(Depot.id)).all()
    bins = session.scalars(select(Bin).order_by(Bin.id)).all()
    nodes = [_depot_to_node(d) for d in depots] + [_bin_to_node(b) for b in bins]
    return DistanceMatrixOut(
        labels=[node.label for node in nodes],
        matrix_km=build_distance_matrix(nodes),
    )


@router.post("/optimize", response_model=OptimizationRunOut, status_code=201)
def run_optimization(data: OptimizeRequest, session: SessionDep):
    depots = list(session.scalars(select(Depot).order_by(Depot.id)).all())
    start_index = next(
        (idx for idx, depot in enumerate(depots) if depot.id == data.depot_id),
        None,
    )
    if start_index is None:
        raise HTTPException(status_code=404, detail="Start-Deponie nicht gefunden")

    active_bins = list(
        session.scalars(select(Bin).where(Bin.active).order_by(Bin.id)).all()
    )
    if not active_bins:
        raise HTTPException(
            status_code=422, detail="Keine aktiven Mülltonnen-Standorte vorhanden"
        )

    try:
        result = optimize_routes(
            depots=[_depot_to_node(d) for d in depots],
            bins=[_bin_to_node(b) for b in active_bins],
            start_depot_index=start_index,
            truck_capacity_kg=data.truck_capacity_kg,
            max_iterations=data.max_iterations,
            tabu_tenure=data.tabu_tenure,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None

    run = OptimizationRun(
        depot_id=data.depot_id,
        truck_capacity_kg=data.truck_capacity_kg,
        max_iterations=data.max_iterations,
        tabu_tenure=data.tabu_tenure,
        initial_distance_km=result.initial_distance_km,
        optimized_distance_km=result.optimized_distance_km,
        route_json=result.route,
    )
    session.add(run)
    session.commit()
    session.refresh(run)
    return run


@router.get("/runs", response_model=list[OptimizationRunOut])
def list_runs(session: SessionDep):
    query = select(OptimizationRun).order_by(
        OptimizationRun.created_at.desc(), OptimizationRun.id.desc()
    )
    return session.scalars(query).all()
