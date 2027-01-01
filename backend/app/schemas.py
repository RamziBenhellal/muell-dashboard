from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class DepotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    x: float
    y: float


class BinOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    district: str
    x: float
    y: float
    fill_kg: float
    active: bool


class BinStatusUpdate(BaseModel):
    active: bool


class DistanceMatrixOut(BaseModel):
    labels: list[str]
    matrix_km: list[list[float]]


class OptimizeRequest(BaseModel):
    depot_id: int = Field(gt=0, le=2_147_483_647)
    truck_capacity_kg: float = Field(default=5000.0, gt=0, le=50_000.0)
    max_iterations: int = Field(default=150, ge=1, le=500)
    tabu_tenure: int = Field(default=15, ge=1, le=100)


class RouteStopOut(BaseModel):
    type: Literal["depot", "bin"]
    id: int
    label: str
    x: float
    y: float
    action: Literal["start", "collect", "unload", "finish"]
    load_kg: float
    distance_from_prev_km: float


class OptimizationRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    depot_id: int
    truck_capacity_kg: float
    max_iterations: int
    tabu_tenure: int
    initial_distance_km: float
    optimized_distance_km: float
    route_json: list[RouteStopOut]
    created_at: datetime
