"""Reproducción automatizada completa de la partida docente de ejemplo BN-EJ-01 (Sección 11 y 12)."""

import uuid
from fastapi.testclient import TestClient
from app.domain.fleet_generator import FIXTURE_FLOTA_ANA, FIXTURE_FLOTA_LUIS
from app.services.game_service import configurar_fixture_pruebas


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_partida_completa_ejemplo_15_turnos_24_acciones(client: TestClient) -> None:
    """
    Reproduce exactamente las 8 rondas (15 turnos y 24 acciones) del ejemplo docente BN-EJ-01:
    - Flota de Ana: Portaaviones(A1..D1), Destructor(F3..F5), Submarino(B8, C8), Patrullero(I6, I7)
    - Flota de Luis: Portaaviones(B7..E7), Destructor(D4..F4), Submarino(H2, H3), Patrullero(I9, J9)
    - Empieza Ana.
    - Revisión inicial al unirse Luis: 1.
    - Revisión final tras 24 acciones aceptadas: 25.
    - Resultado final:
      * Ana: 8 turnos jugados, 11 impactos, 12 casillas nuevas atacadas, 4 barcos enemigos hundidos, precisión 91.67%, Ganadora.
      * Luis: 7 turnos jugados, 8 impactos, 11 casillas nuevas atacadas, 2 barcos enemigos hundidos, precisión 72.73%, Derrota.
    """
    configurar_fixture_pruebas(
        flota_creador_fixture=FIXTURE_FLOTA_ANA,
        flota_invitado_fixture=FIXTURE_FLOTA_LUIS,
        primer_jugador_fijo="creador",
    )

    # Registrar e iniciar sesión para Ana y Luis
    r_reg_ana = client.post(
        "/api/v1/jugadores",
        json={"nombre": "Ana Pérez", "alias": "ana_ucab", "password": "ClaveAna2026"},
    )
    assert r_reg_ana.status_code == 201
    ana_id = r_reg_ana.json()["jugadorId"]

    r_reg_luis = client.post(
        "/api/v1/jugadores",
        json={"nombre": "Luis Gómez", "alias": "luis_ucab", "password": "ClaveLuis2026"},
    )
    assert r_reg_luis.status_code == 201
    luis_id = r_reg_luis.json()["jugadorId"]

    token_ana = client.post(
        "/api/v1/sesiones",
        json={"alias": "ana_ucab", "password": "ClaveAna2026"},
    ).json()["token"]

    token_luis = client.post(
        "/api/v1/sesiones",
        json={"alias": "luis_ucab", "password": "ClaveLuis2026"},
    ).json()["token"]

    # Crear partida desde Ana (revisión 0)
    r_crear = client.post(
        "/api/v1/partidas",
        headers=_headers(token_ana),
        json={"requestId": "11111111-1111-4111-8111-111111111111"},
    )
    assert r_crear.status_code == 201
    partida_id = r_crear.json()["partidaId"]
    codigo = r_crear.json()["codigo"]
    assert r_crear.json()["revision"] == 0

    # Unirse desde Luis (revisión 1)
    r_unirse = client.post(
        "/api/v1/partidas/unirse",
        headers=_headers(token_luis),
        json={"requestId": "22222222-2222-4222-8222-222222222222", "codigo": codigo},
    )
    assert r_unirse.status_code == 200
    assert r_unirse.json()["estado"] == "EN_CURSO"
    assert r_unirse.json()["revision"] == 1
    assert r_unirse.json()["jugadorActualId"] == ana_id

    rev = 1

    def enviar_accion(token: str, payload_variante: dict[str, object]) -> dict[str, object]:
        nonlocal rev
        cuerpo = {
            "requestId": str(uuid.uuid4()),
            "revisionBase": rev,
            **payload_variante,
        }
        resp = client.post(
            f"/api/v1/partidas/{partida_id}/acciones",
            headers=_headers(token),
            json=cuerpo,
        )
        assert resp.status_code == 200, f"Fallo en acción {payload_variante}: {resp.text}"
        datos = resp.json()
        rev += 1
        assert datos["revision"] == rev
        assert datos["vista"]["revision"] == rev
        return datos

    # --- RONDA 1 ---
    # Turno 1 (Ana): D4 IMPACTO; C4 AGUA
    d1 = enviar_accion(token_ana, {"tipo": "DISPARO", "coordenada": "D4"})
    assert d1["resultado"]["casillas"][0]["resultado"] == "IMPACTO"  # type: ignore[index]
    assert d1["vista"]["puntosRestantes"] == 1  # type: ignore[index]
    # Verificar VistaPartida de la Sección 18 tras primer disparo D4 IMPACTO
    assert d1["vista"]["tableroAtaques"][3] == "???X??????"  # type: ignore[index]

    d2 = enviar_accion(token_ana, {"tipo": "DISPARO", "coordenada": "C4"})
    assert d2["resultado"]["casillas"][0]["resultado"] == "AGUA"  # type: ignore[index]
    assert d2["vista"]["jugadorActualId"] == luis_id  # type: ignore[index]

    # Turno 2 (Luis): A1 IMPACTO; J10 AGUA
    d3 = enviar_accion(token_luis, {"tipo": "DISPARO", "coordenada": "A1"})
    assert d3["resultado"]["casillas"][0]["resultado"] == "IMPACTO"  # type: ignore[index]
    d4 = enviar_accion(token_luis, {"tipo": "DISPARO", "coordenada": "J10"})
    assert d4["resultado"]["casillas"][0]["resultado"] == "AGUA"  # type: ignore[index]

    # --- RONDA 2 ---
    # Turno 3 (Ana): SONAR E4 -> 2 segmentos intactos (E4 y F4, porque D4 ya fue dañada)
    s_ana_1 = enviar_accion(token_ana, {"tipo": "SONAR", "centro": "E4"})
    assert s_ana_1["resultado"]["segmentosIntactos"] == 2  # type: ignore[index]

    # Turno 4 (Luis): SONAR C2 -> 3 segmentos intactos (B1, C1, D1)
    s_luis_1 = enviar_accion(token_luis, {"tipo": "SONAR", "centro": "C2"})
    assert s_luis_1["resultado"]["segmentosIntactos"] == 3  # type: ignore[index]

    # --- RONDA 3 ---
    # Turno 5 (Ana): MISIL D4 HORIZONTAL -> D4 YA_ATACADA, E4 IMPACTO, F4 HUNDIDO destructor
    m_ana = enviar_accion(
        token_ana,
        {"tipo": "MISIL", "inicio": "D4", "orientacion": "HORIZONTAL"},
    )
    assert [c["resultado"] for c in m_ana["resultado"]["casillas"]] == [  # type: ignore[index]
        "YA_ATACADA",
        "IMPACTO",
        "HUNDIDO",
    ]
    assert m_ana["resultado"]["barcosHundidos"][0]["tipo"] == "DESTRUCTOR"  # type: ignore[index]

    # Turno 6 (Luis): MISIL B1 HORIZONTAL -> B1 IMPACTO, C1 IMPACTO, D1 HUNDIDO portaaviones
    m_luis = enviar_accion(
        token_luis,
        {"tipo": "MISIL", "inicio": "B1", "orientacion": "HORIZONTAL"},
    )
    assert [c["resultado"] for c in m_luis["resultado"]["casillas"]] == [  # type: ignore[index]
        "IMPACTO",
        "IMPACTO",
        "HUNDIDO",
    ]
    assert m_luis["resultado"]["barcosHundidos"][0]["tipo"] == "PORTAAVIONES"  # type: ignore[index]

    # --- RONDA 4 ---
    # Turno 7 (Ana): B7 IMPACTO; C7 IMPACTO
    enviar_accion(token_ana, {"tipo": "DISPARO", "coordenada": "B7"})
    enviar_accion(token_ana, {"tipo": "DISPARO", "coordenada": "C7"})

    # Turno 8 (Luis): F3 IMPACTO; F4 IMPACTO
    enviar_accion(token_luis, {"tipo": "DISPARO", "coordenada": "F3"})
    enviar_accion(token_luis, {"tipo": "DISPARO", "coordenada": "F4"})

    # --- RONDA 5 ---
    # Turno 9 (Ana): D7 IMPACTO; E7 HUNDIDO portaaviones
    enviar_accion(token_ana, {"tipo": "DISPARO", "coordenada": "D7"})
    d_ana_r5 = enviar_accion(token_ana, {"tipo": "DISPARO", "coordenada": "E7"})
    assert d_ana_r5["resultado"]["barcosHundidos"][0]["tipo"] == "PORTAAVIONES"  # type: ignore[index]

    # Turno 10 (Luis): F5 HUNDIDO destructor; D9 AGUA
    d_luis_r5 = enviar_accion(token_luis, {"tipo": "DISPARO", "coordenada": "F5"})
    assert d_luis_r5["resultado"]["barcosHundidos"][0]["tipo"] == "DESTRUCTOR"  # type: ignore[index]
    enviar_accion(token_luis, {"tipo": "DISPARO", "coordenada": "D9"})

    # --- RONDA 6 ---
    # Turno 11 (Ana): H2 IMPACTO; H3 HUNDIDO submarino
    enviar_accion(token_ana, {"tipo": "DISPARO", "coordenada": "H2"})
    d_ana_r6 = enviar_accion(token_ana, {"tipo": "DISPARO", "coordenada": "H3"})
    assert d_ana_r6["resultado"]["barcosHundidos"][0]["tipo"] == "SUBMARINO"  # type: ignore[index]

    # Turno 12 (Luis): SONAR B8 -> 2 segmentos intactos (B8 y C8)
    s_luis_2 = enviar_accion(token_luis, {"tipo": "SONAR", "centro": "B8"})
    assert s_luis_2["resultado"]["segmentosIntactos"] == 2  # type: ignore[index]

    # --- RONDA 7 ---
    # Turno 13 (Ana): SONAR I9 -> 2 segmentos intactos (I9 y J9)
    s_ana_2 = enviar_accion(token_ana, {"tipo": "SONAR", "centro": "I9"})
    assert s_ana_2["resultado"]["segmentosIntactos"] == 2  # type: ignore[index]

    # Turno 14 (Luis): B8 IMPACTO; A8 AGUA
    enviar_accion(token_luis, {"tipo": "DISPARO", "coordenada": "B8"})
    enviar_accion(token_luis, {"tipo": "DISPARO", "coordenada": "A8"})

    # --- RONDA 8 ---
    # Turno 15 (Ana): I9 IMPACTO; J9 HUNDIDO patrullero y victoria inmediata
    enviar_accion(token_ana, {"tipo": "DISPARO", "coordenada": "I9"})
    final_ana = enviar_accion(token_ana, {"tipo": "DISPARO", "coordenada": "J9"})

    # Verificar estado final tras la acción 24 (revisión 25)
    assert rev == 25
    vista_final = final_ana["vista"]
    assert vista_final["estado"] == "FINALIZADA"  # type: ignore[index]
    assert vista_final["ganadorId"] == ana_id  # type: ignore[index]
    assert vista_final["jugadorActualId"] is None  # type: ignore[index]
    assert vista_final["revision"] == 25  # type: ignore[index]

    # Verificar GET /partidas/{id}/resultado contra la tabla de la Sección 12
    r_resultado = client.get(
        f"/api/v1/partidas/{partida_id}/resultado",
        headers=_headers(token_ana),
    )
    assert r_resultado.status_code == 200
    res_json = r_resultado.json()
    assert res_json["estado"] == "FINALIZADA"
    assert res_json["ganadorId"] == ana_id

    por_id = {p["jugadorId"]: p for p in res_json["participantes"]}
    res_ana = por_id[ana_id]
    res_luis = por_id[luis_id]

    assert res_ana["turnosJugados"] == 8
    assert res_ana["impactos"] == 11
    assert res_ana["casillasAtacadas"] == 12
    assert res_ana["barcosHundidos"] == 4
    assert res_ana["precision"] == 91.67

    assert res_luis["turnosJugados"] == 7
    assert res_luis["impactos"] == 8
    assert res_luis["casillasAtacadas"] == 11
    assert res_luis["barcosHundidos"] == 2
    assert res_luis["precision"] == 72.73

    # Verificar GET /jugadores/me/estadisticas para Ana y Luis
    stats_ana = client.get(
        "/api/v1/jugadores/me/estadisticas", headers=_headers(token_ana)
    ).json()
    assert stats_ana["partidasFinalizadas"] == 1
    assert stats_ana["victorias"] == 1
    assert stats_ana["derrotas"] == 0
    assert stats_ana["impactos"] == 11
    assert stats_ana["casillasAtacadas"] == 12
    assert stats_ana["precision"] == 91.67

    stats_luis = client.get(
        "/api/v1/jugadores/me/estadisticas", headers=_headers(token_luis)
    ).json()
    assert stats_luis["partidasFinalizadas"] == 1
    assert stats_luis["victorias"] == 0
    assert stats_luis["derrotas"] == 1
    assert stats_luis["impactos"] == 8
    assert stats_luis["casillasAtacadas"] == 11
    assert stats_luis["precision"] == 72.73

    # Verificar privacidad del historial para Ana (no debe ver el centro C2 ni B8 ni el conteo de los sonares de Luis)
    hist_ana = client.get(
        f"/api/v1/partidas/{partida_id}/historial", headers=_headers(token_ana)
    ).json()["eventos"]
    assert len(hist_ana) == 24
    sonares_de_luis_vistos_por_ana = [
        e for e in hist_ana if e["tipo"] == "SONAR" and e["actorId"] == luis_id
    ]
    assert len(sonares_de_luis_vistos_por_ana) == 2
    for ev_sonar_rival in sonares_de_luis_vistos_por_ana:
        assert ev_sonar_rival["centro"] is None
        assert ev_sonar_rival["segmentosIntactos"] is None
