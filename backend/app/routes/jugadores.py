"""Rutas de Jugadores: POST /jugadores, GET /jugadores/me y GET /jugadores/me/estadisticas (Sección 14, 15 y Anexo C)."""

from fastapi import APIRouter, Depends, status
from app.dependencies import obtener_jugador_actual
from app.schemas import (
    ErrorRespuesta,
    EstadisticasJugador,
    JugadorPublico,
    RegistroJugadorSolicitud,
)
from app.services.auth_service import (
    obtener_estadisticas_jugador,
    registrar_jugador,
)

router = APIRouter(prefix="/api/v1/jugadores", tags=["Jugadores"])


@router.post(
    "",
    response_model=JugadorPublico,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar cuenta de jugador",
    description=(
        "Registra públicamente una cuenta con nombre (1-80), alias único sin distinguir mayúsculas (3-20) "
        "y contraseña (8-64) almacenada con Argon2 mediante pwdlib. Nunca expone el hash ni la contraseña."
    ),
    responses={
        409: {"model": ErrorRespuesta, "description": "ALIAS_REPETIDO"},
        422: {"model": ErrorRespuesta, "description": "Esquema o longitudes inválidas"},
        503: {"model": ErrorRespuesta, "description": "PERSISTENCIA_NO_DISPONIBLE"},
    },
)
def crear_jugador(solicitud: RegistroJugadorSolicitud) -> JugadorPublico:
    return registrar_jugador(solicitud)


@router.get(
    "/me",
    response_model=JugadorPublico,
    summary="Consultar identidad de la sesión actual",
    description="Requiere Authorization: Bearer <token>. Devuelve jugadorId, nombre y alias de la sesión activa.",
    responses={
        401: {"model": ErrorRespuesta, "description": "NO_AUTENTICADO"},
    },
)
def consultar_mi_perfil(
    jugador_actual: JugadorPublico = Depends(obtener_jugador_actual),
) -> JugadorPublico:
    return jugador_actual


@router.get(
    "/me/estadisticas",
    response_model=EstadisticasJugador,
    summary="Consultar estadísticas personales",
    description=(
        "Requiere Authorization: Bearer <token>. Devuelve partidasFinalizadas, victorias, derrotas, "
        "impactos, casillasAtacadas y precisión calculada sobre los totales de partidas FINALIZADAS únicas."
    ),
    responses={
        401: {"model": ErrorRespuesta, "description": "NO_AUTENTICADO"},
    },
)
def consultar_mis_estadisticas(
    jugador_actual: JugadorPublico = Depends(obtener_jugador_actual),
) -> EstadisticasJugador:
    return obtener_estadisticas_jugador(jugador_actual.jugadorId)
