"""Generación aleatoria y validación de invariantes de flotas (Sección 3 del enunciado)."""

import random
from typing import Optional
from app.config import (
    DEFINICION_FLOTA,
    MAX_INTENTOS_POR_BARCO,
    MAX_REINICIOS_FLOTA,
    TAMANO_TABLERO,
    TOTAL_BARCOS,
    TOTAL_SEGMENTOS,
)
from app.domain.coordinates import coord_a_indices, indices_a_coord
from app.domain.models import BarcoDominio
from app.exceptions import AppError

# Fixture interno oficial del ejemplo docente (Sección 11 - BN-EJ-01)
FIXTURE_FLOTA_ANA: list[dict[str, object]] = [
    {"tipo": "PORTAAVIONES", "casillas": ["A1", "B1", "C1", "D1"]},
    {"tipo": "DESTRUCTOR", "casillas": ["F3", "F4", "F5"]},
    {"tipo": "SUBMARINO", "casillas": ["B8", "C8"]},
    {"tipo": "PATRULLERO", "casillas": ["I6", "I7"]},
]

FIXTURE_FLOTA_LUIS: list[dict[str, object]] = [
    {"tipo": "PORTAAVIONES", "casillas": ["B7", "C7", "D7", "E7"]},
    {"tipo": "DESTRUCTOR", "casillas": ["D4", "E4", "F4"]},
    {"tipo": "SUBMARINO", "casillas": ["H2", "H3"]},
    {"tipo": "PATRULLERO", "casillas": ["I9", "J9"]},
]


def validar_flota(barcos: list[BarcoDominio]) -> None:
    """
    Valida todas las condiciones obligatorias antes de persistir:
    - Exactamente 4 barcos con tipos PORTAAVIONES(4), DESTRUCTOR(3), SUBMARINO(2), PATRULLERO(2).
    - Exactamente 11 casillas ocupadas sin superposición y dentro de 10x10.
    - Cada barco forma una línea consecutiva horizontal o vertical sin huecos ni diagonales.
    """
    if len(barcos) != TOTAL_BARCOS:
        raise ValueError(f"La flota debe tener exactamente {TOTAL_BARCOS} barcos.")

    esperados = dict(DEFINICION_FLOTA)
    tipos_vistos: set[str] = set()
    casillas_globales: set[str] = set()
    ids_vistos: set[str] = set()

    for barco in barcos:
        if barco.tipo not in esperados:
            raise ValueError(f"Tipo de barco inválido: {barco.tipo}")
        if barco.tipo in tipos_vistos:
            raise ValueError(f"Tipo de barco repetido: {barco.tipo}")
        tipos_vistos.add(barco.tipo)

        if barco.id_barco in ids_vistos:
            raise ValueError(f"Identificador de barco repetido: {barco.id_barco}")
        ids_vistos.add(barco.id_barco)

        long_esperada = esperados[barco.tipo]
        if len(barco.casillas) != long_esperada:
            raise ValueError(
                f"Longitud inválida para {barco.tipo}: esperada {long_esperada}, recibida {len(barco.casillas)}"
            )

        indices = [coord_a_indices(c) for c in barco.casillas]
        filas = [f for f, _ in indices]
        cols = [c for _, c in indices]

        es_horizontal = len(set(filas)) == 1 and sorted(cols) == list(
            range(min(cols), max(cols) + 1)
        )
        es_vertical = len(set(cols)) == 1 and sorted(filas) == list(
            range(min(filas), max(filas) + 1)
        )

        if not (es_horizontal or es_vertical):
            raise ValueError(
                f"El barco {barco.tipo} no forma una línea continua horizontal o vertical: {barco.casillas}"
            )

        for c in barco.casillas:
            if c in casillas_globales:
                raise ValueError(f"Superposición detectada en casilla {c}")
            casillas_globales.add(c)

    if len(casillas_globales) != TOTAL_SEGMENTOS:
        raise ValueError(
            f"La flota debe tener {TOTAL_SEGMENTOS} segmentos únicos, encontrados {len(casillas_globales)}"
        )


def construir_flota_desde_fixture(definicion: list[dict[str, object]]) -> list[BarcoDominio]:
    """Construye y valida una flota a partir de una lista de diccionarios de fixture para pruebas."""
    barcos: list[BarcoDominio] = []
    for idx, item in enumerate(definicion, start=1):
        tipo = str(item["tipo"])
        casillas = [str(c) for c in item["casillas"]]  # type: ignore[index]
        barcos.append(
            BarcoDominio(
                id_barco=f"B{idx}_{tipo}",
                tipo=tipo,
                casillas=casillas,
                impactos=[],
            )
        )
    validar_flota(barcos)
    return barcos


def generar_flota_aleatoria(
    rng: Optional[random.Random] = None,
    max_intentos_por_barco: int = MAX_INTENTOS_POR_BARCO,
    max_reinicios: int = MAX_REINICIOS_FLOTA,
) -> list[BarcoDominio]:
    """
    Algoritmo recomendado en Python (Sección 3):
    1. Crear una matriz vacía y recorrer los barcos de mayor a menor longitud.
    2. Elegir al azar orientación y posición inicial; construir las casillas candidatas.
    3. Comprobar límites y ausencia de superposición; colocar solo candidatos válidos.
    4. Si se agotan los intentos de un barco (100), reiniciar la generación de esa flota (hasta 100 reinicios).
    5. Validar al finalizar longitudes, continuidad, cuatro barcos y once segmentos antes de persistir.
    Al agotar límites, devolver 503 GENERACION_FALLIDA sin crear una flota parcial.
    """
    generador = rng if rng is not None else random.Random()

    for _reinicio in range(max_reinicios):
        ocupadas: set[tuple[int, int]] = set()
        barcos_generados: list[BarcoDominio] = []
        flota_exitosa = True

        for idx, (tipo, longitud) in enumerate(DEFINICION_FLOTA, start=1):
            colocado = False
            for _intento in range(max_intentos_por_barco):
                orientacion = generador.choice(["HORIZONTAL", "VERTICAL"])
                fila_ini = generador.randint(0, TAMANO_TABLERO - 1)
                col_ini = generador.randint(0, TAMANO_TABLERO - 1)

                if orientacion == "HORIZONTAL":
                    candidatas = [(fila_ini, col_ini + offset) for offset in range(longitud)]
                else:
                    candidatas = [(fila_ini + offset, col_ini) for offset in range(longitud)]

                # Comprobar límites dentro del tablero 10x10 y ausencia de superposición
                dentro_limites = all(
                    0 <= f < TAMANO_TABLERO and 0 <= c < TAMANO_TABLERO
                    for f, c in candidatas
                )
                if not dentro_limites:
                    continue

                if any(pos in ocupadas for pos in candidatas):
                    continue

                # Candidato válido
                for pos in candidatas:
                    ocupadas.add(pos)
                barcos_generados.append(
                    BarcoDominio(
                        id_barco=f"B{idx}_{tipo}",
                        tipo=tipo,
                        casillas=[indices_a_coord(f, c) for f, c in candidatas],
                        impactos=[],
                    )
                )
                colocado = True
                break

            if not colocado:
                flota_exitosa = False
                break

        if flota_exitosa:
            try:
                validar_flota(barcos_generados)
                return barcos_generados
            except ValueError:
                continue

    raise AppError(
        status_code=503,
        codigo="GENERACION_FALLIDA",
        mensaje="No fue posible generar una flota válida tras agotar los intentos permitidos.",
    )
