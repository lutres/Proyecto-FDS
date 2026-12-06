"""Ruta GET /api/v1/salud (Sección 14 y 23)."""

from fastapi import APIRouter
from app.config import VERSION_CONTRATO
from app.repositories.database import verificar_salud_db
from app.schemas import ErrorRespuesta, Salud

router = APIRouter(prefix="/api/v1", tags=["Salud"])


@router.get(
    "/salud",
    response_model=Salud,
    summary="Consultar disponibilidad",
    description=(
        "Operación pública que informa disponibilidad del servicio, versión del contrato (1) "
        "y comprueba el acceso al repositorio SQLite inicializado."
    ),
    responses={
        503: {
            "model": ErrorRespuesta,
            "description": "PERSISTENCIA_NO_DISPONIBLE cuando la base SQLite no responde o no está inicializada.",
        }
    },
)
def consultar_salud() -> Salud:
    verificar_salud_db()
    return Salud(disponible=True, versionContrato=VERSION_CONTRATO)
