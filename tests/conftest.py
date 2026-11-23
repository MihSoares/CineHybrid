import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Cliente com um banco SQLite novo (populado com os CSVs) por teste."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "teste.db"))
    with TestClient(app) as c:  # o 'with' dispara o lifespan (cria/popula o banco)
        yield c
