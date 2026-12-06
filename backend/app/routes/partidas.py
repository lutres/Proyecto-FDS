"""Rutas de Partidas y Acciones (Sección 14, 16, 17, 18, 19 y 24)."""

from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from app.dependencies import obtener_jugador_actual
from app.schemas import (
    Accion,
    CrearPartidaSolicitud,
    ErrorRespuesta,
    HistorialRespuesta,
    JugadorPublico,
    ListaPartidasRespuesta,
    PartidaCreadaRespuesta,
    RespuestaAccion,
    ResultadoPartidaRespuesta,
    UnirsePartidaSolicitud,
    VistaPartida,
)
from app.services.game_service import (
    consultar_historial_partida,
    consultar_resultado_partida,
    consultar_vista_partida,
    crear_nueva_partida,
    listar_partidas_usuario,
    procesar_accion_partida,
    unirse_a_partida,
)

router = APIRouter(prefix="/api/v1/partidas", tags=["Partidas"])


@router.post(
    "",
    response_model=PartidaCreadaRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Crear una nueva partida táctica 10x10",
    description=(
        "Genera la flota aleatoria del creador (4 barcos, 11 segmentos), asigna un código único de 6 caracteres "
        "A-Z/0-9 y deja la partida en estado ESPERANDO_JUGADOR con revision=0. Operación idempotente por requestId."
    ),
    responses={
        401: {"model": ErrorRespuesta, "description": "NO_AUTENTICADO"},
        409: {"model": ErrorRespuesta, "description": "REQUEST_ID_CONFLICTIVO"},
        422: {"model": ErrorRespuesta, "description": "UUID o esquema inválido"},
        503: {"model": ErrorRespuesta, "description": "GENERACION_FALLIDA o PERSISTENCIA_NO_DISPONIBLE"},
    },
)
def endpoint_crear_partida(
    solicitud: CrearPartidaSolicitud,
    jugador_actual: JugadorPublico = Depends(obtener_jugador_actual),
) -> PartidaCreadaRespuesta:
    return crear_nueva_partida(jugador_actual, solicitud)


@router.get(
    "",
    response_model=ListaPartidasRespuesta,
    summary="Listar partidas propias",
    description=(
        "Lista únicamente las partidas donde participa el jugador autenticado, ordenadas por creación descendente. "
        "Permite filtrar por estado (ESPERANDO_JUGADOR, EN_CURSO o FINALIZADA). Solo el creador recibe el código mientras espera."
    ),
    responses={
        401: {"model": ErrorRespuesta, "description": "NO_AUTENTICADO"},
        422: {"model": ErrorRespuesta, "description": "Filtro estado inválido"},
    },
)
def endpoint_listar_partidas(
    estado: Optional[str] = Query(
        default=None,
        description="Filtro opcional de estado: ESPERANDO_JUGADOR, EN_CURSO o FINALIZADA",
    ),
    jugador_actual: JugadorPublico = Depends(obtener_jugador_actual),
) -> ListaPartidasRespuesta:
    return listar_partidas_usuario(jugador_actual, estado)


# IMPORTANTE: La ruta estática /unirse se registra antes de /{id} (Sección 14)
@router.post(
    "/unirse",
    response_model=VistaPartida,
    status_code=status.HTTP_200_OK,
    summary="Unirse a una partida mediante código",
    description=(
        "Permite al segundo jugador ingresar usando el código de 6 caracteres. Genera la segunda flota, "
        "sortea quién empieza y pasa a EN_CURSO con revision=1. Impide unirse al propio juego o un tercer jugador."
    ),
    responses={
        401: {"model": ErrorRespuesta, "description": "NO_AUTENTICADO"},
        404: {"model": ErrorRespuesta, "description": "CODIGO_NO_ENCONTRADO"},
        409: {"model": ErrorRespuesta, "description": "INGRESO_NO_PERMITIDO o REQUEST_ID_CONFLICTIVO"},
        422: {"model": ErrorRespuesta, "description": "Esquema o formato de código inválido"},
        503: {"model": ErrorRespuesta, "description": "GENERACION_FALLIDA o PERSISTENCIA_NO_DISPONIBLE"},
    },
)
def endpoint_unirse_partida(
    solicitud: UnirsePartidaSolicitud,
    jugador_actual: JugadorPublico = Depends(obtener_jugador_actual),
) -> VistaPartida:
    return unirse_a_partida(jugador_actual, solicitud)


@router.get(
    "/{id}",
    response_model=VistaPartida,
    summary="Consultar vista privada de la partida",
    description=(
        "Devuelve la proyección privada VistaPartida para la cuenta autenticada (tablero propio, tablero de ataques, "
        "recursos propios, barcos enemigos ya hundidos y sonares propios). Nunca expone la flota intacta del rival."
    ),
    responses={
        401: {"model": ErrorRespuesta, "description": "NO_AUTENTICADO"},
        403: {"model": ErrorRespuesta, "description": "NO_PARTICIPANTE"},
        404: {"model": ErrorRespuesta, "description": "PARTIDA_NO_ENCONTRADA"},
    },
)
def endpoint_obtener_partida(
    id: str,
    jugador_actual: JugadorPublico = Depends(obtener_jugador_actual),
) -> VistaPartida:
    return consultar_vista_partida(id, jugador_actual.jugadorId)


@router.post(
    "/{id}/acciones",
    response_model=RespuestaAccion,
    tags=["Acciones"],
    summary="Ejecutar una acción táctica (DISPARO, SONAR, MISIL o TERMINAR_TURNO)",
    description=(
        "Resuelve de forma transaccional e idempotente una acción del turno activo verificando requestId, "
        "pertenencia, estado EN_CURSO, turno del actor, revisionBase, límites del tablero y recursos disponibles."
    ),
    responses={
        400: {"model": ErrorRespuesta, "description": "SONAR_FUERA_DE_ZONA o MISIL_FUERA_DE_TABLERO"},
        401: {"model": ErrorRespuesta, "description": "NO_AUTENTICADO"},
        403: {"model": ErrorRespuesta, "description": "NO_PARTICIPANTE"},
        404: {"model": ErrorRespuesta, "description": "PARTIDA_NO_ENCONTRADA"},
        409: {
            "model": ErrorRespuesta,
            "description": (
                "TURNO_AJENO, RECURSO_AGOTADO, PUNTOS_INSUFICIENTES, CASILLA_YA_ATACADA, "
                "MISIL_SIN_CASILLAS_NUEVAS, REVISION_DESACTUALIZADA, REQUEST_ID_CONFLICTIVO o PARTIDA_NO_ACTIVA"
            ),
        },
        422: {"model": ErrorRespuesta, "description": "Esquema, tipo, UUID o coordenada inválidos"},
        503: {"model": ErrorRespuesta, "description": "PERSISTENCIA_NO_DISPONIBLE"},
    },
)
def endpoint_ejecutar_accion(
    id: str,
    accion: Accion,
    jugador_actual: JugadorPublico = Depends(obtener_jugador_actual),
) -> RespuestaAccion:
    return procesar_accion_partida(id, jugador_actual, accion)


@router.get(
    "/{id}/historial",
    response_model=HistorialRespuesta,
    summary="Consultar historial filtrado de eventos",
    description=(
        "Devuelve los eventos de la partida ordenados por eventoId ascendente. Para SONAR, solo el autor "
        "recibe centro y segmentosIntactos; el rival únicamente ve que se utilizó el sonar."
    ),
    responses={
        401: {"model": ErrorRespuesta, "description": "NO_AUTENTICADO"},
        403: {"model": ErrorRespuesta, "description": "NO_PARTICIPANTE"},
        404: {"model": ErrorRespuesta, "description": "PARTIDA_NO_ENCONTRADA"},
    },
)
def endpoint_obtener_historial(
    id: str,
    jugador_actual: JugadorPublico = Depends(obtener_jugador_actual),
) -> HistorialRespuesta:
    return consultar_historial_partida(id, jugador_actual.jugadorId)


@router.get(
    "/{id}/resultado",
    response_model=ResultadoPartidaRespuesta,
    summary="Consultar ganador y resumen final de partida finalizada",
    description=(
        "Devuelve el ganador y las estadísticas de ambos jugadores cuando la partida está FINALIZADA. "
        "Si aún no ha finalizado, responde 409 PARTIDA_NO_FINALIZADA."
    ),
    responses={
        401: {"model": ErrorRespuesta, "description": "NO_AUTENTICADO"},
        403: {"model": ErrorRespuesta, "description": "NO_PARTICIPANTE"},
        404: {"model": ErrorRespuesta, "description": "PARTIDA_NO_ENCONTRADA"},
        409: {"model": ErrorRespuesta, "description": "PARTIDA_NO_FINALIZADA"},
    },
)
def endpoint_obtener_resultado(
    id: str,
    jugador_actual: JugadorPublico = Depends(obtener_jugador_actual),
) -> ResultadoPartidaRespuesta:
    return consultar_resultado_partida(id, jugador_actual.jugadorId)
