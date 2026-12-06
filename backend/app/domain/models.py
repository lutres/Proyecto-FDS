"""Entidades del dominio interno para serializar/deserializar el estado completo de una partida."""

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class BarcoDominio:
    """Representa un barco dentro de la flota de un jugador."""

    id_barco: str
    tipo: str  # PORTAAVIONES, DESTRUCTOR, SUBMARINO, PATRULLERO
    casillas: list[str]
    impactos: list[str] = field(default_factory=list)

    @property
    def longitud(self) -> int:
        return len(self.casillas)

    @property
    def hundido(self) -> bool:
        return len(self.impactos) == len(self.casillas) and len(self.casillas) > 0

    def registrar_impacto(self, coordenada: str) -> bool:
        """Registra un impacto si la coordenada pertenece al barco y no estaba impactada."""
        if coordenada in self.casillas and coordenada not in self.impactos:
            self.impactos.append(coordenada)
            return True
        return False

    def to_dict(self) -> dict[str, Any]:
        return {
            "id_barco": self.id_barco,
            "tipo": self.tipo,
            "casillas": list(self.casillas),
            "impactos": list(self.impactos),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BarcoDominio":
        return cls(
            id_barco=data["id_barco"],
            tipo=data["tipo"],
            casillas=list(data["casillas"]),
            impactos=list(data.get("impactos", [])),
        )


@dataclass
class ObservacionSonarDominio:
    """Registro privado de un sonar ejecutado por un jugador."""

    centro: str
    segmentos_intactos: int
    turno_numero: int
    fecha: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "centro": self.centro,
            "segmentosIntactos": self.segmentos_intactos,
            "turnoNumero": self.turno_numero,
            "fecha": self.fecha,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ObservacionSonarDominio":
        return cls(
            centro=data["centro"],
            segmentos_intactos=int(data["segmentosIntactos"]),
            turno_numero=int(data["turnoNumero"]),
            fecha=data["fecha"],
        )


@dataclass
class EstadoJugadorPartida:
    """Estado interno de cada participante en una partida."""

    jugador_id: str
    alias: str
    barcos: list[BarcoDominio]
    sonares_restantes: int = 2
    misiles_restantes: int = 1
    casillas_atacadas: dict[str, str] = field(default_factory=dict)  # coord -> AGUA | IMPACTO | HUNDIDO
    sonares_propios: list[ObservacionSonarDominio] = field(default_factory=list)
    turnos_jugados: int = 0
    acciones_ejecutadas: int = 0
    puntos_gastados: int = 0

    @property
    def impactos_realizados(self) -> int:
        return sum(1 for res in self.casillas_atacadas.values() if res in ("IMPACTO", "HUNDIDO"))

    @property
    def cantidad_casillas_nuevas_atacadas(self) -> int:
        return len(self.casillas_atacadas)

    def buscar_barco_en(self, coordenada: str) -> Optional[BarcoDominio]:
        for barco in self.barcos:
            if coordenada in barco.casillas:
                return barco
        return None

    def todos_hundidos(self) -> bool:
        return len(self.barcos) == 4 and all(b.hundido for b in self.barcos)

    def contar_barcos_hundidos(self) -> int:
        return sum(1 for b in self.barcos if b.hundido)

    def to_dict(self) -> dict[str, Any]:
        return {
            "jugadorId": self.jugador_id,
            "alias": self.alias,
            "barcos": [b.to_dict() for b in self.barcos],
            "sonaresRestantes": self.sonares_restantes,
            "misilesRestantes": self.misiles_restantes,
            "casillasAtacadas": dict(self.casillas_atacadas),
            "sonaresPropios": [s.to_dict() for s in self.sonares_propios],
            "turnosJugados": self.turnos_jugados,
            "accionesEjecutadas": self.acciones_ejecutadas,
            "puntosGastados": self.puntos_gastados,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EstadoJugadorPartida":
        return cls(
            jugador_id=data["jugadorId"],
            alias=data["alias"],
            barcos=[BarcoDominio.from_dict(b) for b in data["barcos"]],
            sonares_restantes=int(data["sonaresRestantes"]),
            misiles_restantes=int(data["misilesRestantes"]),
            casillas_atacadas=dict(data.get("casillasAtacadas", {})),
            sonares_propios=[
                ObservacionSonarDominio.from_dict(s) for s in data.get("sonaresPropios", [])
            ],
            turnos_jugados=int(data.get("turnosJugados", 0)),
            acciones_ejecutadas=int(data.get("accionesEjecutadas", 0)),
            puntos_gastados=int(data.get("puntosGastados", 0)),
        )


@dataclass
class RegistroTurno:
    """Registro de inicio, fin y duración de calendario de un turno en UTC."""

    turno_numero: int
    ronda: int
    jugador_id: str
    inicio_utc: str
    fin_utc: Optional[str] = None
    duracion_segundos: Optional[int] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "turnoNumero": self.turno_numero,
            "ronda": self.ronda,
            "jugadorId": self.jugador_id,
            "inicioUtc": self.inicio_utc,
            "finUtc": self.fin_utc,
            "duracionSegundos": self.duracion_segundos,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RegistroTurno":
        return cls(
            turno_numero=int(data["turnoNumero"]),
            ronda=int(data["ronda"]),
            jugador_id=data["jugadorId"],
            inicio_utc=data["inicioUtc"],
            fin_utc=data.get("finUtc"),
            duracion_segundos=data.get("duracionSegundos"),
        )


@dataclass
class EventoDominio:
    """Evento almacenado en el historial interno (se filtra al proyectar para cada jugador)."""

    evento_id: int
    turno_numero: int
    ronda: int
    actor_id: str
    tipo: str  # DISPARO, SONAR, MISIL, TERMINAR_TURNO
    fecha: str
    casillas: Optional[list[dict[str, str]]] = None
    barcos_hundidos: Optional[list[dict[str, Any]]] = None
    centro: Optional[str] = None
    segmentos_intactos: Optional[int] = None
    duracion_turno_segundos: Optional[int] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "eventoId": self.evento_id,
            "turnoNumero": self.turno_numero,
            "ronda": self.ronda,
            "actorId": self.actor_id,
            "tipo": self.tipo,
            "fecha": self.fecha,
            "casillas": self.casillas,
            "barcosHundidos": self.barcos_hundidos,
            "centro": self.centro,
            "segmentosIntactos": self.segmentos_intactos,
            "duracionTurnoSegundos": self.duracion_turno_segundos,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EventoDominio":
        return cls(
            evento_id=int(data["eventoId"]),
            turno_numero=int(data["turnoNumero"]),
            ronda=int(data["ronda"]),
            actor_id=data["actorId"],
            tipo=data["tipo"],
            fecha=data["fecha"],
            casillas=data.get("casillas"),
            barcos_hundidos=data.get("barcosHundidos"),
            centro=data.get("centro"),
            segmentos_intactos=data.get("segmentosIntactos"),
            duracion_turno_segundos=data.get("duracionTurnoSegundos"),
        )


@dataclass
class PartidaDominio:
    """Representación completa del estado de una partida en el servidor."""

    partida_id: str
    codigo: str
    estado: str  # ESPERANDO_JUGADOR, EN_CURSO, FINALIZADA
    revision: int
    modo: str
    tamano: int
    creador_id: str
    invitado_id: Optional[str]
    participantes_ids: list[str]
    orden_ids: list[str]
    turno_numero: int
    ronda: int
    jugador_actual_id: Optional[str]
    puntos_restantes: int
    inicio_turno: Optional[str]
    ganador_id: Optional[str]
    creada_en: str
    finalizada_en: Optional[str]
    jugadores: dict[str, EstadoJugadorPartida]
    eventos: list[EventoDominio] = field(default_factory=list)
    turnos_historial: list[RegistroTurno] = field(default_factory=list)

    def es_participante(self, jugador_id: str) -> bool:
        return jugador_id in self.participantes_ids

    def obtener_rival_id(self, jugador_id: str) -> Optional[str]:
        for pid in self.participantes_ids:
            if pid != jugador_id:
                return pid
        return None

    def to_json_dict(self) -> dict[str, Any]:
        return {
            "partidaId": self.partida_id,
            "codigo": self.codigo,
            "estado": self.estado,
            "revision": self.revision,
            "modo": self.modo,
            "tamano": self.tamano,
            "creadorId": self.creador_id,
            "invitadoId": self.invitado_id,
            "participantesIds": list(self.participantes_ids),
            "ordenIds": list(self.orden_ids),
            "turnoNumero": self.turno_numero,
            "ronda": self.ronda,
            "jugadorActualId": self.jugador_actual_id,
            "puntosRestantes": self.puntos_restantes,
            "inicioTurno": self.inicio_turno,
            "ganadorId": self.ganador_id,
            "creadaEn": self.creada_en,
            "finalizadaEn": self.finalizada_en,
            "jugadores": {jid: j.to_dict() for jid, j in self.jugadores.items()},
            "eventos": [e.to_dict() for e in self.eventos],
            "turnosHistorial": [t.to_dict() for t in self.turnos_historial],
        }

    @classmethod
    def from_json_dict(cls, data: dict[str, Any]) -> "PartidaDominio":
        return cls(
            partida_id=data["partidaId"],
            codigo=data["codigo"],
            estado=data["estado"],
            revision=int(data["revision"]),
            modo=data.get("modo", "TACTICO"),
            tamano=int(data.get("tamano", 10)),
            creador_id=data["creadorId"],
            invitado_id=data.get("invitadoId"),
            participantes_ids=list(data["participantesIds"]),
            orden_ids=list(data.get("ordenIds", [])),
            turno_numero=int(data.get("turnoNumero", 0)),
            ronda=int(data.get("ronda", 0)),
            jugador_actual_id=data.get("jugadorActualId"),
            puntos_restantes=int(data.get("puntosRestantes", 0)),
            inicio_turno=data.get("inicioTurno"),
            ganador_id=data.get("ganadorId"),
            creada_en=data["creadaEn"],
            finalizada_en=data.get("finalizadaEn"),
            jugadores={
                jid: EstadoJugadorPartida.from_dict(jdata)
                for jid, jdata in data["jugadores"].items()
            },
            eventos=[EventoDominio.from_dict(e) for e in data.get("eventos", [])],
            turnos_historial=[
                RegistroTurno.from_dict(t) for t in data.get("turnosHistorial", [])
            ],
        )
