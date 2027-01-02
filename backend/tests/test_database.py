from app.database import database_url


def test_adds_driver_name(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@host/db?sslmode=require")

    assert database_url() == "postgresql+psycopg://u:p@host/db?sslmode=require"


def test_keeps_explicit_driver(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@host/db")

    assert database_url() == "postgresql+psycopg://u:p@host/db"
