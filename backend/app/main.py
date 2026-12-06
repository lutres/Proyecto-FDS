"""Punto de entrada de la API FastAPI para Batalla Naval Táctica (Sección 20, 23 y 24)."""

from contextlib import asynccontextmanager
from typing import Any, AsyncIterator
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from app.exceptions import AppError
from app.repositories.database import inicializar_base_datos
from app.routes import jugadores, partidas, salud, sesiones


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Inicializa las tablas SQLite al arrancar el servidor sin regenerar ni borrar datos existentes."""
    try:
        inicializar_base_datos()
    except AppError:
        # Si la ruta está bloqueada en un test de fallo de persistencia, GET /salud devolverá 503
        pass
    yield


tags_metadata = [
    {
        "name": "Salud",
        "description": "Verificación de disponibilidad del servidor, versión del contrato y conexión SQLite.",
    },
    {
        "name": "Jugadores",
        "description": "Registro público de cuentas, consulta de perfil propio y estadísticas personales.",
    },
    {
        "name": "Sesiones",
        "description": "Autenticación con Argon2 (pwdlib), emisión de tokens Bearer opacos (12h) y cierre de sesión.",
    },
    {
        "name": "Partidas",
        "description": "Creación de partidas tácticas 10x10, ingreso por código, vistas privadas filtradas, historial y resultado final.",
    },
    {
        "name": "Acciones",
        "description": "Ejecución transaccional e idempotente de variantes tácticas (DISPARO, SONAR, MISIL, TERMINAR_TURNO).",
    },
]

app = FastAPI(
    title="API Batalla Naval tactica",
    description="Dos jugadores y tablero de 10 por 10",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    openapi_tags=tags_metadata,
    lifespan=lifespan,
)


@app.exception_handler(AppError)
async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    """Normaliza todos los errores de dominio al esquema {codigo, mensaje, revisionActual opcional}."""
    contenido: dict[str, Any] = {
        "codigo": exc.codigo,
        "mensaje": exc.mensaje,
    }
    if exc.revision_actual is not None:
        contenido["revisionActual"] = exc.revision_actual
    return JSONResponse(
        status_code=exc.status_code,
        content=contenido,
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """
    Normaliza RequestValidationError de FastAPI/Pydantic (incluyendo JSON mal formado,
    campos extra prohibidos, UUID inválido o coordenada fuera de patrón) con 422 y {codigo, mensaje}.
    """
    detalles: list[str] = []
    for err in exc.errors():
        loc = ".".join(str(x) for x in err.get("loc", []) if x != "body")
        msg = err.get("msg", "Valor inválido")
        if loc:
            detalles.append(f"{loc}: {msg}")
        else:
            detalles.append(msg)
    resumen = "; ".join(detalles) if detalles else "Solicitud con formato o esquema inválido."
    return JSONResponse(
        status_code=422,
        content={
            "codigo": "ESQUEMA_INVALIDO",
            "mensaje": f"Error de validación del contrato: {resumen}",
        },
    )


app.include_router(salud.router)
app.include_router(jugadores.router)
app.include_router(sesiones.router)
app.include_router(partidas.router)
