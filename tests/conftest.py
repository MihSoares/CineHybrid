import shutil

import pytest
from fastapi.testclient import TestClient

from app import database
from app.main import app
from app.recommender import invalidar_cache


@pytest.fixture(scope="session")
def banco_modelo(tmp_path_factory):
    """Cria o banco com o MovieLens uma vez só (carregar 100 mil notas demora um pouco)."""
    import os
    caminho = tmp_path_factory.mktemp("db") / "modelo.db"
    os.environ["DB_PATH"] = str(caminho)
    database.iniciar()
    return caminho


@pytest.fixture()
def client(banco_modelo, tmp_path, monkeypatch):
    """Cada teste usa uma cópia do banco, assim um teste não atrapalha o outro."""
    copia = tmp_path / "teste.db"
    shutil.copy(banco_modelo, copia)
    monkeypatch.setenv("DB_PATH", str(copia))
    invalidar_cache()
    with TestClient(app) as c:
        yield c
