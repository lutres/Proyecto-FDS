"""Pruebas de disponibilidad y salud del servidor (Sección 23)."""

from pathlib import Path
from fastapi.testclient import TestClient
import pytest
from app.main import app


def test_salud() -> None:
    """Primera prueba automatizada exigida por la sección 23 del enunciado."""
    r = TestClient(app).get("/api/v1/salud")
    assert r.status_code == 200
    assert r.json()["disponible"] is True
    assert r.json()["versionContrato"] == 1


def test_salud_persistencia_no_disponible(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Comprueba que si la base no está inicializada o no es accesible, responde 503 PERSISTENCIA_NO_DISPONIBLE."""
    ruta_no_inicializada = tmp_path / "sin_inicializar.db"
    monkeypatch.setenv("BATALLA_NAVAL_DB_PATH", str(ruta_no_inicializada))
    r = TestClient(app).get("/api/v1/salud")
    assert r.status_code == 503
    assert r.json()["codigo"] == "PERSISTENCIA_NO_DISPONIBLE"
