"""Modelos Pydantic v2 de entrada y salida para el contrato OpenAPI de Batalla Naval Táctica."""

from typing import Annotated, Literal, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field

# Coordenada canónica del contrato: Columna A-J y fila 1-10
Coord = Annotated[str, Field(pattern=r"^[A-J](?:[1-9]|10)$", examples=["D4", "J10"])]
EstadoPartidaLiteral = Literal["ESPERANDO_JUGADOR", "EN_CURSO", "FINALIZADA"]
ModoLiteral = Literal["TACTICO"]
TipoBarcoLiteral = Literal["PORTAAVIONES", "DESTRUCTOR", "SUBMARINO", "PATRULLERO"]
ResultadoCasillaLiteral = Literal["AGUA", "IMPACTO", "HUNDIDO", "YA_ATACADA"]
OrientacionLiteral = Literal["HORIZONTAL", "VERTICAL"]
TipoAccionLiteral = Literal["DISPARO", "SONAR", "MISIL", "TERMINAR_TURNO"]


class ErrorRespuesta(BaseModel):
    """Esquema normalizado de error del contrato HTTP."""

    codigo: str = Field(..., examples=["REVISION_DESACTUALIZADA"])
    mensaje: str = Field(..., examples=["Actualice la partida antes de actuar."])
    revisionActual: Optional[int] = Field(default=None, examples=[3])


class Salud(BaseModel):
    """Respuesta de GET /api/v1/salud."""

    disponible: bool = Field(default=True, examples=[True])
    versionContrato: int = Field(default=1, examples=[1])


# --- Jugadores y Sesiones ---


class RegistroJugadorSolicitud(BaseModel):
    """Cuerpo para POST /api/v1/jugadores."""

    model_config = ConfigDict(extra="forbid")

    nombre: str = Field(..., min_length=1, max_length=80, examples=["Ana Pérez"])
    alias: str = Field(
        ...,
        min_length=3,
        max_length=20,
        pattern=r"^[A-Za-z0-9_-]{3,20}$",
        examples=["ana_ucab"],
    )
    password: str = Field(..., min_length=8, max_length=64, examples=["ClaveAna2026"])


class JugadorPublico(BaseModel):
    """DTO público de jugador (nunca incluye hash ni contraseña)."""

    jugadorId: str = Field(..., examples=["J1"])
    nombre: str = Field(..., examples=["Ana Pérez"])
    alias: str = Field(..., examples=["ana_ucab"])


class LoginSolicitud(BaseModel):
    """Cuerpo para POST /api/v1/sesiones."""

    model_config = ConfigDict(extra="forbid")

    alias: str = Field(
        ...,
        min_length=3,
        max_length=20,
        pattern=r"^[A-Za-z0-9_-]{3,20}$",
        examples=["ana_ucab"],
    )
    password: str = Field(..., min_length=8, max_length=64, examples=["ClaveAna2026"])


class SesionRespuesta(BaseModel):
    """Respuesta de inicio de sesión POST /api/v1/sesiones."""

    token: str = Field(..., examples=["<TOKEN_GENERADO>"])
    tipo: Literal["Bearer"] = Field(default="Bearer", examples=["Bearer"])
    expiraEnSegundos: int = Field(default=43200, examples=[43200])
    jugador: JugadorPublico


class EstadisticasJugador(BaseModel):
    """Respuesta de GET /api/v1/jugadores/me/estadisticas."""

    jugadorId: str = Field(..., examples=["J1"])
    partidasFinalizadas: int = Field(..., ge=0, examples=[1])
    victorias: int = Field(..., ge=0, examples=[1])
    derrotas: int = Field(..., ge=0, examples=[0])
    impactos: int = Field(..., ge=0, examples=[11])
    casillasAtacadas: int = Field(..., ge=0, examples=[12])
    precision: float = Field(..., ge=0.0, examples=[91.67])


# --- Creación, Ingreso y Listado de Partidas ---


class CrearPartidaSolicitud(BaseModel):
    """Cuerpo para POST /api/v1/partidas."""

    model_config = ConfigDict(extra="forbid")

    requestId: UUID = Field(
        ..., examples=["11111111-1111-4111-8111-111111111111"]
    )


class PartidaCreadaRespuesta(BaseModel):
    """Respuesta 201 de POST /api/v1/partidas."""

    partidaId: str = Field(..., examples=["BN-EJ-01"])
    codigo: str = Field(..., examples=["BN7K2Q"])
    estado: EstadoPartidaLiteral = Field(
        default="ESPERANDO_JUGADOR", examples=["ESPERANDO_JUGADOR"]
    )
    revision: int = Field(default=0, ge=0, examples=[0])
    modo: ModoLiteral = Field(default="TACTICO", examples=["TACTICO"])
    tamano: int = Field(default=10, examples=[10])
    creadorId: str = Field(..., examples=["J1"])


class UnirsePartidaSolicitud(BaseModel):
    """Cuerpo para POST /api/v1/partidas/unirse."""

    model_config = ConfigDict(extra="forbid")

    requestId: UUID = Field(
        ..., examples=["22222222-2222-4222-8222-222222222222"]
    )
    codigo: str = Field(
        ...,
        min_length=6,
        max_length=6,
        pattern=r"^[A-Z0-9]{6}$",
        examples=["BN7K2Q"],
    )


class ParticipanteResumen(BaseModel):
    """Identidad básica de un participante en una partida."""

    jugadorId: str = Field(..., examples=["J1"])
    alias: str = Field(..., examples=["ana_ucab"])


class ResumenPartidaItem(BaseModel):
    """Elemento de lista en GET /api/v1/partidas."""

    partidaId: str = Field(..., examples=["BN-EJ-01"])
    estado: EstadoPartidaLiteral = Field(..., examples=["EN_CURSO"])
    modo: ModoLiteral = Field(default="TACTICO", examples=["TACTICO"])
    tamano: int = Field(default=10, examples=[10])
    participantes: list[ParticipanteResumen]
    turnoNumero: int = Field(..., ge=0, examples=[1])
    jugadorActualId: Optional[str] = Field(default=None, examples=["J1"])
    revision: int = Field(..., ge=0, examples=[1])
    creadaEn: str = Field(..., examples=["2026-10-07T12:00:00Z"])
    codigo: Optional[str] = Field(default=None, examples=["BN7K2Q"])


class ListaPartidasRespuesta(BaseModel):
    """Respuesta de GET /api/v1/partidas."""

    partidas: list[ResumenPartidaItem]


# --- Vista Privada de Partida (Sección 17 y 18) ---


class YoVista(BaseModel):
    """Estado de recursos y conteos propios en VistaPartida."""

    jugadorId: str = Field(..., examples=["J1"])
    alias: str = Field(..., examples=["ana_ucab"])
    sonaresRestantes: int = Field(..., ge=0, le=2, examples=[2])
    misilesRestantes: int = Field(..., ge=0, le=1, examples=[1])
    impactos: int = Field(..., ge=0, le=11, examples=[1])
    casillasAtacadas: int = Field(..., ge=0, le=100, examples=[1])


class RivalVista(BaseModel):
    """Información permitida del rival en VistaPartida (sin recursos privados ni flota intacta)."""

    jugadorId: str = Field(..., examples=["J2"])
    alias: str = Field(..., examples=["luis_ucab"])
    barcosHundidos: int = Field(..., ge=0, le=4, examples=[0])


class BarcoPropioVista(BaseModel):
    """Estado de uno de los cuatro barcos propios."""

    tipo: TipoBarcoLiteral = Field(..., examples=["PORTAAVIONES"])
    casillas: list[Coord] = Field(..., examples=[["A1", "B1", "C1", "D1"]])
    impactos: list[Coord] = Field(..., examples=[[]])
    hundido: bool = Field(..., examples=[False])


class BarcoEnemigoHundidoVista(BaseModel):
    """Información revelada únicamente cuando un barco enemigo ya fue hundido."""

    tipo: TipoBarcoLiteral = Field(..., examples=["SUBMARINO"])
    casillas: list[Coord] = Field(..., examples=[["H2", "H3"]])


class SonarPropioVista(BaseModel):
    """Observación privada de sonar realizada por el propio jugador."""

    centro: Coord = Field(..., examples=["E4"])
    segmentosIntactos: int = Field(..., ge=0, le=9, examples=[2])
    turnoNumero: int = Field(..., ge=1, examples=[3])
    fecha: str = Field(..., examples=["2026-10-07T12:05:00Z"])


class VistaPartida(BaseModel):
    """Proyección privada de una partida para el participante solicitante."""

    partidaId: str = Field(..., examples=["BN-EJ-01"])
    estado: EstadoPartidaLiteral = Field(..., examples=["EN_CURSO"])
    revision: int = Field(..., ge=0, examples=[2])
    modo: ModoLiteral = Field(default="TACTICO", examples=["TACTICO"])
    tamano: int = Field(default=10, examples=[10])
    participantes: list[ParticipanteResumen]
    orden: list[ParticipanteResumen]
    turnoNumero: int = Field(..., ge=0, examples=[1])
    ronda: int = Field(..., ge=0, examples=[1])
    jugadorActualId: Optional[str] = Field(default=None, examples=["J1"])
    puntosRestantes: int = Field(..., ge=0, le=2, examples=[1])
    inicioTurno: Optional[str] = Field(default=None, examples=["2026-10-07T12:01:00Z"])
    yo: YoVista
    rival: Optional[RivalVista] = Field(default=None)
    tableroPropio: list[str] = Field(
        ...,
        min_length=10,
        max_length=10,
        examples=[
            [
                "BBBB~~~~~~",
                "~~~~~~~~~~",
                "~~~~~B~~~~",
                "~~~~~B~~~~",
                "~~~~~B~~~~",
                "~~~~~~~~B~",
                "~~~~~~~~B~",
                "~BB~~~~~~~",
                "~~~~~~~~~~",
                "~~~~~~~~~~",
            ]
        ],
    )
    tableroAtaques: list[str] = Field(
        ...,
        min_length=10,
        max_length=10,
        examples=[
            [
                "??????????",
                "??????????",
                "??????????",
                "???X??????",
                "??????????",
                "??????????",
                "??????????",
                "??????????",
                "??????????",
                "??????????",
            ]
        ],
    )
    barcosPropios: list[BarcoPropioVista]
    barcosEnemigosHundidos: list[BarcoEnemigoHundidoVista]
    sonaresPropios: list[SonarPropioVista]
    ganadorId: Optional[str] = Field(default=None, examples=[None])


# --- Esquema de Acciones (Anexo C exacto) ---


class BaseAccion(BaseModel):
    """Campos comunes a todas las variantes de acción táctica."""

    model_config = ConfigDict(extra="forbid")

    requestId: UUID = Field(
        ..., examples=["33333333-3333-4333-8333-333333333333"]
    )
    revisionBase: int = Field(ge=0, strict=True, examples=[1])


class Disparo(BaseAccion):
    """Variante de acción para un disparo normal (costo 1 punto)."""

    tipo: Literal["DISPARO"]
    coordenada: Coord = Field(..., examples=["D4"])


class Sonar(BaseAccion):
    """Variante de acción para observación de sonar 3x3 (costo 2 puntos, 2 usos)."""

    tipo: Literal["SONAR"]
    centro: Coord = Field(..., examples=["E4"])


class Misil(BaseAccion):
    """Variante de acción para misil lineal de 3 casillas (costo 2 puntos, 1 uso)."""

    tipo: Literal["MISIL"]
    inicio: Coord = Field(..., examples=["D4"])
    orientacion: OrientacionLiteral = Field(..., examples=["HORIZONTAL"])


class Cierre(BaseAccion):
    """Variante de acción para cerrar voluntariamente el turno tras gastar al menos 1 punto."""

    tipo: Literal["TERMINAR_TURNO"]


Accion = Annotated[
    Disparo | Sonar | Misil | Cierre,
    Field(discriminator="tipo"),
]


# --- Resultados de Acción ---


class ResultadoCasillaItem(BaseModel):
    """Resultado individual sobre una coordenada atacada."""

    coordenada: Coord = Field(..., examples=["D4"])
    resultado: ResultadoCasillaLiteral = Field(..., examples=["IMPACTO"])


class ResultadoAtaqueDetalle(BaseModel):
    """Detalle de resultado para DISPARO o MISIL."""

    tipo: Literal["DISPARO", "MISIL"] = Field(..., examples=["DISPARO"])
    casillas: list[ResultadoCasillaItem]
    barcosHundidos: list[BarcoEnemigoHundidoVista] = Field(default_factory=list)


class ResultadoSonarDetalle(BaseModel):
    """Detalle de resultado para SONAR."""

    tipo: Literal["SONAR"] = "SONAR"
    centro: Coord = Field(..., examples=["E4"])
    segmentosIntactos: int = Field(..., ge=0, le=9, examples=[2])


class ResultadoCierreDetalle(BaseModel):
    """Detalle de resultado para TERMINAR_TURNO."""

    tipo: Literal["TERMINAR_TURNO"] = "TERMINAR_TURNO"
    cierraTurno: bool = Field(default=True, examples=[True])


ResultadoVariante = Annotated[
    ResultadoAtaqueDetalle | ResultadoSonarDetalle | ResultadoCierreDetalle,
    Field(discriminator="tipo"),
]


class RespuestaAccion(BaseModel):
    """Respuesta confirmada 200 OK de POST /api/v1/partidas/{id}/acciones."""

    requestId: UUID = Field(
        ..., examples=["33333333-3333-4333-8333-333333333333"]
    )
    revision: int = Field(..., ge=1, examples=[2])
    resultado: ResultadoVariante
    vista: VistaPartida


# --- Historial y Resultado Final (Anexo C) ---


class EventoHistorialItem(BaseModel):
    """Evento individual filtrado por privacidad en GET /api/v1/partidas/{id}/historial."""

    eventoId: int = Field(..., ge=1, examples=[1])
    turnoNumero: int = Field(..., ge=1, examples=[1])
    ronda: int = Field(..., ge=1, examples=[1])
    actorId: str = Field(..., examples=["J1"])
    tipo: TipoAccionLiteral = Field(..., examples=["DISPARO"])
    fecha: str = Field(..., examples=["2026-10-07T12:01:15Z"])
    casillas: Optional[list[ResultadoCasillaItem]] = Field(default=None)
    barcosHundidos: Optional[list[BarcoEnemigoHundidoVista]] = Field(default=None)
    centro: Optional[Coord] = Field(default=None)
    segmentosIntactos: Optional[int] = Field(default=None)
    duracionTurnoSegundos: Optional[int] = Field(default=None)


class HistorialRespuesta(BaseModel):
    """Respuesta de GET /api/v1/partidas/{id}/historial."""

    partidaId: str = Field(..., examples=["BN-EJ-01"])
    eventos: list[EventoHistorialItem]


class ResumenParticipanteFinal(BaseModel):
    """Estadísticas de un participante dentro de una partida finalizada."""

    jugadorId: str = Field(..., examples=["J1"])
    alias: str = Field(..., examples=["ana_ucab"])
    turnosJugados: int = Field(..., ge=0, examples=[8])
    impactos: int = Field(..., ge=0, le=11, examples=[11])
    casillasAtacadas: int = Field(..., ge=0, le=100, examples=[12])
    barcosHundidos: int = Field(..., ge=0, le=4, examples=[4])
    precision: float = Field(..., ge=0.0, examples=[91.67])


class ResultadoPartidaRespuesta(BaseModel):
    """Respuesta de GET /api/v1/partidas/{id}/resultado."""

    partidaId: str = Field(..., examples=["BN-EJ-01"])
    estado: Literal["FINALIZADA"] = "FINALIZADA"
    ganadorId: str = Field(..., examples=["J1"])
    finalizadaEn: str = Field(..., examples=["2026-10-07T12:15:00Z"])
    participantes: list[ResumenParticipanteFinal]
