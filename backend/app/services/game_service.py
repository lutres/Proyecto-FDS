"""Servicio de creación, ingreso, consulta, ejecución transaccional de acciones e inyección interna de fixtures."""

import random
import string
from typing import Any, Optional
import uuid
from app.config import (
    MISILES_INICIALES,
    MODO_JUEGO,
    PUNTOS_POR_TURNO,
    SONARES_INICIALES,
    TAMANO_TABLERO,
)
from app.domain.fleet_generator import (
    construir_flota_desde_fixture,
    generar_flota_aleatoria,
)
from app.domain.game_engine import (
    construir_historial_filtrado,
    construir_resultado_final,
    construir_vista_privada,
    ejecutar_accion_dominio,
    utc_now_iso,
)
from app.domain.models import (
    BarcoDominio,
    EstadoJugadorPartida,
    PartidaDominio,
    RegistroTurno,
)
from app.exceptions import AppError
from app.repositories.database import (
    actualizar_partida_en_tx,
    buscar_solicitud_idempotente,
    cargar_partida_por_codigo,
    cargar_partida_por_id,
    guardar_solicitud_idempotente,
    insertar_partida_en_tx,
    listar_partidas_de_jugador,
    normalizar_cuerpo_json,
    obtener_conexion,
    transaccion_escritura,
)
from app.schemas import (
    Accion,
    CrearPartidaSolicitud,
    HistorialRespuesta,
    JugadorPublico,
    ListaPartidasRespuesta,
    PartidaCreadaRespuesta,
    ParticipanteResumen,
    RespuestaAccion,
    ResultadoPartidaRespuesta,
    ResumenPartidaItem,
    UnirsePartidaSolicitud,
    VistaPartida,
)

CARACTERES_CODIGO = string.ascii_uppercase + string.digits

# Soporte interno exclusivo para pruebas automatizadas del backend (Sección 5 y 11).
# Nunca se expone en endpoints públicos ni respuestas JSON.
_CONFIG_PRUEBAS_INTERNAS: dict[str, Any] = {
    "seed": None,
    "flota_creador_fixture": None,
    "flota_invitado_fixture": None,
    "primer_jugador_fijo": None,  # "creador" | "invitado" | jugadorId
}


def configurar_fixture_pruebas(
    seed: Optional[int] = None,
    flota_creador_fixture: Optional[list[dict[str, object]]] = None,
    flota_invitado_fixture: Optional[list[dict[str, object]]] = None,
    primer_jugador_fijo: Optional[str] = None,
) -> None:
    """Permite a las pruebas automatizadas de Python inyectar una semilla o fixture conocido."""
    _CONFIG_PRUEBAS_INTERNAS["seed"] = seed
    _CONFIG_PRUEBAS_INTERNAS["flota_creador_fixture"] = flota_creador_fixture
    _CONFIG_PRUEBAS_INTERNAS["flota_invitado_fixture"] = flota_invitado_fixture
    _CONFIG_PRUEBAS_INTERNAS["primer_jugador_fijo"] = primer_jugador_fijo


def limpiar_fixture_pruebas() -> None:
    """Restablece la configuración de sorteo aleatorio normal."""
    _CONFIG_PRUEBAS_INTERNAS["seed"] = None
    _CONFIG_PRUEBAS_INTERNAS["flota_creador_fixture"] = None
    _CONFIG_PRUEBAS_INTERNAS["flota_invitado_fixture"] = None
    _CONFIG_PRUEBAS_INTERNAS["primer_jugador_fijo"] = None


def _generar_codigo_unico(conn: Any, rng: Optional[random.Random] = None) -> str:
    """Genera un código aleatorio de 6 caracteres A-Z o 0-9 único en la base de datos."""
    gen = rng if rng is not None else random.Random()
    for _ in range(200):
        codigo = "".join(gen.choices(CARACTERES_CODIGO, k=6))
        cur = conn.execute("SELECT 1 FROM partidas WHERE codigo = ?;", (codigo,))
        if cur.fetchone() is None:
            return codigo
    raise AppError(
        status_code=503,
        codigo="GENERACION_FALLIDA",
        mensaje="No fue posible generar un código de ingreso único.",
    )


def _obtener_flota_para_rol(es_creador: bool) -> list[BarcoDominio]:
    """Obtiene la flota para creador o invitado (aleatoria normal, con semilla de prueba o fixture de prueba)."""
    clave_fixture = "flota_creador_fixture" if es_creador else "flota_invitado_fixture"
    fixture_def = _CONFIG_PRUEBAS_INTERNAS.get(clave_fixture)
    if fixture_def is not None:
        return construir_flota_desde_fixture(fixture_def)

    semilla = _CONFIG_PRUEBAS_INTERNAS.get("seed")
    if semilla is not None:
        # Si hay semilla, desplazamos en +1 para el invitado de modo que sean reproducibles pero independientes
        offset = 0 if es_creador else 100003
        rng = random.Random(int(semilla) + offset)
        return generar_flota_aleatoria(rng=rng)

    return generar_flota_aleatoria()


def crear_nueva_partida(
    creador: JugadorPublico,
    solicitud: CrearPartidaSolicitud,
) -> PartidaCreadaRespuesta:
    """
    Crea una partida en estado ESPERANDO_JUGADOR con revision=0 (Sección 16 y 21).
    Soporta idempotencia mediante requestId.
    """
    alcance = "POST /api/v1/partidas"
    request_id_str = str(solicitud.requestId)
    cuerpo_norm = normalizar_cuerpo_json({"requestId": request_id_str})

    with transaccion_escritura() as conn:
        existente = buscar_solicitud_idempotente(
            conn=conn,
            actor_id=creador.jugadorId,
            alcance=alcance,
            request_id=request_id_str,
            cuerpo_normalizado=cuerpo_norm,
        )
        if existente is not None:
            _, resp_dict = existente
            return PartidaCreadaRespuesta(**resp_dict)

        flota_creador = _obtener_flota_para_rol(es_creador=True)
        codigo = _generar_codigo_unico(conn)
        partida_id = f"BN-{uuid.uuid4().hex[:6].upper()}"
        ahora = utc_now_iso()

        estado_creador = EstadoJugadorPartida(
            jugador_id=creador.jugadorId,
            alias=creador.alias,
            barcos=flota_creador,
            sonares_restantes=SONARES_INICIALES,
            misiles_restantes=MISILES_INICIALES,
        )

        partida = PartidaDominio(
            partida_id=partida_id,
            codigo=codigo,
            estado="ESPERANDO_JUGADOR",
            revision=0,
            modo=MODO_JUEGO,
            tamano=TAMANO_TABLERO,
            creador_id=creador.jugadorId,
            invitado_id=None,
            participantes_ids=[creador.jugadorId],
            orden_ids=[],
            turno_numero=0,
            ronda=0,
            jugador_actual_id=None,
            puntos_restantes=0,
            inicio_turno=None,
            ganador_id=None,
            creada_en=ahora,
            finalizada_en=None,
            jugadores={creador.jugadorId: estado_creador},
            eventos=[],
            turnos_historial=[],
        )

        insertar_partida_en_tx(conn, partida)

        respuesta = PartidaCreadaRespuesta(
            partidaId=partida.partida_id,
            codigo=partida.codigo,
            estado="ESPERANDO_JUGADOR",
            revision=0,
            modo="TACTICO",
            tamano=TAMANO_TABLERO,
            creadorId=creador.jugadorId,
        )
        guardar_solicitud_idempotente(
            conn=conn,
            actor_id=creador.jugadorId,
            alcance=alcance,
            request_id=request_id_str,
            cuerpo_normalizado=cuerpo_norm,
            status_code=201,
            respuesta_dict=respuesta.model_dump(mode="json"),
            creada_en=ahora,
        )
        return respuesta


def unirse_a_partida(
    invitado: JugadorPublico,
    solicitud: UnirsePartidaSolicitud,
) -> VistaPartida:
    """
    Permite a un segundo jugador unirse mediante código único (Sección 12, 16 y 21):
    - Si el código no existe -> 404 CODIGO_NO_ENCONTRADO.
    - Si quien intenta unirse es el creador o ya hay 2 jugadores -> 409 INGRESO_NO_PERMITIDO.
    - Genera la segunda flota, sortea quién empieza, abre el turno 1 (ronda 1, 2 puntos)
      y cambia a EN_CURSO con revision=1 en una única transacción.
    """
    alcance = "POST /api/v1/partidas/unirse"
    request_id_str = str(solicitud.requestId)
    codigo_limpio = solicitud.codigo.strip().upper()
    cuerpo_norm = normalizar_cuerpo_json(
        {"requestId": request_id_str, "codigo": codigo_limpio}
    )

    with transaccion_escritura() as conn:
        existente = buscar_solicitud_idempotente(
            conn=conn,
            actor_id=invitado.jugadorId,
            alcance=alcance,
            request_id=request_id_str,
            cuerpo_normalizado=cuerpo_norm,
        )
        if existente is not None:
            _, resp_dict = existente
            return VistaPartida(**resp_dict)

        partida = cargar_partida_por_codigo(conn, codigo_limpio)
        if partida is None:
            raise AppError(
                status_code=404,
                codigo="CODIGO_NO_ENCONTRADO",
                mensaje=f"No existe ninguna partida con el código '{codigo_limpio}'.",
            )

        if partida.creador_id == invitado.jugadorId:
            raise AppError(
                status_code=409,
                codigo="INGRESO_NO_PERMITIDO",
                mensaje="El creador de la partida no puede unirse como segundo participante.",
            )

        if partida.estado != "ESPERANDO_JUGADOR" or len(partida.participantes_ids) >= 2:
            raise AppError(
                status_code=409,
                codigo="INGRESO_NO_PERMITIDO",
                mensaje="La partida ya cuenta con dos participantes o no admite ingresos.",
            )

        # Generar la segunda flota antes de ocupar el segundo puesto (si falla con 503, la transacción hace rollback)
        flota_invitado = _obtener_flota_para_rol(es_creador=False)
        ahora = utc_now_iso()

        estado_invitado = EstadoJugadorPartida(
            jugador_id=invitado.jugadorId,
            alias=invitado.alias,
            barcos=flota_invitado,
            sonares_restantes=SONARES_INICIALES,
            misiles_restantes=MISILES_INICIALES,
        )

        partida.invitado_id = invitado.jugadorId
        partida.participantes_ids.append(invitado.jugadorId)
        partida.jugadores[invitado.jugadorId] = estado_invitado

        # Sortear orden del primer turno (o respetar fixture interna de pruebas)
        forzado = _CONFIG_PRUEBAS_INTERNAS.get("primer_jugador_fijo")
        if forzado in ("creador", partida.creador_id):
            orden = [partida.creador_id, invitado.jugadorId]
        elif forzado in ("invitado", invitado.jugadorId):
            orden = [invitado.jugadorId, partida.creador_id]
        else:
            semilla = _CONFIG_PRUEBAS_INTERNAS.get("seed")
            rng = random.Random(semilla) if semilla is not None else random.Random()
            orden = [partida.creador_id, invitado.jugadorId]
            rng.shuffle(orden)

        partida.orden_ids = orden
        partida.estado = "EN_CURSO"
        partida.revision = 1
        partida.turno_numero = 1
        partida.ronda = 1
        partida.jugador_actual_id = orden[0]
        partida.puntos_restantes = PUNTOS_POR_TURNO
        partida.inicio_turno = ahora
        partida.turnos_historial.append(
            RegistroTurno(
                turno_numero=1,
                ronda=1,
                jugador_id=orden[0],
                inicio_utc=ahora,
            )
        )

        actualizar_partida_en_tx(conn, partida)

        vista_invitado = construir_vista_privada(partida, invitado.jugadorId)
        guardar_solicitud_idempotente(
            conn=conn,
            actor_id=invitado.jugadorId,
            alcance=alcance,
            request_id=request_id_str,
            cuerpo_normalizado=cuerpo_norm,
            status_code=200,
            respuesta_dict=vista_invitado.model_dump(mode="json"),
            creada_en=ahora,
        )
        return vista_invitado


def listar_partidas_usuario(
    jugador: JugadorPublico,
    estado_filtro: Optional[str] = None,
) -> ListaPartidasRespuesta:
    """
    Lista únicamente las partidas donde participa el usuario autenticado (Sección 14 y Anexo C).
    Solo el creador recibe el código de ingreso mientras la partida está en ESPERANDO_JUGADOR.
    """
    if estado_filtro is not None and estado_filtro not in (
        "ESPERANDO_JUGADOR",
        "EN_CURSO",
        "FINALIZADA",
    ):
        raise AppError(
            status_code=422,
            codigo="FILTRO_ESTADO_INVALIDO",
            mensaje="El filtro estado debe ser ESPERANDO_JUGADOR, EN_CURSO o FINALIZADA.",
        )

    conn = obtener_conexion()
    try:
        partidas = listar_partidas_de_jugador(
            conn, jugador_id=jugador.jugadorId, filtro_estado=estado_filtro
        )
    finally:
        conn.close()

    items: list[ResumenPartidaItem] = []
    for p in partidas:
        participantes_dto = [
            ParticipanteResumen(jugadorId=pid, alias=p.jugadores[pid].alias)
            for pid in p.participantes_ids
        ]
        mostrar_codigo = (
            p.codigo
            if (p.estado == "ESPERANDO_JUGADOR" and p.creador_id == jugador.jugadorId)
            else None
        )
        items.append(
            ResumenPartidaItem(
                partidaId=p.partida_id,
                estado=p.estado,  # type: ignore[arg-type]
                modo="TACTICO",
                tamano=p.tamano,
                participantes=participantes_dto,
                turnoNumero=p.turno_numero,
                jugadorActualId=p.jugador_actual_id,
                revision=p.revision,
                creadaEn=p.creada_en,
                codigo=mostrar_codigo,
            )
        )

    return ListaPartidasRespuesta(partidas=items)


def consultar_vista_partida(partida_id: str, solicitante_id: str) -> VistaPartida:
    """Obtiene GET /api/v1/partidas/{id} verificando existencia (404) y pertenencia (403)."""
    conn = obtener_conexion()
    try:
        partida = cargar_partida_por_id(conn, partida_id)
    finally:
        conn.close()

    if partida is None:
        raise AppError(
            status_code=404,
            codigo="PARTIDA_NO_ENCONTRADA",
            mensaje=f"La partida '{partida_id}' no existe.",
        )

    return construir_vista_privada(partida, solicitante_id)


def procesar_accion_partida(
    partida_id: str,
    actor: JugadorPublico,
    accion: Accion,
) -> RespuestaAccion:
    """
    Ejecuta el orden exacto de una mutación (Sección 21):
    1. Autenticar y validar esquema. Abrir transacción BEGIN IMMEDIATE.
    2. Buscar requestId para ese actor y alcance. Si coincide el cuerpo de una solicitud confirmada,
       devolver la respuesta guardada antes de comprobar revisión o turno actuales.
    3. Si el id ya se usó con otro cuerpo, devolver 409 REQUEST_ID_CONFLICTIVO.
    4. Comprobar pertenencia, estado, turno, revisión, presupuesto, coordenadas y recursos.
    5. Resolver la acción; actualizar daños, conteos, recursos, cierre de turno, ganador e historial.
    6. Guardar estado, nueva revisión y respuesta de idempotencia en la misma transacción; COMMIT y responder.
    """
    alcance = f"POST /api/v1/partidas/{partida_id}/acciones"
    request_id_str = str(accion.requestId)
    cuerpo_dict = accion.model_dump(mode="json")
    cuerpo_norm = normalizar_cuerpo_json(cuerpo_dict)

    with transaccion_escritura() as conn:
        # Paso 2 y 3: Comprobar idempotencia antes de revisar revisión o turno actual
        existente = buscar_solicitud_idempotente(
            conn=conn,
            actor_id=actor.jugadorId,
            alcance=alcance,
            request_id=request_id_str,
            cuerpo_normalizado=cuerpo_norm,
        )
        if existente is not None:
            _, resp_guardada = existente
            return RespuestaAccion(**resp_guardada)

        partida = cargar_partida_por_id(conn, partida_id)
        if partida is None:
            raise AppError(
                status_code=404,
                codigo="PARTIDA_NO_ENCONTRADA",
                mensaje=f"La partida '{partida_id}' no existe.",
            )

        # Paso 4 y 5: Validar pertenencia, estado, turno, revisión, coordenadas y recursos; resolver acción
        ahora = utc_now_iso()
        detalle_resultado = ejecutar_accion_dominio(
            partida=partida,
            actor_id=actor.jugadorId,
            accion=accion,
            ahora_utc=ahora,
        )

        vista_actualizada = construir_vista_privada(partida, actor.jugadorId)
        respuesta = RespuestaAccion(
            requestId=accion.requestId,
            revision=partida.revision,
            resultado=detalle_resultado,
            vista=vista_actualizada,
        )

        # Paso 6: Guardar nuevo estado, nueva revisión y respuesta de idempotencia en la misma transacción
        actualizar_partida_en_tx(conn, partida)
        guardar_solicitud_idempotente(
            conn=conn,
            actor_id=actor.jugadorId,
            alcance=alcance,
            request_id=request_id_str,
            cuerpo_normalizado=cuerpo_norm,
            status_code=200,
            respuesta_dict=respuesta.model_dump(mode="json"),
            creada_en=ahora,
        )
        return respuesta


def consultar_historial_partida(
    partida_id: str, solicitante_id: str
) -> HistorialRespuesta:
    """Obtiene GET /api/v1/partidas/{id}/historial filtrado por participante."""
    conn = obtener_conexion()
    try:
        partida = cargar_partida_por_id(conn, partida_id)
    finally:
        conn.close()

    if partida is None:
        raise AppError(
            status_code=404,
            codigo="PARTIDA_NO_ENCONTRADA",
            mensaje=f"La partida '{partida_id}' no existe.",
        )

    eventos = construir_historial_filtrado(partida, solicitante_id)
    return HistorialRespuesta(partidaId=partida.partida_id, eventos=eventos)


def consultar_resultado_partida(
    partida_id: str, solicitante_id: str
) -> ResultadoPartidaRespuesta:
    """Obtiene GET /api/v1/partidas/{id}/resultado cuando la partida está FINALIZADA."""
    conn = obtener_conexion()
    try:
        partida = cargar_partida_por_id(conn, partida_id)
    finally:
        conn.close()

    if partida is None:
        raise AppError(
            status_code=404,
            codigo="PARTIDA_NO_ENCONTRADA",
            mensaje=f"La partida '{partida_id}' no existe.",
        )

    return construir_resultado_final(partida, solicitante_id)
