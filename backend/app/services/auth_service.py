"""Servicio de cuentas, sesiones con Argon2 (pwdlib) y tokens opacos con hash SHA-256 (Sección 8, 12 y 15)."""

from datetime import datetime, timedelta, timezone
import hashlib
import secrets
import sqlite3
import uuid
from pwdlib import PasswordHash
from app.config import VIGENCIA_SESION_SEGUNDOS
from app.domain.game_engine import calcular_precision, utc_now_iso
from app.exceptions import AppError
from app.repositories.database import (
    listar_partidas_de_jugador,
    obtener_conexion,
    transaccion_escritura,
)
from app.schemas import (
    EstadisticasJugador,
    JugadorPublico,
    LoginSolicitud,
    RegistroJugadorSolicitud,
    SesionRespuesta,
)

# Instancia recomendada de Argon2 mediante pwdlib
_password_hasher = PasswordHash.recommended()


def _hash_token(token_claro: str) -> str:
    """Calcula el hash SHA-256 hexadecimal de un token opaco."""
    return hashlib.sha256(token_claro.encode("utf-8")).hexdigest()


def normalizar_alias(alias: str) -> str:
    """Normaliza el alias en minúsculas sin espacios laterales para comparación única."""
    return alias.strip().lower()


def registrar_jugador(solicitud: RegistroJugadorSolicitud) -> JugadorPublico:
    """
    Registra una nueva cuenta de jugador:
    - Normaliza alias para unicidad sin distinguir mayúsculas (409 ALIAS_REPETIDO).
    - Hashea la contraseña con Argon2 usando pwdlib.PasswordHash.recommended().
    - Devuelve JugadorPublico sin hash ni contraseña.
    """
    nombre_limpio = solicitud.nombre.strip()
    if not nombre_limpio:
        raise AppError(
            status_code=422,
            codigo="NOMBRE_INVALIDO",
            mensaje="El nombre no puede estar vacío.",
        )

    alias_original = solicitud.alias.strip()
    alias_norm = normalizar_alias(alias_original)
    password_hash = _password_hasher.hash(solicitud.password)
    ahora = utc_now_iso()
    jugador_id = f"J-{uuid.uuid4().hex[:8].upper()}"

    with transaccion_escritura() as conn:
        cur = conn.execute(
            "SELECT id FROM jugadores WHERE alias_normalizado = ?;",
            (alias_norm,),
        )
        if cur.fetchone() is not None:
            raise AppError(
                status_code=409,
                codigo="ALIAS_REPETIDO",
                mensaje=f"El alias '{alias_original}' ya está registrado.",
            )

        try:
            conn.execute(
                """
                INSERT INTO jugadores (id, nombre, alias_normalizado, alias_original, password_hash, creado_en)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (jugador_id, nombre_limpio, alias_norm, alias_original, password_hash, ahora),
            )
        except sqlite3.IntegrityError as exc:
            raise AppError(
                status_code=409,
                codigo="ALIAS_REPETIDO",
                mensaje=f"El alias '{alias_original}' ya está registrado.",
            ) from exc

    return JugadorPublico(
        jugadorId=jugador_id,
        nombre=nombre_limpio,
        alias=alias_original,
    )


def iniciar_sesion(solicitud: LoginSolicitud) -> SesionRespuesta:
    """
    Verifica credenciales mediante Argon2 y emite un token opaco aleatorio con vigencia de 12 horas.
    En SQLite se almacena únicamente el hash SHA-256 del token y su vencimiento UTC.
    """
    alias_norm = normalizar_alias(solicitud.alias)

    conn = obtener_conexion()
    try:
        cur = conn.execute(
            """
            SELECT id, nombre, alias_original, password_hash
            FROM jugadores
            WHERE alias_normalizado = ?;
            """,
            (alias_norm,),
        )
        fila = cur.fetchone()
    finally:
        conn.close()

    if fila is None:
        raise AppError(
            status_code=401,
            codigo="NO_AUTENTICADO",
            mensaje="Alias o contraseña incorrectos.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        es_valida = _password_hasher.verify(solicitud.password, fila["password_hash"])
    except Exception:
        es_valida = False

    if not es_valida:
        raise AppError(
            status_code=401,
            codigo="NO_AUTENTICADO",
            mensaje="Alias o contraseña incorrectos.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_opaco = secrets.token_urlsafe(32)
    token_hash = _hash_token(token_opaco)
    ahora_dt = datetime.now(timezone.utc)
    vence_dt = ahora_dt + timedelta(seconds=VIGENCIA_SESION_SEGUNDOS)
    creada_iso = ahora_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    vence_iso = vence_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    with transaccion_escritura() as tx_conn:
        tx_conn.execute(
            """
            INSERT INTO sesiones (token_hash, jugador_id, creada_en, vence_en, activa)
            VALUES (?, ?, ?, ?, 1);
            """,
            (token_hash, fila["id"], creada_iso, vence_iso),
        )

    jugador_dto = JugadorPublico(
        jugadorId=fila["id"],
        nombre=fila["nombre"],
        alias=fila["alias_original"],
    )
    return SesionRespuesta(
        token=token_opaco,
        tipo="Bearer",
        expiraEnSegundos=VIGENCIA_SESION_SEGUNDOS,
        jugador=jugador_dto,
    )


def validar_token_sesion(token_claro: str) -> JugadorPublico:
    """
    Valida el token Bearer contra su hash SHA-256 en la tabla sesiones y comprueba que esté activo y no vencido.
    Si es inválido o venció, produce 401 NO_AUTENTICADO con WWW-Authenticate: Bearer.
    """
    if not token_claro or not token_claro.strip():
        raise AppError(
            status_code=401,
            codigo="NO_AUTENTICADO",
            mensaje="Se requiere autenticación mediante Bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_hash = _hash_token(token_claro.strip())
    conn = obtener_conexion()
    try:
        cur = conn.execute(
            """
            SELECT s.vence_en, s.activa, j.id, j.nombre, j.alias_original
            FROM sesiones s
            JOIN jugadores j ON j.id = s.jugador_id
            WHERE s.token_hash = ?;
            """,
            (token_hash,),
        )
        fila = cur.fetchone()
    finally:
        conn.close()

    if fila is None or int(fila["activa"]) != 1:
        raise AppError(
            status_code=401,
            codigo="NO_AUTENTICADO",
            mensaje="Token de sesión inválido o sesión cerrada.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    vence_dt = datetime.fromisoformat(str(fila["vence_en"]).replace("Z", "+00:00"))
    ahora_dt = datetime.now(timezone.utc)
    if ahora_dt >= vence_dt:
        raise AppError(
            status_code=401,
            codigo="NO_AUTENTICADO",
            mensaje="El token de sesión ha expirado. Inicie sesión nuevamente.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return JugadorPublico(
        jugadorId=fila["id"],
        nombre=fila["nombre"],
        alias=fila["alias_original"],
    )


def cerrar_sesion_actual(token_claro: str) -> None:
    """Invalida únicamente la sesión asociada al token utilizado (DELETE /sesiones/actual)."""
    token_hash = _hash_token(token_claro.strip())
    with transaccion_escritura() as conn:
        conn.execute(
            "UPDATE sesiones SET activa = 0 WHERE token_hash = ?;",
            (token_hash,),
        )


def obtener_estadisticas_jugador(jugador_id: str) -> EstadisticasJugador:
    """
    Calcula las estadísticas personales sobre partidas FINALIZADAS únicas del jugador (Sección 9 y Anexo C):
    - partidasFinalizadas, victorias, derrotas, impactos, casillasAtacadas y precision.
    - La precisión se calcula sobre los totales (100 * impactos / casillasAtacadas, redondeado a 2 decimales),
      no promediando porcentajes.
    """
    conn = obtener_conexion()
    try:
        partidas_finalizadas = listar_partidas_de_jugador(
            conn, jugador_id=jugador_id, filtro_estado="FINALIZADA"
        )
    finally:
        conn.close()

    vistas_ids: set[str] = set()
    total_finalizadas = 0
    victorias = 0
    derrotas = 0
    impactos_totales = 0
    casillas_atacadas_totales = 0

    for p in partidas_finalizadas:
        if p.partida_id in vistas_ids or p.estado != "FINALIZADA":
            continue
        if jugador_id not in p.jugadores:
            continue
        vistas_ids.add(p.partida_id)
        total_finalizadas += 1
        if p.ganador_id == jugador_id:
            victorias += 1
        else:
            derrotas += 1

        estado_j = p.jugadores[jugador_id]
        impactos_totales += estado_j.impactos_realizados
        casillas_atacadas_totales += estado_j.cantidad_casillas_nuevas_atacadas

    return EstadisticasJugador(
        jugadorId=jugador_id,
        partidasFinalizadas=total_finalizadas,
        victorias=victorias,
        derrotas=derrotas,
        impactos=impactos_totales,
        casillasAtacadas=casillas_atacadas_totales,
        precision=calcular_precision(impactos_totales, casillas_atacadas_totales),
    )
