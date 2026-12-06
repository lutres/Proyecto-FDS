package ucab.batallanaval;

import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import ucab.batallanaval.dto.ApiDtos.AccionRequestDTO;
import ucab.batallanaval.dto.ApiDtos.BarcoPropioDTO;
import ucab.batallanaval.dto.ApiDtos.ParticipanteDTO;
import ucab.batallanaval.dto.ApiDtos.RivalDTO;
import ucab.batallanaval.dto.ApiDtos.VistaPartidaDTO;
import ucab.batallanaval.dto.ApiDtos.YoDTO;
import ucab.batallanaval.model.Coordenada;
import ucab.batallanaval.model.DomainValidationException;
import ucab.batallanaval.model.Orientacion;
import ucab.batallanaval.model.PartidaModelo;
import ucab.batallanaval.patterns.command.AccionCommand;
import ucab.batallanaval.patterns.command.DisparoCommand;
import ucab.batallanaval.patterns.command.MisilCommand;
import ucab.batallanaval.patterns.command.SonarCommand;
import ucab.batallanaval.patterns.command.TerminarTurnoCommand;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Pruebas unitarias en JUnit 5 para verificar:
 * - Parseo canónico de Coordenada (incluyendo A10 y rechazos de A0, K1, A11, D04, A 1).
 * - Reglas de centro de Sonar (B2..I9) y límites de Misil lineal (A..H horizontal, 1..8 vertical).
 * - Estructuras de datos del Modelo (Matriz char[][], Listas, Conjunto Set de atacadas y Mapas).
 * - Patrones Command y preservación de UUID requestId y revisionBase para reintentos idempotentes.
 */
class ModelAndPatternsTest {

    @Test
    void testCoordenadaValidaYNormalizacion() {
        Coordenada d4 = Coordenada.parsear("  d4 ");
        assertEquals("D4", d4.getTextoCanonico());
        assertEquals(3, d4.getFila());
        assertEquals(3, d4.getColumna());

        Coordenada j10 = Coordenada.parsear("j10");
        assertEquals("J10", j10.getTextoCanonico());
        assertEquals(9, j10.getFila());
        assertEquals(9, j10.getColumna());
    }

    @Test
    void testCoordenadasInvalidasRechazadas() {
        String[] invalidas = {"A0", "K1", "A11", "AA1", "D04", "A 1", ""};
        for (String inv : invalidas) {
            assertThrows(DomainValidationException.class, () -> Coordenada.parsear(inv),
                    "Debió rechazar coordenada inválida: " + inv);
        }
    }

    @Test
    void testLimitesSonarYMisil() {
        assertTrue(Coordenada.parsear("E4").esCentroSonarValido());
        assertTrue(Coordenada.parsear("B2").esCentroSonarValido());
        assertTrue(Coordenada.parsear("I9").esCentroSonarValido());
        assertFalse(Coordenada.parsear("A1").esCentroSonarValido());
        assertFalse(Coordenada.parsear("J5").esCentroSonarValido());
        assertFalse(Coordenada.parsear("E10").esCentroSonarValido());

        Coordenada d4 = Coordenada.parsear("D4");
        List<Coordenada> horiz = d4.calcularCasillasMisil(Orientacion.HORIZONTAL);
        assertEquals(List.of(Coordenada.parsear("D4"), Coordenada.parsear("E4"), Coordenada.parsear("F4")), horiz);

        assertThrows(DomainValidationException.class,
                () -> Coordenada.parsear("I4").calcularCasillasMisil(Orientacion.HORIZONTAL));
        assertThrows(DomainValidationException.class,
                () -> Coordenada.parsear("C9").calcularCasillasMisil(Orientacion.VERTICAL));
    }

    @Test
    void testSincronizacionModeloEstructurasYPatronesCommand() {
        VistaPartidaDTO dto = construirVistaEjemploAna();
        PartidaModelo modelo = new PartidaModelo();
        modelo.sincronizarConVistaServidor(dto);

        // Verificar Matriz char[10][10] y copia defensiva
        char[][] copiaAtaques = modelo.getTableroAtaques().obtenerCopiaMatriz();
        assertEquals('X', copiaAtaques[3][3]); // D4 impactada
        copiaAtaques[3][3] = 'O';
        assertEquals('X', modelo.getTableroAtaques().obtenerSimbolo(3, 3)); // El modelo no mutó

        // Verificar Conjunto Set<String> de casillas atacadas
        assertTrue(modelo.getCasillasAtacadas().contains("D4"));
        assertFalse(modelo.getCasillasAtacadas().contains("C4"));

        // Verificar Mapa Map<String, BarcoModelo> y Lista List<BarcoModelo>
        assertEquals(1, modelo.getBarcosPropios().size());
        assertNotNull(modelo.getBarcosPropiosPorTipo().get("PORTAAVIONES"));

        // Verificar que repetir D4 en DisparoCommand falla en validación local
        DisparoCommand cmdRepetido = new DisparoCommand(modelo.getRevision(), Coordenada.parsear("D4"));
        assertThrows(DomainValidationException.class, () -> cmdRepetido.validarEnModelo(modelo));

        // Verificar que un DisparoCommand válido a C4 conserva el mismo UUID y revisionBase en reintentos
        AccionCommand cmdValido = new DisparoCommand(modelo.getRevision(), Coordenada.parsear("C4"));
        cmdValido.validarEnModelo(modelo);
        UUID uuid1 = cmdValido.getRequestId();
        AccionRequestDTO req1 = cmdValido.construirDtoSolicitud();
        AccionRequestDTO req2 = cmdValido.construirDtoSolicitud();
        assertEquals(uuid1, req1.requestId);
        assertEquals(req1.requestId, req2.requestId);
        assertEquals(2, req1.revisionBase);
        assertEquals("DISPARO", req1.tipo);
        assertEquals("C4", req1.coordenada);

        // Como puntosRestantes es 1 (tras el primer disparo a D4), TERMINAR_TURNO es válido pero SONAR y MISIL requieren 2 puntos
        TerminarTurnoCommand cmdCierre = new TerminarTurnoCommand(modelo.getRevision());
        assertDoesNotThrow(() -> cmdCierre.validarEnModelo(modelo));

        SonarCommand cmdSonarSinPuntos = new SonarCommand(modelo.getRevision(), Coordenada.parsear("E4"));
        assertThrows(DomainValidationException.class, () -> cmdSonarSinPuntos.validarEnModelo(modelo));

        MisilCommand cmdMisilSinPuntos = new MisilCommand(modelo.getRevision(), Coordenada.parsear("D4"), Orientacion.HORIZONTAL);
        assertThrows(DomainValidationException.class, () -> cmdMisilSinPuntos.validarEnModelo(modelo));
    }

    private VistaPartidaDTO construirVistaEjemploAna() {
        VistaPartidaDTO dto = new VistaPartidaDTO();
        dto.partidaId = "BN-EJ-01";
        dto.estado = "EN_CURSO";
        dto.revision = 2;
        dto.modo = "TACTICO";
        dto.tamano = 10;
        dto.turnoNumero = 1;
        dto.ronda = 1;
        dto.jugadorActualId = "J1";
        dto.puntosRestantes = 1;

        ParticipanteDTO p1 = new ParticipanteDTO();
        p1.jugadorId = "J1";
        p1.alias = "ana_ucab";
        ParticipanteDTO p2 = new ParticipanteDTO();
        p2.jugadorId = "J2";
        p2.alias = "luis_ucab";
        dto.participantes = List.of(p1, p2);
        dto.orden = List.of(p1, p2);

        YoDTO yo = new YoDTO();
        yo.jugadorId = "J1";
        yo.alias = "ana_ucab";
        yo.sonaresRestantes = 2;
        yo.misilesRestantes = 1;
        yo.impactos = 1;
        yo.casillasAtacadas = 1;
        dto.yo = yo;

        RivalDTO rival = new RivalDTO();
        rival.jugadorId = "J2";
        rival.alias = "luis_ucab";
        rival.barcosHundidos = 0;
        dto.rival = rival;

        dto.tableroPropio = List.of(
                "BBBB~~~~~~",
                "~~~~~~~~~~",
                "~~~~~B~~~~",
                "~~~~~B~~~~",
                "~~~~~B~~~~",
                "~~~~~~~~B~",
                "~~~~~~~~B~",
                "~BB~~~~~~~",
                "~~~~~~~~~~",
                "~~~~~~~~~~"
        );
        dto.tableroAtaques = List.of(
                "??????????",
                "??????????",
                "??????????",
                "???X??????",
                "??????????",
                "??????????",
                "??????????",
                "??????????",
                "??????????",
                "??????????"
        );

        BarcoPropioDTO bp = new BarcoPropioDTO();
        bp.tipo = "PORTAAVIONES";
        bp.casillas = List.of("A1", "B1", "C1", "D1");
        bp.impactos = List.of();
        bp.hundido = false;
        dto.barcosPropios = List.of(bp);
        dto.barcosEnemigosHundidos = List.of();
        dto.sonaresPropios = List.of();
        return dto;
    }
}
