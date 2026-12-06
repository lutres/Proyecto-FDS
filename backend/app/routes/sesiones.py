"""Rutas de Sesiones: POST /sesiones y DELETE /sesiones/actual (Sección 12, 14 y 15)."""

from fastapi import APIRouter, Depends, Response, status
from app.dependencies import obtener_credencial_bearer, obtener_jugador_actual
from app.schemas import (
    ErrorRespuesta,
    JugadorPublico,
    LoginSolicitud,
    SesionRespuesta,
)
from app.services.auth_service import cerrar_sesion_actual, iniciar_sesion

router = APIRouter(prefix="/api/v1/sesiones", tags=["Sesiones"])


@router.post(
    "",
    response_model=SesionRespuesta,
    status_code=status.HTTP_200_OK,
    summary="Iniciar sesión",
    description=(
        "Verifica alias y contraseña mediante Argon2 y emite un token opaco aleatorio con vigencia de 12 horas "
        "(43200 segundos). En el servidor solo se almacena el hash SHA-256 del token."
    ),
    responses={
        401: {"model": ErrorRespuesta, "description": "NO_AUTENTICADO (credenciales inválidas)"},
        422: {"model": ErrorRespuesta, "description": "Esquema inválido"},
    },
)
def crear_sesion(solicitud: LoginSolicitud) -> SesionRespuesta:
    return iniciar_sesion(solicitud)


@router.delete(
    "/actual",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cerrar sesión actual",
    description="Invalida únicamente el token Bearer utilizado en la petición sin modificar las partidas en curso.",
    responses={
        401: {"model": ErrorRespuesta, "description": "NO_AUTENTICADO"},
    },
)
def eliminar_sesion_actual(
    _jugador: JugadorPublico = Depends(obtener_jugador_actual),
    token: str = Depends(obtener_credencial_bearer),
) -> Response:
    cerrar_sesion_actual(token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
