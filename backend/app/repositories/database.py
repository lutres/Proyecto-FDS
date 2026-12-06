"""Repositorio SQLite con conexión por operación, BEGIN IMMEDIATE, control de concurrencia e idempotencia."""

from contextlib import contextmanager
import json
import sqlite3
from typing import Any, Iterator, Optional
from app.config import obtener_ruta_db
from app.domain.models import PartidaDominio
from app.exceptions import AppError


def obtener_conexion() -> sqlite3.Connection:
    """
    Crea una nueva conexión SQLite por operación (no compartida entre hilos),
    con foreign_keys activadas y timeout de 10 segundos.
    """
    ruta_db = obtener_ruta_db()
    try:
        ruta_db.parent.mkdir(parents=True, exist_ok=True)
        # isolation_level=None nos permite gestionar explícitamente BEGIN IMMEDIATE / COMMIT / ROLLBACK
        conn = sqlite3.connect(str(ruta_db), timeout=10.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn
    except sqlite3.Error as exc:
        raise AppError(
            status_code=503,
            codigo="PERSISTENCIA_NO_DISPONIBLE",
            mensaje="No se pudo conectar con la base de datos SQLite.",
        ) from exc


def inicializar_base_datos() -> None:
    """Inicializa las tablas si no existen al arrancar el servidor, sin borrar datos previos."""
    conn = obtener_conexion()
    try:
        conn.execute("BEGIN IMMEDIATE;")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS jugadores (
                id TEXT PRIMARY KEY,
                nombre TEXT NOT NULL,
                alias_normalizado TEXT NOT NULL UNIQUE,
                alias_original TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                creado_en TEXT NOT NULL
            );
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sesiones (
                token_hash TEXT PRIMARY KEY,
                jugador_id TEXT NOT NULL,
                creada_en TEXT NOT NULL,
                vence_en TEXT NOT NULL,
                activa INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY (jugador_id) REFERENCES jugadores(id)
            );
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS partidas (
                id TEXT PRIMARY KEY,
                codigo TEXT NOT NULL UNIQUE,
                creador_id TEXT NOT NULL,
                invitado_id TEXT,
                estado TEXT NOT NULL,
                revision INTEGER NOT NULL,
                estado_json TEXT NOT NULL,
                creada_en TEXT NOT NULL,
                finalizada_en TEXT,
                FOREIGN KEY (creador_id) REFERENCES jugadores(id),
                FOREIGN KEY (invitado_id) REFERENCES jugadores(id)
            );
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_partidas_creador ON partidas(creador_id);
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_partidas_invitado ON partidas(invitado_id);
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS solicitudes (
                actor_id TEXT NOT NULL,
                alcance TEXT NOT NULL,
                request_id TEXT NOT NULL,
                cuerpo_normalizado TEXT NOT NULL,
                status_code INTEGER NOT NULL,
                respuesta_json TEXT NOT NULL,
                creada_en TEXT NOT NULL,
                PRIMARY KEY (actor_id, alcance, request_id)
            );
            """
        )
        conn.execute("COMMIT;")
    except sqlite3.Error as exc:
        try:
            conn.execute("ROLLBACK;")
        except sqlite3.Error:
            pass
        raise AppError(
            status_code=503,
            codigo="PERSISTENCIA_NO_DISPONIBLE",
            mensaje="Error inicializando las tablas de persistencia SQLite.",
        ) from exc
    finally:
        conn.close()


def verificar_salud_db() -> bool:
    """Comprueba que la base inicializada exista y permita consultar la tabla jugadores."""
    conn = obtener_conexion()
    try:
        cur = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='jugadores';"
        )
        fila = cur.fetchone()
        if fila is None:
            raise AppError(
                status_code=503,
                codigo="PERSISTENCIA_NO_DISPONIBLE",
                mensaje="La base de datos no está inicializada.",
            )
        conn.execute("SELECT COUNT(1) FROM jugadores;").fetchone()
        return True
    except sqlite3.Error as exc:
        raise AppError(
            status_code=503,
            codigo="PERSISTENCIA_NO_DISPONIBLE",
            mensaje="El repositorio no puede acceder a la base de datos.",
        ) from exc
    finally:
        conn.close()


@contextmanager
def transaccion_escritura() -> Iterator[sqlite3.Connection]:
    """
    Context manager para abrir una transacción de escritura con BEGIN IMMEDIATE.
    Confirma con COMMIT al terminar el bloque o revierte con ROLLBACK ante cualquier excepción.
    """
    conn = obtener_conexion()
    try:
        conn.execute("BEGIN IMMEDIATE;")
        yield conn
        conn.execute("COMMIT;")
    except AppError:
        try:
            conn.execute("ROLLBACK;")
        except sqlite3.Error:
            pass
        raise
    except sqlite3.Error as exc:
        try:
            conn.execute("ROLLBACK;")
        except sqlite3.Error:
            pass
        raise AppError(
            status_code=503,
            codigo="PERSISTENCIA_NO_DISPONIBLE",
            mensaje="Error de persistencia durante la transacción SQLite.",
        ) from exc
    except Exception:
        try:
            conn.execute("ROLLBACK;")
        except sqlite3.Error:
            pass
        raise
    finally:
        conn.close()


def normalizar_cuerpo_json(payload: dict[str, Any]) -> str:
    """Serializa el diccionario JSON ignorando el orden de las claves pero conservando todos los valores."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def buscar_solicitud_idempotente(
    conn: sqlite3.Connection,
    actor_id: str,
    alcance: str,
    request_id: str,
    cuerpo_normalizado: str,
) -> Optional[tuple[int, dict[str, Any]]]:
    """
    Paso 2 y 3 del orden de una mutación (Sección 21):
    Busca requestId para ese actor y alcance.
    - Si existe y coincide el cuerpo normalizado, devuelve (status_code, respuesta_dict).
    - Si existe con otro cuerpo, lanza 409 REQUEST_ID_CONFLICTIVO.
    - Si no existe, devuelve None.
    """
    cur = conn.execute(
        """
        SELECT cuerpo_normalizado, status_code, respuesta_json
        FROM solicitudes
        WHERE actor_id = ? AND alcance = ? AND request_id = ?;
        """,
        (actor_id, alcance, request_id),
    )
    fila = cur.fetchone()
    if fila is None:
        return None

    if fila["cuerpo_normalizado"] != cuerpo_normalizado:
        raise AppError(
            status_code=409,
            codigo="REQUEST_ID_CONFLICTIVO",
            mensaje="El requestId ya fue utilizado con un cuerpo de solicitud diferente.",
        )

    return int(fila["status_code"]), json.loads(fila["respuesta_json"])


def guardar_solicitud_idempotente(
    conn: sqlite3.Connection,
    actor_id: str,
    alcance: str,
    request_id: str,
    cuerpo_normalizado: str,
    status_code: int,
    respuesta_dict: dict[str, Any],
    creada_en: str,
) -> None:
    """Guarda la respuesta confirmada de una operación mutadora dentro de la misma transacción."""
    conn.execute(
        """
        INSERT INTO solicitudes (
            actor_id, alcance, request_id, cuerpo_normalizado, status_code, respuesta_json, creada_en
        ) VALUES (?, ?, ?, ?, ?, ?, ?);
        """,
        (
            actor_id,
            alcance,
            request_id,
            cuerpo_normalizado,
            status_code,
            json.dumps(respuesta_dict, ensure_ascii=False),
            creada_en,
        ),
    )


def insertar_partida_en_tx(conn: sqlite3.Connection, partida: PartidaDominio) -> None:
    """Inserta una nueva partida dentro de una transacción activa."""
    estado_str = json.dumps(partida.to_json_dict(), ensure_ascii=False)
    conn.execute(
        """
        INSERT INTO partidas (
            id, codigo, creador_id, invitado_id, estado, revision, estado_json, creada_en, finalizada_en
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            partida.partida_id,
            partida.codigo,
            partida.creador_id,
            partida.invitado_id,
            partida.estado,
            partida.revision,
            estado_str,
            partida.creada_en,
            partida.finalizada_en,
        ),
    )


def actualizar_partida_en_tx(conn: sqlite3.Connection, partida: PartidaDominio) -> None:
    """Actualiza de forma atómica el estado, revisión y JSON de una partida."""
    estado_str = json.dumps(partida.to_json_dict(), ensure_ascii=False)
    conn.execute(
        """
        UPDATE partidas
        SET invitado_id = ?,
            estado = ?,
            revision = ?,
            estado_json = ?,
            finalizada_en = ?
        WHERE id = ?;
        """,
        (
            partida.invitado_id,
            partida.estado,
            partida.revision,
            estado_str,
            partida.finalizada_en,
            partida.partida_id,
        ),
    )


def cargar_partida_por_id(
    conn: sqlite3.Connection, partida_id: str
) -> Optional[PartidaDominio]:
    """Carga y reconstruye una PartidaDominio por su id."""
    cur = conn.execute(
        "SELECT estado_json FROM partidas WHERE id = ?;",
        (partida_id,),
    )
    fila = cur.fetchone()
    if fila is None:
        return None
    return PartidaDominio.from_json_dict(json.loads(fila["estado_json"]))


def cargar_partida_por_codigo(
    conn: sqlite3.Connection, codigo: str
) -> Optional[PartidaDominio]:
    """Carga y reconstruye una PartidaDominio por su código único de 6 caracteres."""
    cur = conn.execute(
        "SELECT estado_json FROM partidas WHERE codigo = ?;",
        (codigo,),
    )
    fila = cur.fetchone()
    if fila is None:
        return None
    return PartidaDominio.from_json_dict(json.loads(fila["estado_json"]))


def listar_partidas_de_jugador(
    conn: sqlite3.Connection,
    jugador_id: str,
    filtro_estado: Optional[str] = None,
) -> list[PartidaDominio]:
    """
    Lista las partidas donde participa el jugador, ordenadas por creación descendente.
    Permite filtrar por estado ESPERANDO_JUGADOR, EN_CURSO o FINALIZADA.
    """
    if filtro_estado:
        cur = conn.execute(
            """
            SELECT estado_json
            FROM partidas
            WHERE (creador_id = ? OR invitado_id = ?) AND estado = ?
            ORDER BY creada_en DESC, rowid DESC;
            """,
            (jugador_id, jugador_id, filtro_estado),
        )
    else:
        cur = conn.execute(
            """
            SELECT estado_json
            FROM partidas
            WHERE (creador_id = ? OR invitado_id = ?)
            ORDER BY creada_en DESC, rowid DESC;
            """,
            (jugador_id, jugador_id),
        )
    filas = cur.fetchall()
    return [PartidaDominio.from_json_dict(json.loads(f["estado_json"])) for f in filas]
