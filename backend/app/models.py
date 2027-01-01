from datetime import datetime

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Depot(Base):
    __tablename__ = "depots"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    x: Mapped[float] = mapped_column(Float)
    y: Mapped[float] = mapped_column(Float)


class Bin(Base):
    __tablename__ = "bins"
    __table_args__ = (CheckConstraint("fill_kg >= 0", name="ck_bin_fill_non_negative"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    district: Mapped[str] = mapped_column(String(50))
    x: Mapped[float] = mapped_column(Float)
    y: Mapped[float] = mapped_column(Float)
    fill_kg: Mapped[float] = mapped_column(Float)
    active: Mapped[bool] = mapped_column(default=True)


class OptimizationRun(Base):
    __tablename__ = "optimization_runs"
    __table_args__ = (
        CheckConstraint("truck_capacity_kg > 0", name="ck_run_capacity_positive"),
        CheckConstraint("max_iterations > 0", name="ck_run_iterations_positive"),
        CheckConstraint("tabu_tenure > 0", name="ck_run_tabu_tenure_positive"),
        CheckConstraint("initial_distance_km >= 0", name="ck_run_initial_dist"),
        CheckConstraint("optimized_distance_km >= 0", name="ck_run_optimized_dist"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    depot_id: Mapped[int] = mapped_column(ForeignKey("depots.id"))
    truck_capacity_kg: Mapped[float] = mapped_column(Float)
    max_iterations: Mapped[int]
    tabu_tenure: Mapped[int]
    initial_distance_km: Mapped[float] = mapped_column(Float)
    optimized_distance_km: Mapped[float] = mapped_column(Float)
    route_json: Mapped[list] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
