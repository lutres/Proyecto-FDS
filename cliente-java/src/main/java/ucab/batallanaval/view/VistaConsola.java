package ucab.batallanaval.view;

import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Locale;
import java.util.Scanner;
import ucab.batallanaval.config.AppConfig;
import ucab.batallanaval.dto.ApiDtos.BarcoHundidoDTO;
import ucab.batallanaval.dto.ApiDtos.EstadisticasDTO;
import ucab.batallanaval.dto.ApiDtos.EventoHistorialDTO;
import ucab.batallanaval.dto.ApiDtos.PartidaCreadaDTO;
import ucab.batallanaval.dto.ApiDtos.RespuestaAccionDTO;
import ucab.batallanaval.dto.ApiDtos.ResultadoAccionDetalleDTO;
import ucab.batallanaval.dto.ApiDtos.ResultadoCasillaDTO;
import ucab.batallanaval.dto.ApiDtos.ResultadoPartidaDTO;
import ucab.batallanaval.dto.ApiDtos.ResumenPartidaDTO;
import ucab.batallanaval.dto.ApiDtos.ResumenParticipanteFinalDTO;
import ucab.batallanaval.model.BarcoModelo;
import ucab.batallanaval.model.ObservacionSonarModelo;
import ucab.batallanaval.model.PartidaModelo;
import ucab.batallanaval.model.SesionModelo;

/**
 * Componente Vista Java por Consola (MVC - Sección 3, 10, 13 y 14).
 *
 * Responsabilidad:
 * - Presentar menús, tableros (propio y de ataques), mensajes tácticos, historial y estadísticas.
 * - Capturar entradas de usuario por teclado.
 * - Cumple las restricciones del enunciado:
 *   1. No realiza peticiones HTTP.
 *   2. No modifica listas ni matrices del Modelo directamente (consume copias defensivas / vistas inmodificables).
 *   3. Nunca imprime tokens de sesión en las pantallas de juego.
 */
public class VistaConsola implements VistaJuego {

    private final Scanner scanner;

    public VistaConsola() {
        this.scanner = new Scanner(System.in, StandardCharsets.UTF_8);
    }

    @Override
    public int mostrarMenuPrincipal() {
        System.out.println();
        System.out.println("==================================================");
        System.out.println("BATALLA NAVAL TÁCTICA");
        System.out.println("1. Registrar cuenta");
        System.out.println("2. Iniciar sesión");
        System.out.println("0. Salir");
        System.out.println("==================================================");
        return leerEntero("Seleccione una opción: ");
    }

    @Override
    public int mostrarMenuSesion(String aliasJugador) {
        String tituloAlias = aliasJugador != null ? aliasJugador.toUpperCase(Locale.ROOT) : "JUGADOR";
        System.out.println();
        System.out.println("==================================================");
        System.out.println("SESIÓN DE " + tituloAlias);
        System.out.println("1. Crear partida");
        System.out.println("2. Unirse con código");
        System.out.println("3. Mis partidas y continuar");
        System.out.println("4. Mis estadísticas");
        System.out.println("5. Reglas y ayuda");
        System.out.println("0. Cerrar sesión");
        System.out.println("==================================================");
        return leerEntero("Seleccione una opción: ");
    }

    @Override
    public int mostrarMenuPartida(PartidaModelo p, boolean hayOperacionPendiente, String descripcionPendiente) {
        System.out.println();
        System.out.println("----------------------------------------------------------------------");
        System.out.printf("PARTIDA %s | Modo %s | Tablero %d × %d%n",
                p.getPartidaId(), p.getModo(), p.getTamano(), p.getTamano());

        if (p.estaEsperandoJugador()) {
            System.out.printf("Estado: ESPERANDO_JUGADOR | Revisión: %d%n", p.getRevision());
            if (p.getCodigoIngresoCreador() != null) {
                System.out.printf("Código de ingreso para compartir con el rival: %s%n", p.getCodigoIngresoCreador());
            }
        } else if (p.estaEnCurso()) {
            String aliasYo = p.getMiAlias() != null ? p.getMiAlias() : "Yo";
            String aliasRival = p.getRivalAlias() != null ? p.getRivalAlias() : "Rival";
            String aliasActual = p.obtenerAliasPorId(p.getJugadorActualId());
            System.out.printf("%s contra %s | Ronda %d | Turno global %d | Revisión %d%n",
                    aliasYo, aliasRival, p.getRonda(), p.getTurnoNumero(), p.getRevision());
            System.out.printf("Juega %s | Puntos: %d | Sonares: %d | Misiles: %d%n",
                    aliasActual, p.getPuntosRestantes(), p.getMisSonaresRestantes(), p.getMisMisilesRestantes());

            if (!p.esMiTurno()) {
                mostrarPantallaEsperaRival(p);
            }
        } else if (p.estaFinalizada()) {
            String ganadorAlias = p.obtenerAliasPorId(p.getGanadorId());
            System.out.printf("FINALIZADA | Ganador(a): %s | Revisión final: %d%n", ganadorAlias, p.getRevision());
        }

        if (hayOperacionPendiente) {
            System.out.println("[!] ATENCIÓN: Existe una solicitud pendiente sin confirmación (" + descripcionPendiente + ").");
            System.out.println("    Las nuevas mutaciones están bloqueadas hasta reintentar y resolver la operación pendiente.");
        }

        System.out.println("1. Ver mi tablero y tablero de ataques");
        System.out.println("2. Disparar");
        System.out.println("3. Usar sonar");
        System.out.println("4. Lanzar misil");
        System.out.println("5. Historial de ataques y sonares propios");
        System.out.println("6. Actualizar estado");
        System.out.println("7. Terminar turno");
        System.out.println("0. Salir de la partida");
        System.out.println("----------------------------------------------------------------------");
        return leerEntero("Seleccione una opción: ");
    }

    @Override
    public DatosRegistroInput pedirDatosRegistro() {
        System.out.println();
        System.out.println("--- REGISTRO DE CUENTA ---");
        String nombre = leerLinea("Nombre completo (1-80 caracteres): ").trim();
        String alias = leerLinea("Alias único (3-20 caracteres, letras/números/guion/guion_bajo): ").trim();
        String password = leerLinea("Contraseña (8-64 caracteres): ");
        return new DatosRegistroInput(nombre, alias, password);
    }

    @Override
    public CredencialesInput pedirCredencialesLogin(String aliasFijoOpcional) {
        System.out.println();
        System.out.println("--- INICIAR SESIÓN ---");
        String alias;
        if (aliasFijoOpcional != null && !aliasFijoOpcional.isBlank()) {
            System.out.println("Renovando sesión para la cuenta activa: " + aliasFijoOpcional);
            alias = aliasFijoOpcional.trim();
        } else {
            alias = leerLinea("Alias: ").trim();
        }
        String password = leerLinea("Contraseña: ");
        return new CredencialesInput(alias, password);
    }

    @Override
    public String pedirCodigoIngreso() {
        String raw = leerLinea("Ingrese el código de 6 caracteres compartido por el creador: ");
        return raw.trim().toUpperCase(Locale.ROOT);
    }

    @Override
    public String seleccionarPartidaDeLista(List<ResumenPartidaDTO> partidas) {
        System.out.println();
        System.out.println("--- MIS PARTIDAS ---");
        if (partidas == null || partidas.isEmpty()) {
            System.out.println("No participa en ninguna partida todavía.");
            return null;
        }
        for (int i = 0; i < partidas.size(); i++) {
            ResumenPartidaDTO r = partidas.get(i);
            String infoCodigo = (r.codigo != null && !r.codigo.isBlank()) ? " | Código: " + r.codigo : "";
            System.out.printf("%d. ID: %s | Estado: %s | %s | Turno: %d | Rev: %d%s%n",
                    i + 1,
                    r.partidaId,
                    r.estado,
                    SesionModelo.formatearParticipantes(r.participantes),
                    r.turnoNumero,
                    r.revision,
                    infoCodigo);
        }
        System.out.println("0. Volver al menú de sesión");
        int sel = leerEntero("Seleccione el número de partida (o 0 para cancelar): ");
        if (sel <= 0 || sel > partidas.size()) {
            return null;
        }
        return partidas.get(sel - 1).partidaId;
    }

    @Override
    public String pedirCoordenada(String etiqueta) {
        String raw = leerLinea(etiqueta + ": ");
        // Según Sección 9: Java puede convertir letras minúsculas a mayúsculas y quitar espacios solo al principio o al final
        return raw.trim().toUpperCase(Locale.ROOT);
    }

    @Override
    public String pedirOrientacionMisil() {
        String raw = leerLinea("Orientación del misil (HORIZONTAL / VERTICAL o H / V): ");
        return raw.trim().toUpperCase(Locale.ROOT);
    }

    @Override
    public boolean confirmarReintentoOperacionPendiente(String descripcionOperacion) {
        System.out.println();
        System.out.println("Operación pendiente sin respuesta confirmada: " + descripcionOperacion);
        String resp = leerLinea("¿Desea reintentar exactamente la misma operación con el mismo UUID y revisionBase? (S/N): ")
                .trim().toUpperCase(Locale.ROOT);
        return "S".equals(resp) || "SI".equals(resp) || "SÍ".equals(resp) || "Y".equals(resp);
    }

    @Override
    public void mostrarPartidaCreada(PartidaCreadaDTO creada) {
        System.out.println();
        System.out.println("=== PARTIDA CREADA EXITOSAMENTE ===");
        System.out.println("ID de Partida : " + creada.partidaId);
        System.out.println("Código Ingreso: " + creada.codigo + "  <-- Comparta este código con su rival");
        System.out.println("Estado inicial: " + creada.estado + " | Revisión: " + creada.revision);
    }

    @Override
    public void mostrarTablerosYEstado(PartidaModelo p) {
        char[][] propio = p.getTableroPropio().obtenerCopiaMatriz();
        char[][] ataques = p.getTableroAtaques().obtenerCopiaMatriz();

        System.out.println();
        String aliasYo = p.getMiAlias() != null ? p.getMiAlias() : "Jugador";
        System.out.printf("  Flota propia de %-18s         Tablero de ataques de %s%n", aliasYo, aliasYo);
        System.out.println("     A B C D E F G H I J                     A B C D E F G H I J");
        for (int f = 0; f < AppConfig.TAMANO_TABLERO; f++) {
            StringBuilder filaPropia = new StringBuilder();
            StringBuilder filaAtaque = new StringBuilder();
            for (int c = 0; c < AppConfig.TAMANO_TABLERO; c++) {
                filaPropia.append(propio[f][c]).append(' ');
                filaAtaque.append(ataques[f][c]).append(' ');
            }
            System.out.printf("  %2d %s                 %2d %s%n",
                    f + 1, filaPropia.toString(), f + 1, filaAtaque.toString());
        }
        System.out.println("  Leyenda: B Barco propio intacto | ~ Agua propia | ? Enemigo desconocido | O Agua atacada | X Impacto | H Hundido");

        System.out.println();
        System.out.println("  Barcos propios:");
        for (BarcoModelo b : p.getBarcosPropios()) {
            String estadoBarco = b.isHundido() ? "HUNDIDO" : ("Intactos: " + (b.getLongitud() - b.getImpactos().size()) + "/" + b.getLongitud());
            System.out.printf("   - %-13s %s -> Impactos recibidos: %s [%s]%n",
                    b.getTipo(), b.getCasillas(), b.getImpactos(), estadoBarco);
        }

        System.out.println("  Flota enemiga hundida (" + p.getBarcosEnemigosHundidos().size() + " de 4):");
        if (p.getBarcosEnemigosHundidos().isEmpty()) {
            System.out.println("   - Ningún barco enemigo hundido todavía (los segmentos intactos permanecen ocultos).");
        } else {
            for (BarcoModelo bh : p.getBarcosEnemigosHundidos()) {
                System.out.printf("   - %-13s Casillas hundidas: %s%n", bh.getTipo(), bh.getCasillas());
            }
        }

        if (!p.getSonaresPropios().isEmpty()) {
            System.out.println("  Observaciones privadas de mi Sonar:");
            for (ObservacionSonarModelo s : p.getSonaresPropios()) {
                System.out.printf("   - Turno %d | Centro %s: %d segmento(s) intacto(s) [%s]%n",
                        s.getTurnoNumero(), s.getCentro(), s.getSegmentosIntactos(), s.getFecha());
            }
        }
    }

    @Override
    public void mostrarConfirmacionAccion(RespuestaAccionDTO respuesta, PartidaModelo p) {
        if (respuesta == null || respuesta.resultado == null) {
            return;
        }
        ResultadoAccionDetalleDTO res = respuesta.resultado;
        System.out.println();
        switch (res.tipo) {
            case "DISPARO" -> {
                if (res.casillas != null && !res.casillas.isEmpty()) {
                    ResultadoCasillaDTO c = res.casillas.get(0);
                    System.out.printf("Disparo a %s: %s.%n", c.coordenada, c.resultado);
                }
                if (res.barcosHundidos != null && !res.barcosHundidos.isEmpty()) {
                    for (BarcoHundidoDTO bh : res.barcosHundidos) {
                        System.out.printf("¡%s enemigo HUNDIDO en %s!%n", bh.tipo, bh.casillas);
                    }
                }
            }
            case "SONAR" -> System.out.printf(
                    "Sonar en %s: %d segmento(s) enemigo(s) intacto(s) en la zona 3×3.%n",
                    res.centro, res.segmentosIntactos != null ? res.segmentosIntactos : 0
            );
            case "MISIL" -> {
                System.out.println("Resultado del Misil lineal:");
                if (res.casillas != null) {
                    for (ResultadoCasillaDTO c : res.casillas) {
                        System.out.printf("  %s: %s%n", c.coordenada, c.resultado);
                    }
                }
                if (res.barcosHundidos != null && !res.barcosHundidos.isEmpty()) {
                    for (BarcoHundidoDTO bh : res.barcosHundidos) {
                        System.out.printf("  ¡%s enemigo HUNDIDO en %s!%n", bh.tipo, bh.casillas);
                    }
                }
                System.out.printf("Misiles restantes de %s: %d.%n", p.getMiAlias(), p.getMisMisilesRestantes());
            }
            case "TERMINAR_TURNO" -> System.out.println("Cierre voluntario de turno confirmado.");
            default -> System.out.println("Acción confirmada: " + res.tipo);
        }

        if (p.estaFinalizada()) {
            String ganadorAlias = p.obtenerAliasPorId(p.getGanadorId());
            System.out.println("¡Partida FINALIZADA! Ganador(a): " + ganadorAlias);
        } else if (p.esMiTurno()) {
            System.out.printf("Te queda(n) %d punto(s) de acción.%n", p.getPuntosRestantes());
        } else {
            String actorSiguiente = p.obtenerAliasPorId(p.getJugadorActualId());
            System.out.printf("Turno cerrado. Ahora juega %s con %d puntos.%n", actorSiguiente, p.getPuntosRestantes());
        }
    }

    @Override
    public void mostrarHistorial(PartidaModelo p, List<EventoHistorialDTO> eventos) {
        System.out.println();
        System.out.println("--- HISTORIAL DE LA PARTIDA " + p.getPartidaId() + " ---");
        if (eventos == null || eventos.isEmpty()) {
            System.out.println("Aún no se han registrado acciones en esta partida.");
        } else {
            for (EventoHistorialDTO ev : eventos) {
                String actorAlias = p.obtenerAliasPorId(ev.actorId);
                StringBuilder detalle = new StringBuilder();
                if ("DISPARO".equals(ev.tipo) || "MISIL".equals(ev.tipo)) {
                    if (ev.casillas != null) {
                        for (ResultadoCasillaDTO c : ev.casillas) {
                            if (!detalle.isEmpty()) detalle.append(", ");
                            detalle.append(c.coordenada).append("=").append(c.resultado);
                        }
                    }
                    if (ev.barcosHundidos != null && !ev.barcosHundidos.isEmpty()) {
                        for (BarcoHundidoDTO bh : ev.barcosHundidos) {
                            detalle.append(" [HUNDIDO ").append(bh.tipo).append(" ").append(bh.casillas).append("]");
                        }
                    }
                } else if ("SONAR".equals(ev.tipo)) {
                    if (ev.centro != null && ev.segmentosIntactos != null) {
                        detalle.append("centro ").append(ev.centro).append(": ")
                                .append(ev.segmentosIntactos).append(" segmentos intactos");
                    } else {
                        detalle.append("observación privada de sonar realizada");
                    }
                } else {
                    detalle.append("cierre voluntario de turno");
                }
                String infoDuracion = ev.duracionTurnoSegundos != null
                        ? " (duración turno: " + ev.duracionTurnoSegundos + "s)"
                        : "";
                System.out.printf("#%02d | Ronda %d | Turno %d | %-12s | %-14s | %s%s [%s]%n",
                        ev.eventoId, ev.ronda, ev.turnoNumero, actorAlias, ev.tipo, detalle, infoDuracion, ev.fecha);
            }
        }

        System.out.println();
        System.out.println("--- HISTORIAL DE SONARES PROPIOS ---");
        if (p.getSonaresPropios().isEmpty()) {
            System.out.println("No ha realizado consultas de sonar en esta partida.");
        } else {
            for (ObservacionSonarModelo s : p.getSonaresPropios()) {
                System.out.printf(" - Turno %d | Centro %s | Conteo intactos: %d | Fecha: %s%n",
                        s.getTurnoNumero(), s.getCentro(), s.getSegmentosIntactos(), s.getFecha());
            }
        }
    }

    @Override
    public void mostrarEstadisticasPersonales(String alias, EstadisticasDTO s) {
        System.out.println();
        System.out.println("=== ESTADÍSTICAS PERSONALES DE " + alias.toUpperCase(Locale.ROOT) + " ===");
        System.out.println("Partidas finalizadas    : " + s.partidasFinalizadas);
        System.out.println("Victorias               : " + s.victorias);
        System.out.println("Derrotas                : " + s.derrotas);
        System.out.println("Impactos totales        : " + s.impactos);
        System.out.println("Casillas nuevas atacadas: " + s.casillasAtacadas);
        System.out.printf(Locale.US, "Precisión               : %.2f %%%n", s.precision);
    }

    @Override
    public void mostrarResumenPartidaFinalizada(PartidaModelo p, ResultadoPartidaDTO res) {
        if (res == null) {
            return;
        }
        String ganadorAlias = p.obtenerAliasPorId(res.ganadorId);
        System.out.println();
        System.out.println("======================================================================");
        System.out.printf("FINALIZADA | Ganador(a): %s | Fecha fin: %s%n", ganadorAlias, res.finalizadaEn);
        if (res.participantes != null) {
            for (ResumenParticipanteFinalDTO part : res.participantes) {
                System.out.println("----------------------------------------------------------------------");
                System.out.printf("Participante: %s (%s)%n", part.alias,
                        part.jugadorId.equals(res.ganadorId) ? "VICTORIA" : "DERROTA");
                System.out.printf("Barcos enemigos hundidos: %d de 4%n", part.barcosHundidos);
                System.out.printf("Turnos jugados: %d | Impactos: %d | Casillas nuevas atacadas: %d%n",
                        part.turnosJugados, part.impactos, part.casillasAtacadas);
                System.out.printf(Locale.US, "Precisión de %s: %.2f %%%n", part.alias, part.precision);
            }
        }
        System.out.println("======================================================================");
    }

    @Override
    public void mostrarPantallaEsperaRival(PartidaModelo p) {
        String miAlias = p.getMiAlias() != null ? p.getMiAlias().toUpperCase(Locale.ROOT) : "JUGADOR";
        String rivalAlias = p.obtenerAliasPorId(p.getJugadorActualId());
        System.out.println("ESPERA DE " + miAlias);
        System.out.println("Ahora juega " + rivalAlias + ". Puede consultar sus tableros o actualizar.");
        System.out.println("No tiene permitido enviar ataques durante este turno.");
    }

    @Override
    public void mostrarReglasYAyuda() {
        System.out.println();
        System.out.println("=== REGLAS DEL MODO TÁCTICO (TABLERO 10 × 10) ===");
        System.out.println("- Flota por jugador: 1 Portaaviones (4), 1 Destructor (3), 1 Submarino (2) y 1 Patrullero (2) = 11 segmentos.");
        System.out.println("- Los barcos son horizontales o verticales continuos y pueden tocarse sin superponerse.");
        System.out.println("- Cada turno otorga 2 puntos de acción:");
        System.out.println("  * DISPARO (1 punto, sin límite): ataca una casilla no atacada previamente (A1..J10).");
        System.out.println("  * SONAR (2 puntos, 2 usos por partida): examina una zona 3×3 (centro en B2..I9) e informa cuántos segmentos intactos hay.");
        System.out.println("  * MISIL (2 puntos, 1 uso por partida): ataca 3 casillas en línea (HORIZONTAL A..H o VERTICAL filas 1..8).");
        System.out.println("  * TERMINAR_TURNO (0 puntos): permitido después de consumir al menos 1 punto en el turno.");
        System.out.println("- Antes de actuar siempre se consulta el estado actual del servidor. Ganará quien hunda los 4 barcos rivales.");
    }

    @Override
    public void mostrarMensaje(String mensaje) {
        System.out.println(mensaje);
    }

    @Override
    public void mostrarErrorDominioORed(String codigo, String mensaje, Integer revisionActual) {
        if (revisionActual != null) {
            System.out.printf("[Error %s] %s (Revisión actual del servidor: %d)%n", codigo, mensaje, revisionActual);
        } else {
            System.out.printf("[Error %s] %s%n", codigo, mensaje);
        }
    }

    private String leerLinea(String prompt) {
        System.out.print(prompt);
        if (!scanner.hasNextLine()) {
            return "";
        }
        return scanner.nextLine();
    }

    private int leerEntero(String prompt) {
        while (true) {
            String linea = leerLinea(prompt).trim();
            try {
                return Integer.parseInt(linea);
            } catch (NumberFormatException e) {
                System.out.println("Por favor introduzca un número entero válido.");
            }
        }
    }
}
