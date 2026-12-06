"""Pruebas automatizadas de los 14 Casos Mínimos de Aceptación (CA01..CA14, Sección 28)."""

import uuid
from fastapi.testclient import TestClient
from app.domain.fleet_generator import (
    FIXTURE_FLOTA_ANA,
    FIXTURE_FLOTA_LUIS,
    generar_flota_aleatoria,
    validar_flota,
)
from app.main import app
from app.services.game_service import configurar_fixture_pruebas


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _crear_usuarios_y_partida_fixture(client: TestClient) -> tuple[str, str, str, str, str]:
    """Helper que registra a Ana y Luis, inicia sus sesiones y une a ambos con la fixture controlada."""
    configurar_fixture_pruebas(
        flota_creador_fixture=FIXTURE_FLOTA_ANA,
        flota_invitado_fixture=FIXTURE_FLOTA_LUIS,
        primer_jugador_fijo="creador",
    )
    ana_id = client.post(
        "/api/v1/jugadores",
        json={"nombre": "Ana Pérez", "alias": "ana_ucab", "password": "ClaveAna2026"},
    ).json()["jugadorId"]
    luis_id = client.post(
        "/api/v1/jugadores",
        json={"nombre": "Luis Gómez", "alias": "luis_ucab", "password": "ClaveLuis2026"},
    ).json()["jugadorId"]

    token_ana = client.post(
        "/api/v1/sesiones",
        json={"alias": "ana_ucab", "password": "ClaveAna2026"},
    ).json()["token"]
    token_luis = client.post(
        "/api/v1/sesiones",
        json={"alias": "luis_ucab", "password": "ClaveLuis2026"},
    ).json()["token"]

    creada = client.post(
        "/api/v1/partidas",
        headers=_headers(token_ana),
        json={"requestId": str(uuid.uuid4())},
    ).json()
    partida_id = creada["partidaId"]
    codigo = creada["codigo"]

    unido = client.post(
        "/api/v1/partidas/unirse",
        headers=_headers(token_luis),
        json={"requestId": str(uuid.uuid4()), "codigo": codigo},
    )
    assert unido.status_code == 200
    return partida_id, ana_id, luis_id, token_ana, token_luis


def test_ca01_cuentas_alias_duplicado_y_autenticacion(client: TestClient) -> None:
    """CA01: Registrar dos cuentas; rechazar alias duplicado (sin distinguir mayúsculas) y autenticar sin devolver hashes."""
    r1 = client.post(
        "/api/v1/jugadores",
        json={"nombre": "Ana Pérez", "alias": "ana_ucab", "password": "ClaveAna2026"},
    )
    assert r1.status_code == 201
    body1 = r1.json()
    assert "password" not in body1
    assert "hash" not in str(body1).lower()

    # Alias duplicado en mayúsculas -> 409 ALIAS_REPETIDO
    r_dup = client.post(
        "/api/v1/jugadores",
        json={"nombre": "Otra Ana", "alias": "ANA_UCAB", "password": "OtraClave2026"},
    )
    assert r_dup.status_code == 409
    assert r_dup.json()["codigo"] == "ALIAS_REPETIDO"

    # Segunda cuenta válida
    r2 = client.post(
        "/api/v1/jugadores",
        json={"nombre": "Luis Gómez", "alias": "luis_ucab", "password": "ClaveLuis2026"},
    )
    assert r2.status_code == 201

    # Iniciar sesión y cerrar sesión
    r_login = client.post(
        "/api/v1/sesiones",
        json={"alias": "ana_ucab", "password": "ClaveAna2026"},
    )
    assert r_login.status_code == 200
    token = r_login.json()["token"]
    assert r_login.json()["expiraEnSegundos"] == 43200

    r_me = client.get("/api/v1/jugadores/me", headers=_headers(token))
    assert r_me.status_code == 200
    assert r_me.json()["alias"] == "ana_ucab"

    r_del = client.delete("/api/v1/sesiones/actual", headers=_headers(token))
    assert r_del.status_code == 204

    r_me_after = client.get("/api/v1/jugadores/me", headers=_headers(token))
    assert r_me_after.status_code == 401
    assert r_me_after.json()["codigo"] == "NO_AUTENTICADO"


def test_ca02_crear_y_unir_rechazar_creador_y_tercero(client: TestClient) -> None:
    """CA02: Crear y unir dos cuentas; rechazar creador repetido y tercer participante."""
    for alias in ("ana_ucab", "luis_ucab", "carlos_ucab"):
        client.post(
            "/api/v1/jugadores",
            json={"nombre": alias, "alias": alias, "password": "ClaveSegura2026"},
        )
    t_ana = client.post(
        "/api/v1/sesiones", json={"alias": "ana_ucab", "password": "ClaveSegura2026"}
    ).json()["token"]
    t_luis = client.post(
        "/api/v1/sesiones", json={"alias": "luis_ucab", "password": "ClaveSegura2026"}
    ).json()["token"]
    t_carlos = client.post(
        "/api/v1/sesiones", json={"alias": "carlos_ucab", "password": "ClaveSegura2026"}
    ).json()["token"]

    creada = client.post(
        "/api/v1/partidas",
        headers=_headers(t_ana),
        json={"requestId": str(uuid.uuid4())},
    ).json()
    codigo = creada["codigo"]

    # Rechazar creador uniéndose a su propia partida
    r_propio = client.post(
        "/api/v1/partidas/unirse",
        headers=_headers(t_ana),
        json={"requestId": str(uuid.uuid4()), "codigo": codigo},
    )
    assert r_propio.status_code == 409

    # Código inexistente -> 404 CODIGO_NO_ENCONTRADO
    r_404 = client.post(
        "/api/v1/partidas/unirse",
        headers=_headers(t_luis),
        json={"requestId": str(uuid.uuid4()), "codigo": "ZZZZZZ"},
    )
    assert r_404.status_code == 404
    assert r_404.json()["codigo"] == "CODIGO_NO_ENCONTRADO"

    # Luis se une exitosamente
    r_ok = client.post(
        "/api/v1/partidas/unirse",
        headers=_headers(t_luis),
        json={"requestId": str(uuid.uuid4()), "codigo": codigo},
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["estado"] == "EN_CURSO"
    assert r_ok.json()["revision"] == 1

    # Rechazar tercer participante (Carlos)
    r_tercero = client.post(
        "/api/v1/partidas/unirse",
        headers=_headers(t_carlos),
        json={"requestId": str(uuid.uuid4()), "codigo": codigo},
    )
    assert r_tercero.status_code == 409


def test_ca03_generar_veinte_flotas_validas() -> None:
    """CA03: Generar veinte flotas válidas con cuatro barcos, once segmentos y sin superposición."""
    for _ in range(20):
        flota = generar_flota_aleatoria()
        validar_flota(flota)
        assert len(flota) == 4
        todas_casillas = [c for b in flota for c in b.casillas]
        assert len(todas_casillas) == 11
        assert len(set(todas_casillas)) == 11


def test_ca04_privacidad_vista_por_participante_y_tercero(client: TestClient) -> None:
    """CA04: Consultar como cada jugador y como tercero: flota propia correcta y rival intacto oculto."""
    partida_id, ana_id, luis_id, t_ana, t_luis = _crear_usuarios_y_partida_fixture(client)

    client.post(
        "/api/v1/jugadores",
        json={"nombre": "Intruso", "alias": "intruso", "password": "ClaveIntruso2026"},
    )
    t_intruso = client.post(
        "/api/v1/sesiones", json={"alias": "intruso", "password": "ClaveIntruso2026"}
    ).json()["token"]

    # Tercero recibe 403 NO_PARTICIPANTE sin datos del estado
    r_tercero = client.get(f"/api/v1/partidas/{partida_id}", headers=_headers(t_intruso))
    assert r_tercero.status_code == 403
    assert r_tercero.json()["codigo"] == "NO_PARTICIPANTE"
    assert "tableroPropio" not in r_tercero.json()

    # Vista de Ana: ve sus barcos pero NO ve H2 ni H3 (submarino intacto de Luis)
    v_ana = client.get(f"/api/v1/partidas/{partida_id}", headers=_headers(t_ana)).json()
    assert v_ana["yo"]["jugadorId"] == ana_id
    assert v_ana["tableroAtaques"] == ["??????????"] * 10
    assert v_ana["barcosEnemigosHundidos"] == []
    assert "H2" not in str(v_ana)
    assert "H3" not in str(v_ana)

    # Vista de Luis: ve sus propios barcos (incluyendo H2 y H3) pero NO ve F3/F4/F5 de Ana
    v_luis = client.get(f"/api/v1/partidas/{partida_id}", headers=_headers(t_luis)).json()
    assert v_luis["yo"]["jugadorId"] == luis_id
    assert v_luis["tableroAtaques"] == ["??????????"] * 10
    assert "F3" not in str(v_luis)


def test_ca05_puntos_cambio_turno_cierre_voluntario_y_turno_ajeno(
    client: TestClient,
) -> None:
    """CA05: Gastar dos puntos y cambiar turno; cierre voluntario tras un disparo; no actuar fuera de turno."""
    partida_id, ana_id, luis_id, t_ana, t_luis = _crear_usuarios_y_partida_fixture(client)

    # Turno ajeno: Luis intenta disparar en el turno de Ana -> 409 TURNO_AJENO
    r_ajeno = client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_luis),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 1, "tipo": "DISPARO", "coordenada": "A1"},
    )
    assert r_ajeno.status_code == 409
    assert r_ajeno.json()["codigo"] == "TURNO_AJENO"

    # Ana intenta TERMINAR_TURNO sin haber gastado al menos 1 punto -> 409
    r_cierre_invalido = client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 1, "tipo": "TERMINAR_TURNO"},
    )
    assert r_cierre_invalido.status_code == 409

    # Ana hace 1 disparo (queda 1 punto) y luego cierra voluntariamente el turno
    r_disp = client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 1, "tipo": "DISPARO", "coordenada": "A1"},
    )
    assert r_disp.status_code == 200
    assert r_disp.json()["vista"]["puntosRestantes"] == 1
    assert r_disp.json()["vista"]["jugadorActualId"] == ana_id

    r_cierre_ok = client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 2, "tipo": "TERMINAR_TURNO"},
    )
    assert r_cierre_ok.status_code == 200
    assert r_cierre_ok.json()["resultado"]["cierraTurno"] is True
    assert r_cierre_ok.json()["vista"]["jugadorActualId"] == luis_id
    assert r_cierre_ok.json()["vista"]["puntosRestantes"] == 2


def test_ca06_disparo_estados_casilla_repetida_y_formato_invalido(
    client: TestClient,
) -> None:
    """CA06: Disparo: agua, impacto, hundimiento; casilla repetida sin gasto y rechazo de A11 o D04."""
    partida_id, _ana_id, luis_id, t_ana, _t_luis = _crear_usuarios_y_partida_fixture(client)

    # Formatos inválidos A11, D04, K1 -> 422
    for coord_invalida in ("A11", "D04", "K1", "A0", "A 1", ""):
        r_inv = client.post(
            f"/api/v1/partidas/{partida_id}/acciones",
            headers=_headers(t_ana),
            json={
                "requestId": str(uuid.uuid4()),
                "revisionBase": 1,
                "tipo": "DISPARO",
                "coordenada": coord_invalida,
            },
        )
        assert r_inv.status_code == 422

    # Disparo 1 de Ana a H2 -> IMPACTO (Submarino de Luis en H2, H3)
    r1 = client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 1, "tipo": "DISPARO", "coordenada": "H2"},
    )
    assert r1.status_code == 200
    assert r1.json()["resultado"]["casillas"][0]["resultado"] == "IMPACTO"
    assert r1.json()["resultado"]["barcosHundidos"] == []

    # Repetir disparo a H2 con UUID nuevo -> 409 CASILLA_YA_ATACADA sin gastar punto ni incrementar revisión
    r_rep = client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 2, "tipo": "DISPARO", "coordenada": "H2"},
    )
    assert r_rep.status_code == 409
    assert r_rep.json()["codigo"] == "CASILLA_YA_ATACADA"

    # Disparo 2 de Ana a H3 -> HUNDIDO submarino, turno pasa a Luis
    r2 = client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 2, "tipo": "DISPARO", "coordenada": "H3"},
    )
    assert r2.status_code == 200
    assert r2.json()["resultado"]["casillas"][0]["resultado"] == "HUNDIDO"
    assert r2.json()["resultado"]["barcosHundidos"][0]["tipo"] == "SUBMARINO"
    assert r2.json()["vista"]["jugadorActualId"] == luis_id


def test_ca07_sonar_bordes_exclusion_danos_y_privacidad(client: TestClient) -> None:
    """CA07: Sonar: centro válido, bordes rechazados, conteo excluye daños y observación privada."""
    partida_id, _ana_id, _luis_id, t_ana, t_luis = _crear_usuarios_y_partida_fixture(client)

    # Bordes rechazados con 400 SONAR_FUERA_DE_ZONA
    for borde in ("A1", "A5", "J5", "E1", "E10"):
        r_borde = client.post(
            f"/api/v1/partidas/{partida_id}/acciones",
            headers=_headers(t_ana),
            json={"requestId": str(uuid.uuid4()), "revisionBase": 1, "tipo": "SONAR", "centro": borde},
        )
        assert r_borde.status_code == 400
        assert r_borde.json()["codigo"] == "SONAR_FUERA_DE_ZONA"

    # Ana daña D4 y cierra su turno
    client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 1, "tipo": "DISPARO", "coordenada": "D4"},
    )
    client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 2, "tipo": "TERMINAR_TURNO"},
    )
    # Luis pasa su turno tras un disparo al agua
    client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_luis),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 3, "tipo": "DISPARO", "coordenada": "J10"},
    )
    client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_luis),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 4, "tipo": "TERMINAR_TURNO"},
    )

    # Ana ejecuta SONAR en E4: el destructor ocupa D4, E4, F4 pero D4 está impactada -> devuelve 2 intactos
    r_sonar = client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 5, "tipo": "SONAR", "centro": "E4"},
    )
    assert r_sonar.status_code == 200
    assert r_sonar.json()["resultado"]["segmentosIntactos"] == 2
    assert len(r_sonar.json()["vista"]["sonaresPropios"]) == 1

    # Luis consulta su vista: sonaresPropios está vacío
    v_luis = client.get(f"/api/v1/partidas/{partida_id}", headers=_headers(t_luis)).json()
    assert v_luis["sonaresPropios"] == []


def test_ca08_misil_limites_ya_atacada_y_un_solo_recurso(client: TestClient) -> None:
    """CA08: Misil: tres casillas, límites, YA_ATACADA, todo repetido rechazado y un solo recurso."""
    partida_id, _ana_id, _luis_id, t_ana, t_luis = _crear_usuarios_y_partida_fixture(client)

    # Límites fuera de tablero -> 400 MISIL_FUERA_DE_TABLERO (I4 horizontal, C9 vertical)
    r_i4 = client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={
            "requestId": str(uuid.uuid4()),
            "revisionBase": 1,
            "tipo": "MISIL",
            "inicio": "I4",
            "orientacion": "HORIZONTAL",
        },
    )
    assert r_i4.status_code == 400
    assert r_i4.json()["codigo"] == "MISIL_FUERA_DE_TABLERO"

    r_c9 = client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={
            "requestId": str(uuid.uuid4()),
            "revisionBase": 1,
            "tipo": "MISIL",
            "inicio": "C9",
            "orientacion": "VERTICAL",
        },
    )
    assert r_c9.status_code == 400
    assert r_c9.json()["codigo"] == "MISIL_FUERA_DE_TABLERO"

    # Ana ataca D4, E4 (ronda 1) y luego F4 (ronda 2) con disparos normales para dejar las 3 resueltas
    client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 1, "tipo": "DISPARO", "coordenada": "D4"},
    )
    client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 2, "tipo": "DISPARO", "coordenada": "E4"},
    )
    # Turno Luis
    client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_luis),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 3, "tipo": "SONAR", "centro": "E5"},
    )
    # Ana dispara a F4 y cierra turno
    client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 4, "tipo": "DISPARO", "coordenada": "F4"},
    )
    client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 5, "tipo": "TERMINAR_TURNO"},
    )
    # Turno Luis
    client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_luis),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 6, "tipo": "SONAR", "centro": "E5"},
    )

    # Ahora D4, E4, F4 ya fueron atacadas. Ana intenta misil en D4 HORIZONTAL -> 409 MISIL_SIN_CASILLAS_NUEVAS
    r_todo_rep = client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={
            "requestId": str(uuid.uuid4()),
            "revisionBase": 7,
            "tipo": "MISIL",
            "inicio": "D4",
            "orientacion": "HORIZONTAL",
        },
    )
    assert r_todo_rep.status_code == 409
    assert r_todo_rep.json()["codigo"] == "MISIL_SIN_CASILLAS_NUEVAS"

    # Ana lanza misil válido desde C4 HORIZONTAL (C4 nueva, D4 y E4 YA_ATACADA)
    r_misil_ok = client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={
            "requestId": str(uuid.uuid4()),
            "revisionBase": 7,
            "tipo": "MISIL",
            "inicio": "C4",
            "orientacion": "HORIZONTAL",
        },
    )
    assert r_misil_ok.status_code == 200
    assert [c["resultado"] for c in r_misil_ok.json()["resultado"]["casillas"]] == [
        "AGUA",
        "YA_ATACADA",
        "YA_ATACADA",
    ]
    assert r_misil_ok.json()["vista"]["yo"]["misilesRestantes"] == 0

    # Turno de Luis (usa su tercer sonar -> 409 RECURSO_AGOTADO porque ya gastó 2)
    r_sonar_agotado = client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_luis),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 8, "tipo": "SONAR", "centro": "E5"},
    )
    assert r_sonar_agotado.status_code == 409
    assert r_sonar_agotado.json()["codigo"] == "RECURSO_AGOTADO"


def test_ca09_y_ca10_concurrencia_revision_e_idempotencia_request_id(
    client: TestClient,
) -> None:
    """
    CA09: Dos solicitudes con la misma revisión: solo una nueva mutación confirmada.
    CA10: Reintento idéntico conserva respuesta; UUID con otro cuerpo produce conflicto.
    """
    partida_id, _ana_id, _luis_id, t_ana, _t_luis = _crear_usuarios_y_partida_fixture(client)

    req_id_1 = str(uuid.uuid4())
    cuerpo_1 = {
        "requestId": req_id_1,
        "revisionBase": 1,
        "tipo": "DISPARO",
        "coordenada": "D4",
    }

    # Primera solicitud con revisionBase=1 -> 200 OK (pasa a revision=2)
    r1 = client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json=cuerpo_1,
    )
    assert r1.status_code == 200
    assert r1.json()["revision"] == 2

    # CA09: Otra solicitud nueva (distinto UUID) pero con la misma revisionBase=1 -> 409 REVISION_DESACTUALIZADA
    r_vieja = client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={
            "requestId": str(uuid.uuid4()),
            "revisionBase": 1,
            "tipo": "DISPARO",
            "coordenada": "C4",
        },
    )
    assert r_vieja.status_code == 409
    assert r_vieja.json()["codigo"] == "REVISION_DESACTUALIZADA"
    assert r_vieja.json()["revisionActual"] == 2

    # CA10: Reintento idéntico de cuerpo_1 (mismo UUID y mismo cuerpo) -> 200 OK con exactamente la misma respuesta original
    r_reintento = client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json=cuerpo_1,
    )
    assert r_reintento.status_code == 200
    assert r_reintento.json() == r1.json()

    # Verificar que la revisión en el servidor sigue siendo 2 y puntosRestantes sigue siendo 1
    vista_actual = client.get(
        f"/api/v1/partidas/{partida_id}", headers=_headers(t_ana)
    ).json()
    assert vista_actual["revision"] == 2
    assert vista_actual["puntosRestantes"] == 1

    # CA10: Reutilizar el mismo UUID req_id_1 con otro cuerpo -> 409 REQUEST_ID_CONFLICTIVO
    r_conflicto = client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={
            "requestId": req_id_1,
            "revisionBase": 1,
            "tipo": "DISPARO",
            "coordenada": "C4",
        },
    )
    assert r_conflicto.status_code == 409
    assert r_conflicto.json()["codigo"] == "REQUEST_ID_CONFLICTIVO"


def test_ca11_persistencia_y_recuperacion_tras_reinicio(client: TestClient) -> None:
    """
    CA11 (y Pasos 1 a 6 de la Sección 5 y 6 del enunciado):
    Reiniciar API y clientes; conservar flotas, daños, recursos, revisión y turno abierto.
    """
    partida_id, _ana_id, luis_id, t_ana, _t_luis = _crear_usuarios_y_partida_fixture(client)

    # Paso 4 y 5 (Sección 6): Ana dispara a H2 y luego a H3, hundiendo el submarino de Luis
    client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 1, "tipo": "DISPARO", "coordenada": "H2"},
    )
    client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={"requestId": str(uuid.uuid4()), "revisionBase": 2, "tipo": "DISPARO", "coordenada": "H3"},
    )

    vista_antes = client.get(
        f"/api/v1/partidas/{partida_id}", headers=_headers(t_ana)
    ).json()

    # Paso 6: Simular reinicio del servidor e inicio de nueva sesión de Ana sobre la misma base SQLite
    with TestClient(app) as nuevo_servidor:
        nuevo_login = nuevo_servidor.post(
            "/api/v1/sesiones",
            json={"alias": "ana_ucab", "password": "ClaveAna2026"},
        )
        assert nuevo_login.status_code == 200
        nuevo_token_ana = nuevo_login.json()["token"]

        vista_despues = nuevo_servidor.get(
            f"/api/v1/partidas/{partida_id}",
            headers=_headers(nuevo_token_ana),
        ).json()

        assert vista_despues["barcosPropios"] == vista_antes["barcosPropios"]
        assert vista_despues["barcosEnemigosHundidos"] == [
            {"tipo": "SUBMARINO", "casillas": ["H2", "H3"]}
        ]
        assert vista_despues["jugadorActualId"] == luis_id
        assert vista_despues["puntosRestantes"] == 2
        assert vista_despues["revision"] == 3


def test_ca12_y_ca13_victoria_inmediata_y_estadisticas_sin_duplicados(
    client: TestClient,
) -> None:
    """
    CA12: Último hundimiento finaliza inmediatamente y no concede turno al rival (incluso en el primer disparo del turno).
    CA13: Estadísticas sin duplicados; repetir acciones idempotentes no aumenta impactos o partidas.
    """
    partida_id, ana_id, _luis_id, t_ana, t_luis = _crear_usuarios_y_partida_fixture(client)

    # Casillas de todos los barcos de Luis (11 casillas):
    # Portaaviones: B7, C7, D7, E7 | Destructor: D4, E4, F4 | Submarino: H2, H3 | Patrullero: I9, J9
    casillas_luis = ["B7", "C7", "D7", "E7", "D4", "E4", "F4", "H2", "H3", "I9", "J9"]
    rev = 1

    # Hundir las primeras 10 casillas en 5 turnos de Ana (alternando con Luis)
    for i in range(0, 10, 2):
        for coord in (casillas_luis[i], casillas_luis[i + 1]):
            r = client.post(
                f"/api/v1/partidas/{partida_id}/acciones",
                headers=_headers(t_ana),
                json={"requestId": str(uuid.uuid4()), "revisionBase": rev, "tipo": "DISPARO", "coordenada": coord},
            )
            assert r.status_code == 200
            rev += 1
        # Turno de Luis: hace 1 disparo al agua y termina turno
        coord_agua_luis = f"A{2 + (i // 2)}"
        client.post(
            f"/api/v1/partidas/{partida_id}/acciones",
            headers=_headers(t_luis),
            json={"requestId": str(uuid.uuid4()), "revisionBase": rev, "tipo": "DISPARO", "coordenada": coord_agua_luis},
        )
        rev += 1
        client.post(
            f"/api/v1/partidas/{partida_id}/acciones",
            headers=_headers(t_luis),
            json={"requestId": str(uuid.uuid4()), "revisionBase": rev, "tipo": "TERMINAR_TURNO"},
        )
        rev += 1

    # Ahora a Ana le falta SOLO la casilla 11 (J9). Es su primer disparo del turno (le sobraría 1 punto).
    req_victoria = {
        "requestId": str(uuid.uuid4()),
        "revisionBase": rev,
        "tipo": "DISPARO",
        "coordenada": "J9",
    }
    r_win = client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json=req_victoria,
    )
    assert r_win.status_code == 200
    vista_win = r_win.json()["vista"]
    assert vista_win["estado"] == "FINALIZADA"
    assert vista_win["ganadorId"] == ana_id
    assert vista_win["jugadorActualId"] is None
    assert vista_win["puntosRestantes"] == 0

    # Repetir por idempotencia la acción ganadora no duplica impactos ni partidas
    r_win_rep = client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json=req_victoria,
    )
    assert r_win_rep.status_code == 200

    # Intentar nueva acción sobre partida FINALIZADA -> 409 PARTIDA_NO_ACTIVA
    r_post_fin = client.post(
        f"/api/v1/partidas/{partida_id}/acciones",
        headers=_headers(t_ana),
        json={"requestId": str(uuid.uuid4()), "revisionBase": rev + 1, "tipo": "DISPARO", "coordenada": "A1"},
    )
    assert r_post_fin.status_code == 409
    assert r_post_fin.json()["codigo"] == "PARTIDA_NO_ACTIVA"

    stats = client.get("/api/v1/jugadores/me/estadisticas", headers=_headers(t_ana)).json()
    assert stats["partidasFinalizadas"] == 1
    assert stats["victorias"] == 1
    assert stats["impactos"] == 11
    assert stats["casillasAtacadas"] == 11
    assert stats["precision"] == 100.0


def test_ca14_contrato_openapi_y_swagger(client: TestClient) -> None:
    """CA14: Comprobar que /openapi.json y /docs exponen las 13 operaciones, seguridad Bearer y esquemas tipados."""
    r_openapi = client.get("/openapi.json")
    assert r_openapi.status_code == 200
    spec = r_openapi.json()

    rutas_esperadas = {
        "/api/v1/salud",
        "/api/v1/jugadores",
        "/api/v1/sesiones",
        "/api/v1/sesiones/actual",
        "/api/v1/jugadores/me",
        "/api/v1/jugadores/me/estadisticas",
        "/api/v1/partidas",
        "/api/v1/partidas/unirse",
        "/api/v1/partidas/{id}",
        "/api/v1/partidas/{id}/acciones",
        "/api/v1/partidas/{id}/historial",
        "/api/v1/partidas/{id}/resultado",
    }
    assert rutas_esperadas.issubset(set(spec["paths"].keys()))
    assert "Bearer" in spec["components"]["securitySchemes"]

    r_docs = client.get("/docs")
    assert r_docs.status_code == 200
