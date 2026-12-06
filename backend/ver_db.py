"""Script visor y gestor de la base de datos SQLite de Batalla Naval Táctica.
No requiere herramientas externas instaladas (usa el módulo sqlite3 nativo de Python).
"""

import argparse
import io
import json
from pathlib import Path
import sqlite3
import sys

# Asegurar codificación UTF-8 en consola de Windows
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

RUTA_DB = Path(__file__).resolve().parent / "data" / "batalla_naval.db"


def conectar():
    if not RUTA_DB.exists():
        print(f"\n[!] La base de datos no existe aún en: {RUTA_DB}")
        print("    Inicia el servidor Uvicorn al menos una vez para crearla automáticamente.\n")
        sys.exit(0)
    conn = sqlite3.connect(str(RUTA_DB))
    conn.row_factory = sqlite3.Row
    return conn


def mostrar_datos(conn, codigo_partida=None):
    print("=" * 70)
    print(f" BASE DE DATOS: {RUTA_DB.name}")
    print("=" * 70)

    # 1. JUGADORES
    print("\n📌 [TABLA: JUGADORES]")
    cur = conn.execute("SELECT id, nombre, alias_original, alias_normalizado, password_hash, creado_en FROM jugadores")
    filas_jugadores = cur.fetchall()
    if not filas_jugadores:
        print("  (Sin jugadores registrados)")
    else:
        for j in filas_jugadores:
            print(f"  • ID: {j['id']} | Alias: @{j['alias_original']} | Nombre: {j['nombre']}")
            print(f"    Creado: {j['creado_en']}")
            print(f"    Hash Argon2: {j['password_hash'][:35]}...")

    # 2. SESIONES
    print("\n📌 [TABLA: SESIONES]")
    cur = conn.execute("SELECT token_hash, jugador_id, creada_en, vence_en, activa FROM sesiones")
    filas_sesiones = cur.fetchall()
    if not filas_sesiones:
        print("  (Sin sesiones activas)")
    else:
        for s in filas_sesiones:
            estado = "ACTIVA" if s["activa"] == 1 else "CERRADA"
            print(f"  • Jugador: {s['jugador_id']} | Estado: {estado} | Vence: {s['vence_en']}")
            print(f"    Hash SHA-256: {s['token_hash'][:24]}...")

    # 3. PARTIDAS
    print("\n📌 [TABLA: PARTIDAS]")
    if codigo_partida:
        cur = conn.execute(
            "SELECT * FROM partidas WHERE codigo = ? OR id = ?",
            (codigo_partida.upper(), codigo_partida),
        )
    else:
        cur = conn.execute(
            "SELECT id, codigo, creador_id, invitado_id, estado, revision, creada_en, finalizada_en, estado_json FROM partidas"
        )
    filas_partidas = cur.fetchall()
    if not filas_partidas:
        print("  (Sin partidas creadas)")
    else:
        for p in filas_partidas:
            print(f"  • Partida ID: {p['id']} | Código: {p['codigo']} | Estado: {p['estado']} | Rev: {p['revision']}")
            print(f"    Creador: {p['creador_id']} | Invitado: {p['invitado_id'] or 'Esperando...'}")
            
            try:
                datos = json.loads(p["estado_json"])
                turno = datos.get("turnoNumero", 0)
                ronda = datos.get("ronda", 0)
                actual = datos.get("jugadorActualId", "N/A")
                ganador = datos.get("ganadorId")
                print(f"    Detalles: Ronda {ronda}, Turno #{turno}, Le toca a: {actual}")
                if ganador:
                    print(f"    ¡GANADOR(A)!: {ganador}")

                if codigo_partida:
                    print("\n    --- DETALLE DEL TABLERO Y ESTADO (JSON) ---")
                    print(json.dumps(datos, indent=2, ensure_ascii=False))
            except Exception:
                pass

    # 4. SOLICITUDES IDEMPOTENTES
    print("\n📌 [TABLA: SOLICITUDES (IDEMPOTENCIA)]")
    cur = conn.execute("SELECT actor_id, alcance, request_id, status_code, creada_en FROM solicitudes ORDER BY rowid DESC LIMIT 10")
    filas_solicitudes = cur.fetchall()
    if not filas_solicitudes:
        print("  (Sin solicitudes registradas)")
    else:
        for req in filas_solicitudes:
            print(f"  • [{req['status_code']}] {req['alcance']} | Actor: {req['actor_id']} | UUID: {req['request_id']}")

    print("\n" + "=" * 70)


def limpiar_partidas(conn):
    confirm = input("¿Estás seguro de que deseas eliminar TODAS las partidas y solicitudes? (s/N): ").strip().lower()
    if confirm in ("s", "si", "y", "yes"):
        conn.execute("DELETE FROM partidas;")
        conn.execute("DELETE FROM solicitudes;")
        conn.commit()
        print("✅ Partidas y solicitudes eliminadas exitosamente.")
    else:
        print("Operación cancelada.")


def limpiar_todo(conn):
    confirm = input("⚠️ ¿Estás seguro de que deseas vaciar TODA la base de datos (jugadores, partidas, sesiones)? (s/N): ").strip().lower()
    if confirm in ("s", "si", "y", "yes"):
        conn.execute("PRAGMA foreign_keys = OFF;")
        conn.execute("DELETE FROM solicitudes;")
        conn.execute("DELETE FROM partidas;")
        conn.execute("DELETE FROM sesiones;")
        conn.execute("DELETE FROM jugadores;")
        conn.commit()
        print("✅ Toda la base de datos ha sido vaciada exitosamente.")
    else:
        print("Operación cancelada.")


def main():
    parser = argparse.ArgumentParser(description="Visor y gestor de la base de datos de Batalla Naval")
    parser.add_argument("--partida", "-p", help="Código o ID de una partida para ver su JSON detallado")
    parser.add_argument("--limpiar-partidas", action="store_true", help="Elimina todas las partidas registradas")
    parser.add_argument("--limpiar-todo", action="store_true", help="Vacía todas las tablas de la base de datos")

    args = parser.parse_args()
    conn = conectar()

    try:
        if args.limpiar_todo:
            limpiar_todo(conn)
        elif args.limpiar_partidas:
            limpiar_partidas(conn)
        else:
            mostrar_datos(conn, codigo_partida=args.partida)
            if not args.partida:
                print("💡 Opciones adicionales:")
                print("   python ver_db.py -p <CODIGO>         (Ver tablero y estado JSON de una partida)")
                print("   python ver_db.py --limpiar-partidas   (Borrar partidas)")
                print("   python ver_db.py --limpiar-todo       (Vaciar todas las tablas)\n")
    finally:
        conn.close()


if __name__ == "__main__":
    main()

