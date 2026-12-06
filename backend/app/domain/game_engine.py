"""Motor de reglas de Batalla Naval Táctica: disparo, sonar, misil, turnos, rondas, victoria y proyección privada."""

from datetime import datetime, timezone
from typing import Any, Optional
from app.config import (
    COSTO_DISPARO,
    COSTO_MISIL,
    COSTO_SONAR,
    MODO_JUEGO,
    PUNTOS_POR_TURNO,
    TAMANO_TABLERO,
)
from app.domain.coordinates import (
    coord_a_indices,
    obtener_casillas_misil,
    obtener_vecindad_sonar,
)
from app.domain.models import (
    EventoDominio,
    ObservacionSonarDominio,
    PartidaDominio,
    RegistroTurno,
)
from app.exceptions import AppError
from app.schemas import (
    Accion,
    BarcoEnemigoHundidoVista,
    BarcoPropioVista,
    Cierre,
    Disparo,
    EventoHistorialItem,
    Misil,
    ParticipanteResumen,
    ResultadoAtaqueDetalle,
    ResultadoCasillaItem,
    ResultadoCierreDetalle,
    ResultadoPartidaRespuesta,
    ResultadoSonarDetalle,
    ResumenParticipanteFinal,
    RivalVista,
    Sonar,
    SonarPropioVista,
    VistaPartida,
    YoVista,
)


def utc_now_iso() -> str:
    """Devuelve la fecha/hora actual en formato ISO-8601 UTC."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def calcular_duracion_segundos(inicio_iso: Optional[str], fin_iso: str) -> int:
    """Calcula la duración en segundos entre dos fechas ISO UTC."""
    if not inicio_iso:
        return 0
    try:
        dt_ini = datetime.fromisoformat(inicio_iso.replace("Z", "+00:00"))
        dt_fin = datetime.fromisoformat(fin_iso.replace("Z", "+00:00"))
        diff = int((dt_fin - dt_ini).total_seconds())
        return max(0, diff)
    except Exception:
        return 0


def calcular_precision(impactos: int, casillas_atacadas: int) -> float:
    """Calcula 100 * impactos / casillas_atacadas redondeado a 2 decimales (0.0 si denominador es 0)."""
    if casillas_atacadas <= 0:
        return 0.0
    return round((100.0 * impactos) / casillas_atacadas, 2)


def _cerrar_turno_actual(partida: PartidaDominio, ahora_utc: str) -> Optional[int]:
    """Cierra el registro del turno actual, suma 1 a turnos_jugados del jugador saliente y devuelve su duración."""
    jugador_saliente_id = partida.jugador_actual_id
    if jugador_saliente_id and jugador_saliente_id in partida.jugadores:
        partida.jugadores[jugador_saliente_id].turnos_jugados += 1

    duracion = calcular_duracion_segundos(partida.inicio_turno, ahora_utc)
    if partida.turnos_historial and partida.turnos_historial[-1].fin_utc is None:
        ultimo = partida.turnos_historial[-1]
        ultimo.fin_utc = ahora_utc
        ultimo.duracion_segundos = duracion
    return duracion


def _abrir_siguiente_turno(partida: PartidaDominio, ahora_utc: str) -> None:
    """Avanza el turno global, calcula la ronda y asigna 2 puntos al siguiente jugador según el orden sorteado."""
    partida.turno_numero += 1
    partida.ronda = (partida.turno_numero + 1) // 2
    idx_orden = (partida.turno_numero - 1) % 2
    siguiente_id = partida.orden_ids[idx_orden]
    partida.jugador_actual_id = siguiente_id
    partida.puntos_restantes = PUNTOS_POR_TURNO
    partida.inicio_turno = ahora_utc
    partida.turnos_historial.append(
        RegistroTurno(
            turno_numero=partida.turno_numero,
            ronda=partida.ronda,
            jugador_id=siguiente_id,
            inicio_utc=ahora_utc,
        )
    )


def _resolver_ataque_en_casilla(
    atacante_estado: Any,
    defensor_estado: Any,
    coordenada: str,
) -> tuple[str, Optional[BarcoEnemigoHundidoVista]]:
    """
    Aplica el impacto sobre una coordenada no atacada previamente.
    Actualiza el diccionario casillas_atacadas del atacante y los impactos del barco defensor.
    Si el barco se hunde, marca todas sus casillas en casillas_atacadas como HUNDIDO.
    """
    barco = defensor_estado.buscar_barco_en(coordenada)
    if barco is None:
        atacante_estado.casillas_atacadas[coordenada] = "AGUA"
        return "AGUA", None

    barco.registrar_impacto(coordenada)
    if barco.hundido:
        for c in barco.casillas:
            atacante_estado.casillas_atacadas[c] = "HUNDIDO"
        hundido_dto = BarcoEnemigoHundidoVista(
            tipo=barco.tipo,  # type: ignore[arg-type]
            casillas=list(barco.casillas),
        )
        return "HUNDIDO", hundido_dto
    else:
        atacante_estado.casillas_atacadas[coordenada] = "IMPACTO"
        return "IMPACTO", None


def ejecutar_accion_dominio(
    partida: PartidaDominio,
    actor_id: str,
    accion: Accion,
    ahora_utc: Optional[str] = None,
) -> ResultadoAtaqueDetalle | ResultadoSonarDetalle | ResultadoCierreDetalle:
    """
    Valida precondiciones de dominio y resuelve la acción táctica en memoria.
    Orden de validación (Sección 20 y 21):
    1. Pertenencia a la partida (403 NO_PARTICIPANTE)
    2. Estado de la partida EN_CURSO (409 PARTIDA_NO_ACTIVA)
    3. Turno del actor (409 TURNO_AJENO)
    4. Revisión vigente (409 REVISION_DESACTUALIZADA con revisionActual)
    5. Reglas de la variante (bordes 400, presupuesto/recursos/casillas repetidas 409)
    """
    ts = ahora_utc or utc_now_iso()

    if not partida.es_participante(actor_id):
        raise AppError(
            status_code=403,
            codigo="NO_PARTICIPANTE",
            mensaje="La cuenta autenticada no participa en esta partida.",
        )

    if partida.estado != "EN_CURSO":
        raise AppError(
            status_code=409,
            codigo="PARTIDA_NO_ACTIVA",
            mensaje=f"La partida no admite acciones porque su estado es {partida.estado}.",
        )

    if partida.jugador_actual_id != actor_id:
        raise AppError(
            status_code=409,
            codigo="TURNO_AJENO",
            mensaje="Ahora juega el otro participante.",
        )

    if accion.revisionBase != partida.revision:
        raise AppError(
            status_code=409,
            codigo="REVISION_DESACTUALIZADA",
            mensaje="Actualice la partida antes de actuar.",
            revision_actual=partida.revision,
        )

    rival_id = partida.obtener_rival_id(actor_id)
    assert rival_id is not None
    atacante = partida.jugadores[actor_id]
    defensor = partida.jugadores[rival_id]

    turno_actual = partida.turno_numero
    ronda_actual = partida.ronda
    resultado_dto: ResultadoAtaqueDetalle | ResultadoSonarDetalle | ResultadoCierreDetalle

    if isinstance(accion, Disparo):
        if partida.puntos_restantes < COSTO_DISPARO:
            raise AppError(
                status_code=409,
                codigo="PUNTOS_INSUFICIENTES",
                mensaje="No dispone de puntos de acción suficientes para disparar.",
            )
        coord = accion.coordenada
        if coord in atacante.casillas_atacadas:
            raise AppError(
                status_code=409,
                codigo="CASILLA_YA_ATACADA",
                mensaje=f"La casilla {coord} ya fue atacada previamente.",
            )

        res_casilla, barco_hundido = _resolver_ataque_en_casilla(atacante, defensor, coord)
        partida.puntos_restantes -= COSTO_DISPARO
        atacante.puntos_gastados += COSTO_DISPARO
        atacante.acciones_ejecutadas += 1

        barcos_hundidos_lista = [barco_hundido] if barco_hundido else []
        casillas_res = [ResultadoCasillaItem(coordenada=coord, resultado=res_casilla)]  # type: ignore[arg-type]

        duracion_cierre: Optional[int] = None
        if defensor.todos_hundidos():
            duracion_cierre = _cerrar_turno_actual(partida, ts)
            partida.estado = "FINALIZADA"
            partida.ganador_id = actor_id
            partida.finalizada_en = ts
            partida.jugador_actual_id = None
            partida.puntos_restantes = 0
            partida.inicio_turno = None
        elif partida.puntos_restantes == 0:
            duracion_cierre = _cerrar_turno_actual(partida, ts)
            _abrir_siguiente_turno(partida, ts)

        partida.eventos.append(
            EventoDominio(
                evento_id=len(partida.eventos) + 1,
                turno_numero=turno_actual,
                ronda=ronda_actual,
                actor_id=actor_id,
                tipo="DISPARO",
                fecha=ts,
                casillas=[c.model_dump() for c in casillas_res],
                barcos_hundidos=[b.model_dump() for b in barcos_hundidos_lista],
                duracion_turno_segundos=duracion_cierre,
            )
        )
        resultado_dto = ResultadoAtaqueDetalle(
            tipo="DISPARO",
            casillas=casillas_res,
            barcosHundidos=barcos_hundidos_lista,
        )

    elif isinstance(accion, Sonar):
        # Validar centro 3x3 (lanza 400 SONAR_FUERA_DE_ZONA si está en bordes A, J, 1 o 10)
        vecindad = obtener_vecindad_sonar(accion.centro)

        if atacante.sonares_restantes <= 0:
            raise AppError(
                status_code=409,
                codigo="RECURSO_AGOTADO",
                mensaje="No quedan usos de sonar disponibles en esta partida.",
            )
        if partida.puntos_restantes < COSTO_SONAR:
            raise AppError(
                status_code=409,
                codigo="PUNTOS_INSUFICIENTES",
                mensaje="El sonar requiere 2 puntos de acción disponibles en el turno.",
            )

        # Contar únicamente segmentos enemigos intactos en la zona 3x3
        intactos = 0
        for c in vecindad:
            barco = defensor.buscar_barco_en(c)
            if barco is not None and not barco.hundido and c not in barco.impactos:
                intactos += 1

        atacante.sonares_restantes -= 1
        partida.puntos_restantes -= COSTO_SONAR
        atacante.puntos_gastados += COSTO_SONAR
        atacante.acciones_ejecutadas += 1

        atacante.sonares_propios.append(
            ObservacionSonarDominio(
                centro=accion.centro,
                segmentos_intactos=intactos,
                turno_numero=turno_actual,
                fecha=ts,
            )
        )

        duracion_cierre = _cerrar_turno_actual(partida, ts)
        _abrir_siguiente_turno(partida, ts)

        partida.eventos.append(
            EventoDominio(
                evento_id=len(partida.eventos) + 1,
                turno_numero=turno_actual,
                ronda=ronda_actual,
                actor_id=actor_id,
                tipo="SONAR",
                fecha=ts,
                centro=accion.centro,
                segmentos_intactos=intactos,
                duracion_turno_segundos=duracion_cierre,
            )
        )
        resultado_dto = ResultadoSonarDetalle(
            tipo="SONAR",
            centro=accion.centro,
            segmentosIntactos=intactos,
        )

    elif isinstance(accion, Misil):
        # Construir y validar que las 3 casillas quepan en el tablero (400 MISIL_FUERA_DE_TABLERO)
        tres_casillas = obtener_casillas_misil(accion.inicio, accion.orientacion)

        if atacante.misiles_restantes <= 0:
            raise AppError(
                status_code=409,
                codigo="RECURSO_AGOTADO",
                mensaje="Ya utilizó su único misil en esta partida.",
            )
        if partida.puntos_restantes < COSTO_MISIL:
            raise AppError(
                status_code=409,
                codigo="PUNTOS_INSUFICIENTES",
                mensaje="El misil requiere 2 puntos de acción disponibles en el turno.",
            )

        # Si las tres casillas ya fueron atacadas, rechazar sin costo (409 MISIL_SIN_CASILLAS_NUEVAS)
        if all(c in atacante.casillas_atacadas for c in tres_casillas):
            raise AppError(
                status_code=409,
                codigo="MISIL_SIN_CASILLAS_NUEVAS",
                mensaje="Las tres casillas de la trayectoria del misil ya fueron atacadas previamente.",
            )

        casillas_res_misil: list[ResultadoCasillaItem] = []
        barcos_hundidos_misil: list[BarcoEnemigoHundidoVista] = []

        for c in tres_casillas:
            if c in atacante.casillas_atacadas:
                casillas_res_misil.append(
                    ResultadoCasillaItem(coordenada=c, resultado="YA_ATACADA")
                )
            else:
                res_c, hundido_c = _resolver_ataque_en_casilla(atacante, defensor, c)
                casillas_res_misil.append(
                    ResultadoCasillaItem(coordenada=c, resultado=res_c)  # type: ignore[arg-type]
                )
                if hundido_c is not None:
                    barcos_hundidos_misil.append(hundido_c)

        atacante.misiles_restantes -= 1
        partida.puntos_restantes -= COSTO_MISIL
        atacante.puntos_gastados += COSTO_MISIL
        atacante.acciones_ejecutadas += 1

        duracion_cierre = None
        if defensor.todos_hundidos():
            duracion_cierre = _cerrar_turno_actual(partida, ts)
            partida.estado = "FINALIZADA"
            partida.ganador_id = actor_id
            partida.finalizada_en = ts
            partida.jugador_actual_id = None
            partida.puntos_restantes = 0
            partida.inicio_turno = None
        else:
            duracion_cierre = _cerrar_turno_actual(partida, ts)
            _abrir_siguiente_turno(partida, ts)

        partida.eventos.append(
            EventoDominio(
                evento_id=len(partida.eventos) + 1,
                turno_numero=turno_actual,
                ronda=ronda_actual,
                actor_id=actor_id,
                tipo="MISIL",
                fecha=ts,
                casillas=[c.model_dump() for c in casillas_res_misil],
                barcos_hundidos=[b.model_dump() for b in barcos_hundidos_misil],
                duracion_turno_segundos=duracion_cierre,
            )
        )
        resultado_dto = ResultadoAtaqueDetalle(
            tipo="MISIL",
            casillas=casillas_res_misil,
            barcosHundidos=barcos_hundidos_misil,
        )

    elif isinstance(accion, Cierre):
        # TERMINAR_TURNO solo se admite tras una acción válida del turno (puntos_restantes < 2)
        if partida.puntos_restantes >= PUNTOS_POR_TURNO:
            raise AppError(
                status_code=409,
                codigo="CIERRE_TURNO_INVALIDO",
                mensaje="TERMINAR_TURNO solo se permite después de consumir al menos un punto en el turno.",
            )

        atacante.acciones_ejecutadas += 1
        duracion_cierre = _cerrar_turno_actual(partida, ts)
        _abrir_siguiente_turno(partida, ts)

        partida.eventos.append(
            EventoDominio(
                evento_id=len(partida.eventos) + 1,
                turno_numero=turno_actual,
                ronda=ronda_actual,
                actor_id=actor_id,
                tipo="TERMINAR_TURNO",
                fecha=ts,
                duracion_turno_segundos=duracion_cierre,
            )
        )
        resultado_dto = ResultadoCierreDetalle(tipo="TERMINAR_TURNO", cierraTurno=True)
    else:
        raise AppError(
            status_code=422,
            codigo="TIPO_ACCION_INVALIDO",
            mensaje="Tipo de acción no soportado.",
        )

    partida.revision += 1
    return resultado_dto


def construir_vista_privada(partida: PartidaDominio, solicitante_id: str) -> VistaPartida:
    """
    Construye específicamente para el solicitante su VistaPartida (Sección 17 y 18).
    Nunca expone posiciones intactas de la flota rival ni los sonares del rival.
    """
    if not partida.es_participante(solicitante_id):
        raise AppError(
            status_code=403,
            codigo="NO_PARTICIPANTE",
            mensaje="La cuenta autenticada no pertenece a esta partida.",
        )

    yo_estado = partida.jugadores[solicitante_id]
    rival_id = partida.obtener_rival_id(solicitante_id)
    rival_estado = partida.jugadores[rival_id] if rival_id else None

    # Construir matriz 10x10 de tableroPropio:
    # ~ agua no atacada, B segmento intacto, O agua atacada, X segmento dañado, H segmento de barco hundido
    matriz_propia = [["~" for _ in range(TAMANO_TABLERO)] for _ in range(TAMANO_TABLERO)]
    for barco in yo_estado.barcos:
        for c in barco.casillas:
            f, col = coord_a_indices(c)
            if barco.hundido:
                matriz_propia[f][col] = "H"
            elif c in barco.impactos:
                matriz_propia[f][col] = "X"
            else:
                matriz_propia[f][col] = "B"

    if rival_estado is not None:
        for coord_atacada, res in rival_estado.casillas_atacadas.items():
            f, col = coord_a_indices(coord_atacada)
            if res == "AGUA":
                matriz_propia[f][col] = "O"
            elif res == "IMPACTO":
                # Si el barco se hundió después, ya tiene 'H'
                if matriz_propia[f][col] != "H":
                    matriz_propia[f][col] = "X"
            elif res == "HUNDIDO":
                matriz_propia[f][col] = "H"

    tablero_propio_strs = ["".join(fila) for fila in matriz_propia]

    # Construir matriz 10x10 de tableroAtaques:
    # ? desconocido, O agua atacada, X impacto, H segmento de barco hundido
    matriz_ataques = [["?" for _ in range(TAMANO_TABLERO)] for _ in range(TAMANO_TABLERO)]
    for coord_atacada, res in yo_estado.casillas_atacadas.items():
        f, col = coord_a_indices(coord_atacada)
        if res == "AGUA":
            matriz_ataques[f][col] = "O"
        elif res == "IMPACTO":
            matriz_ataques[f][col] = "X"
        elif res == "HUNDIDO":
            matriz_ataques[f][col] = "H"

    tablero_ataques_strs = ["".join(fila) for fila in matriz_ataques]

    barcos_propios_dto = [
        BarcoPropioVista(
            tipo=b.tipo,  # type: ignore[arg-type]
            casillas=list(b.casillas),
            impactos=list(b.impactos),
            hundido=b.hundido,
        )
        for b in yo_estado.barcos
    ]

    barcos_enemigos_hundidos_dto: list[BarcoEnemigoHundidoVista] = []
    rival_vista_dto: Optional[RivalVista] = None
    if rival_estado is not None:
        for b_enemigo in rival_estado.barcos:
            if b_enemigo.hundido:
                barcos_enemigos_hundidos_dto.append(
                    BarcoEnemigoHundidoVista(
                        tipo=b_enemigo.tipo,  # type: ignore[arg-type]
                        casillas=list(b_enemigo.casillas),
                    )
                )
        rival_vista_dto = RivalVista(
            jugadorId=rival_estado.jugador_id,
            alias=rival_estado.alias,
            barcosHundidos=len(barcos_enemigos_hundidos_dto),
        )

    participantes_dto = [
        ParticipanteResumen(
            jugadorId=pid,
            alias=partida.jugadores[pid].alias,
        )
        for pid in partida.participantes_ids
    ]
    orden_dto = [
        ParticipanteResumen(
            jugadorId=pid,
            alias=partida.jugadores[pid].alias,
        )
        for pid in partida.orden_ids
    ]

    sonares_propios_dto = [
        SonarPropioVista(
            centro=s.centro,
            segmentosIntactos=s.segmentos_intactos,
            turnoNumero=s.turno_numero,
            fecha=s.fecha,
        )
        for s in yo_estado.sonares_propios
    ]

    return VistaPartida(
        partidaId=partida.partida_id,
        estado=partida.estado,  # type: ignore[arg-type]
        revision=partida.revision,
        modo=MODO_JUEGO,  # type: ignore[arg-type]
        tamano=TAMANO_TABLERO,
        participantes=participantes_dto,
        orden=orden_dto,
        turnoNumero=partida.turno_numero,
        ronda=partida.ronda,
        jugadorActualId=partida.jugador_actual_id,
        puntosRestantes=partida.puntos_restantes,
        inicioTurno=partida.inicio_turno,
        yo=YoVista(
            jugadorId=yo_estado.jugador_id,
            alias=yo_estado.alias,
            sonaresRestantes=yo_estado.sonares_restantes,
            misilesRestantes=yo_estado.misiles_restantes,
            impactos=yo_estado.impactos_realizados,
            casillasAtacadas=yo_estado.cantidad_casillas_nuevas_atacadas,
        ),
        rival=rival_vista_dto,
        tableroPropio=tablero_propio_strs,
        tableroAtaques=tablero_ataques_strs,
        barcosPropios=barcos_propios_dto,
        barcosEnemigosHundidos=barcos_enemigos_hundidos_dto,
        sonaresPropios=sonares_propios_dto,
        ganadorId=partida.ganador_id,
    )


def construir_historial_filtrado(
    partida: PartidaDominio, solicitante_id: str
) -> list[EventoHistorialItem]:
    """
    Filtra el historial de eventos según las reglas de privacidad (Sección 18 y Anexo C):
    - Los disparos y misiles muestran las casillas atacadas y resultados a ambos participantes.
    - Para SONAR, el actor recibe centro y segmentosIntactos; el rival recibe solo tipo, actor, turno y fecha.
    - TERMINAR_TURNO no tiene coordenadas.
    """
    if not partida.es_participante(solicitante_id):
        raise AppError(
            status_code=403,
            codigo="NO_PARTICIPANTE",
            mensaje="La cuenta autenticada no pertenece a esta partida.",
        )

    eventos_filtrados: list[EventoHistorialItem] = []
    for ev in sorted(partida.eventos, key=lambda e: e.evento_id):
        if ev.tipo == "SONAR":
            if ev.actor_id == solicitante_id:
                eventos_filtrados.append(
                    EventoHistorialItem(
                        eventoId=ev.evento_id,
                        turnoNumero=ev.turno_numero,
                        ronda=ev.ronda,
                        actorId=ev.actor_id,
                        tipo="SONAR",
                        fecha=ev.fecha,
                        centro=ev.centro,
                        segmentosIntactos=ev.segmentos_intactos,
                        duracionTurnoSegundos=ev.duracion_turno_segundos,
                    )
                )
            else:
                eventos_filtrados.append(
                    EventoHistorialItem(
                        eventoId=ev.evento_id,
                        turnoNumero=ev.turno_numero,
                        ronda=ev.ronda,
                        actorId=ev.actor_id,
                        tipo="SONAR",
                        fecha=ev.fecha,
                        centro=None,
                        segmentosIntactos=None,
                        duracionTurnoSegundos=ev.duracion_turno_segundos,
                    )
                )
        elif ev.tipo in ("DISPARO", "MISIL"):
            casillas_dto = (
                [ResultadoCasillaItem(**c) for c in ev.casillas] if ev.casillas else []
            )
            hundidos_dto = (
                [BarcoEnemigoHundidoVista(**b) for b in ev.barcos_hundidos]
                if ev.barcos_hundidos
                else []
            )
            eventos_filtrados.append(
                EventoHistorialItem(
                    eventoId=ev.evento_id,
                    turnoNumero=ev.turno_numero,
                    ronda=ev.ronda,
                    actorId=ev.actor_id,
                    tipo=ev.tipo,  # type: ignore[arg-type]
                    fecha=ev.fecha,
                    casillas=casillas_dto,
                    barcosHundidos=hundidos_dto,
                    duracionTurnoSegundos=ev.duracion_turno_segundos,
                )
            )
        else:
            eventos_filtrados.append(
                EventoHistorialItem(
                    eventoId=ev.evento_id,
                    turnoNumero=ev.turno_numero,
                    ronda=ev.ronda,
                    actorId=ev.actor_id,
                    tipo="TERMINAR_TURNO",
                    fecha=ev.fecha,
                    duracionTurnoSegundos=ev.duracion_turno_segundos,
                )
            )
    return eventos_filtrados


def construir_resultado_final(
    partida: PartidaDominio, solicitante_id: str
) -> ResultadoPartidaRespuesta:
    """
    Construye el resumen final para GET /partidas/{id}/resultado (Anexo C).
    Si la partida no está FINALIZADA devuelve 409 PARTIDA_NO_FINALIZADA.
    La flota enemiga intacta permanece oculta incluso al finalizar.
    """
    if not partida.es_participante(solicitante_id):
        raise AppError(
            status_code=403,
            codigo="NO_PARTICIPANTE",
            mensaje="La cuenta autenticada no pertenece a esta partida.",
        )

    if partida.estado != "FINALIZADA" or not partida.ganador_id or not partida.finalizada_en:
        raise AppError(
            status_code=409,
            codigo="PARTIDA_NO_FINALIZADA",
            mensaje="El resultado final solo puede consultarse cuando la partida está FINALIZADA.",
        )

    resumenes: list[ResumenParticipanteFinal] = []
    for pid in partida.participantes_ids:
        j = partida.jugadores[pid]
        rival_id = partida.obtener_rival_id(pid)
        barcos_hundidos_por_j = (
            partida.jugadores[rival_id].contar_barcos_hundidos()
            if rival_id and rival_id in partida.jugadores
            else 0
        )
        impactos = j.impactos_realizados
        atacadas = j.cantidad_casillas_nuevas_atacadas
        resumenes.append(
            ResumenParticipanteFinal(
                jugadorId=j.jugador_id,
                alias=j.alias,
                turnosJugados=j.turnos_jugados,
                impactos=impactos,
                casillasAtacadas=atacadas,
                barcosHundidos=barcos_hundidos_por_j,
                precision=calcular_precision(impactos, atacadas),
            )
        )

    return ResultadoPartidaRespuesta(
        partidaId=partida.partida_id,
        estado="FINALIZADA",
        ganadorId=partida.ganador_id,
        finalizadaEn=partida.finalizada_en,
        participantes=resumenes,
    )
