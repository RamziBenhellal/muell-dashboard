import os
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session


class Base(DeclarativeBase):
    pass


def database_url() -> str:
    url = os.environ["DATABASE_URL"]
    # Neon liefert "postgresql://", SQLAlchemy braucht den Treiber im Namen.
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url.removeprefix(prefix)
    return url


@lru_cache
def get_engine():
    # Erst beim Aufruf lesen: So startet die App auch ohne Datenbank.
    return create_engine(database_url(), pool_pre_ping=True)


def get_session():
    with Session(get_engine()) as session:
        yield session
