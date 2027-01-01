import random

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_engine
from app.models import Bin, Depot

DISTRICTS = [
    ("Altstadt", 10.0, 10.0),
    ("Nordstadt", 10.0, 15.5),
    ("Oststadt", 15.5, 9.5),
    ("Südstadt", 8.0, 4.5),
    ("Weststadt", 4.5, 11.5),
]


def seed(session: Session) -> None:
    # Nur in leere Tabellen schreiben, damit nichts doppelt entsteht.
    if session.scalar(select(Depot).limit(1)) is None:
        session.add_all(
            [
                Depot(name="Deponie Nord", x=10.0, y=18.5),
                Depot(name="Deponie Südwest", x=2.5, y=3.0),
                Depot(name="Deponie Ost", x=18.0, y=6.0),
            ]
        )

    if session.scalar(select(Bin).limit(1)) is None:
        rng = random.Random(42)
        bins: list[Bin] = []
        for idx in range(1, 101):
            district, center_x, center_y = DISTRICTS[(idx - 1) % len(DISTRICTS)]
            x = round(min(19.5, max(0.5, rng.gauss(center_x, 2.3))), 2)
            y = round(min(19.5, max(0.5, rng.gauss(center_y, 2.3))), 2)
            fill_kg = round(rng.uniform(80.0, 280.0), 1)
            bins.append(
                Bin(
                    code=f"BIN-{idx:03d}",
                    district=district,
                    x=x,
                    y=y,
                    fill_kg=fill_kg,
                    active=True,
                )
            )
        session.add_all(bins)

    session.commit()


if __name__ == "__main__":
    with Session(get_engine()) as session:
        seed(session)
    print("Beispieldaten vorhanden: 3 Deponien und 100 Standorte.")
