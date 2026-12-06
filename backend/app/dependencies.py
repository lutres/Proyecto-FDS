"""Dependencias FastAPI para autenticación Bearer y documentación OpenAPI (Sección 24)."""

from typing import Optional
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.exceptions import AppError
from app.schemas import JugadorPublico
from app.services.auth_service import validar_token_sesion

# Declarar HTTPBearer con auto_error=False para que Swagger muestre Authorize
# y la falta o invalidez del token devuelva siempre 401 NO_AUTENTICADO conforme al contrato.
security_bearer = HTTPBearer(
    auto_error=False,
    scheme_name="Bearer",
    description="Token opaco devuelto por POST /api/v1/sesiones. Enviar como Authorization: Bearer <token>.",
)


def obtener_credencial_bearer(
    credenciales: Optional[HTTPAuthorizationCredentials] = Depends(security_bearer),
) -> str:
    """Extrae el token Bearer del encabezado Authorization o lanza 401 NO_AUTENTICADO."""
    if credenciales is None or credenciales.scheme.lower() != "bearer" or not credenciales.credentials:
        raise AppError(
            status_code=401,
            codigo="NO_AUTENTICADO",
            mensaje="Autenticación requerida mediante encabezado Authorization: Bearer <token>.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return credenciales.credentials


def obtener_jugador_actual(
    token: str = Depends(obtener_credencial_bearer),
) -> JugadorPublico:
    """Dependencia que autentica la sesión y devuelve el JugadorPublico autenticado."""
    return validar_token_sesion(token)
