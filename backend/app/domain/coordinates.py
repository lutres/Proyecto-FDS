"""Funciones de conversión y validación de coordenadas del tablero 10x10."""

import re
from app.exceptions import AppError

PATRON_COORDENADA = re.compile(r"^[A-J](?:[1-9]|10)$")
COLUMNAS = "ABCDEFGHIJ"


def validar_formato_coordenada(coordenada: str) -> str:
    """Valida que la coordenada cumpla el formato canónico ^[A-J](?:[1-9]|10)$."""
    if not isinstance(coordenada, str) or not PATRON_COORDENADA.match(coordenada):
        raise AppError(
            status_code=422,
            codigo="COORDENADA_INVALIDA",
            mensaje=f"La coordenada '{coordenada}' no cumple el formato canónico A1..J10.",
        )
    return coordenada


def coord_a_indices(coordenada: str) -> tuple[int, int]:
    """Convierte una coordenada canónica (ej. 'D4' o 'J10') en (fila, columna) con índices 0..9."""
    validar_formato_coordenada(coordenada)
    col = COLUMNAS.index(coordenada[0])
    fila = int(coordenada[1:]) - 1
    return fila, col


def indices_a_coord(fila: int, col: int) -> str:
    """Convierte índices (fila 0..9, col 0..9) en coordenada canónica A1..J10."""
    if not (0 <= fila < 10 and 0 <= col < 10):
        raise ValueError(f"Índices fuera de rango 0..9: ({fila}, {col})")
    return f"{COLUMNAS[col]}{fila + 1}"


def obtener_vecindad_sonar(centro: str) -> list[str]:
    """
    Valida que el centro de sonar esté en B..I y filas 2..9 y devuelve las 9 coordenadas de la zona 3x3.
    Si el centro está en el borde, lanza 400 SONAR_FUERA_DE_ZONA.
    """
    fila, col = coord_a_indices(centro)
    if not (1 <= fila <= 8 and 1 <= col <= 8):
        raise AppError(
            status_code=400,
            codigo="SONAR_FUERA_DE_ZONA",
            mensaje=f"El centro de sonar '{centro}' debe estar entre columnas B..I y filas 2..9.",
        )
    casillas: list[str] = []
    for df in (-1, 0, 1):
        for dc in (-1, 0, 1):
            casillas.append(indices_a_coord(fila + df, col + dc))
    return casillas


def obtener_casillas_misil(inicio: str, orientacion: str) -> list[str]:
    """
    Construye las 3 casillas consecutivas de un misil lineal desde 'inicio'.
    HORIZONTAL avanza a la derecha (inicio columna A..H).
    VERTICAL avanza hacia abajo (inicio fila 1..8).
    Si sale del tablero, lanza 400 MISIL_FUERA_DE_TABLERO.
    """
    fila, col = coord_a_indices(inicio)
    if orientacion == "HORIZONTAL":
        if col > 7:
            raise AppError(
                status_code=400,
                codigo="MISIL_FUERA_DE_TABLERO",
                mensaje=f"El misil horizontal desde '{inicio}' sale del tablero (columna inicial debe ser A..H).",
            )
        return [indices_a_coord(fila, col + i) for i in range(3)]
    elif orientacion == "VERTICAL":
        if fila > 7:
            raise AppError(
                status_code=400,
                codigo="MISIL_FUERA_DE_TABLERO",
                mensaje=f"El misil vertical desde '{inicio}' sale del tablero (fila inicial debe ser 1..8).",
            )
        return [indices_a_coord(fila + i, col) for i in range(3)]
    else:
        raise AppError(
            status_code=422,
            codigo="ORIENTACION_INVALIDA",
            mensaje="La orientación del misil debe ser HORIZONTAL o VERTICAL.",
        )
