"""Configuración de pytest con base de datos SQLite temporal aislada por cada prueba."""

from pathlib import Path
from typing import Iterator
from fastapi.testclient import TestClient
import pytest
from app.main import app
from app.repositories.database import inicializar_base_datos
from app.services.game_service import limpiar_fixture_pruebas


@pytest.fixture(autouse=True)
def db_temporal_aislada(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """Crea una base SQLite temporal limpia antes de cada test y limpia fixtures al finalizar."""
    ruta_db = tmp_path / "test_batalla_naval.db"
    monkeypatch.setenv("BATALLA_NAVAL_DB_PATH", str(ruta_db))
    limpiar_fixture_pruebas()
    inicializar_base_datos()
    yield ruta_db
    limpiar_fixture_pruebas()


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Cliente de pruebas FastAPI TestClient."""
    with TestClient(app) as c:
        yield c
