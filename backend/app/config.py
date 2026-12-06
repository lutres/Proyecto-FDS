"""Constantes y configuración centralizada del servidor Batalla Naval Táctica."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "batalla_naval.db"

VERSION_CONTRATO: int = 1
MODO_JUEGO: str = "TACTICO"
TAMANO_TABLERO: int = 10

PUNTOS_POR_TURNO: int = 2
COSTO_DISPARO: int = 1
COSTO_SONAR: int = 2
COSTO_MISIL: int = 2
COSTO_TERMINAR_TURNO: int = 0

SONARES_INICIALES: int = 2
MISILES_INICIALES: int = 1

VIGENCIA_SESION_SEGUNDOS: int = 43200  # 12 horas
MAX_INTENTOS_POR_BARCO: int = 100
MAX_REINICIOS_FLOTA: int = 100

DEFINICION_FLOTA: list[tuple[str, int]] = [
    ("PORTAAVIONES", 4),
    ("DESTRUCTOR", 3),
    ("SUBMARINO", 2),
    ("PATRULLERO", 2),
]
TOTAL_BARCOS: int = 4
TOTAL_SEGMENTOS: int = 11


def obtener_ruta_db() -> Path:
    """Devuelve la ruta de la base de datos SQLite desde variable de entorno o valor por defecto."""
    env_path = os.environ.get("BATALLA_NAVAL_DB_PATH")
    if env_path:
        return Path(env_path)
    return DEFAULT_DB_PATH
