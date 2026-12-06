package ucab.batallanaval.model;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import ucab.batallanaval.config.AppConfig;
import ucab.batallanaval.dto.ApiDtos.BarcoHundidoDTO;
import ucab.batallanaval.dto.ApiDtos.BarcoPropioDTO;
import ucab.batallanaval.dto.ApiDtos.ParticipanteDTO;
import ucab.batallanaval.dto.ApiDtos.SonarPropioDTO;
import ucab.batallanaval.dto.ApiDtos.VistaPartidaDTO;

/**
 * Componente Modelo Java (MVC - Sección 13, 17 y 27).
 *
 * Responsabilidad:
 * Representar la partida visible, tablero propio, tablero de ataques, barcos propios,
 * recursos y reglas de validación con sus invariantes.
 *
 * Restricciones de arquitectura cumplidas:
 * - No imprime en consola ni solicita datos por teclado.
 * - No conoce HttpClient ni realiza llamadas HTTP.
 * - Solo muta su estado mediante sincronizarConVistaServidor(VistaPartidaDTO) tras confirmación del servidor.
 * - Integra y justifica las 4 estructuras de datos exigidas:
 *   1. Matriz (TableroMatriz -> char[10][10]) para las casillas de tableroPropio y tableroAtaques.
 *   2. Listas (List<BarcoModelo>, List<ObservacionSonarModelo>) para barcos e historial de observaciones.
 *   3. Conjunto (Set<String> casillasAtacadas) para verificar unicidad de casillas atacadas en O(1).
 *   4. Mapa (Map<String, BarcoModelo> barcosPropiosPorTipo y Map<String, String> aliasPorJugadorId) para búsquedas por clave.
 */
public class PartidaModelo {

    private String partidaId;
    private String codigoIngresoCreador;
    private String estado; // ESPERANDO_JUGADOR, EN_CURSO, FINALIZADA
    private int revision;
    private String modo = AppConfig.MODO_FIJO;
    private int tamano = AppConfig.TAMANO_TABLERO;

    private int turnoNumero;
    private int ronda;
    private String jugadorActualId;
    private int puntosRestantes;
    private String inicioTurno;
    private String ganadorId;

    private String miJugadorId;
    private String miAlias;
    private int misSonaresRestantes;
    private int misMisilesRestantes;
    private int misImpactos;
    private int misCasillasAtacadasConteo;

    private String rivalJugadorId;
    private String rivalAlias;
    private int barcosEnemigosHundidosConteo;

    // 1. MATRIZ para las casillas del tablero propio y tablero de ataques
    private TableroMatriz tableroPropio = new TableroMatriz('~');
    private TableroMatriz tableroAtaques = new TableroMatriz('?');

    // 2. LISTAS para barcos propios, barcos enemigos hundidos y observaciones de sonar
    private final List<BarcoModelo> barcosPropios = new ArrayList<>();
    private final List<BarcoModelo> barcosEnemigosHundidos = new ArrayList<>();
    private final List<ObservacionSonarModelo> sonaresPropios = new ArrayList<>();

    // 3. CONJUNTO para casillas atacadas (unicidad y comprobación O(1) de CASILLA_YA_ATACADA / MISIL_SIN_CASILLAS_NUEVAS)
    private final Set<String> casillasAtacadas = new HashSet<>();

    // 4. MAPAS para búsquedas rápidas por id de jugador o tipo de barco
    private final Map<String, BarcoModelo> barcosPropiosPorTipo = new HashMap<>();
    private final Map<String, String> aliasPorJugadorId = new HashMap<>();

    public PartidaModelo() {
    }

    /**
     * Único método que actualiza el estado del Modelo después de recibir la confirmación 200/201 del servidor.
     */
    public void sincronizarConVistaServidor(VistaPartidaDTO dto) {
        if (dto == null) {
            throw new DomainValidationException("VISTA_NULA", "La vista recibida del servidor es nula.");
        }
        this.partidaId = dto.partidaId;
        this.estado = dto.estado;
        this.revision = dto.revision;
        this.modo = dto.modo != null ? dto.modo : AppConfig.MODO_FIJO;
        this.tamano = dto.tamano > 0 ? dto.tamano : AppConfig.TAMANO_TABLERO;
        this.turnoNumero = dto.turnoNumero;
        this.ronda = dto.ronda;
        this.jugadorActualId = dto.jugadorActualId;
        this.puntosRestantes = dto.puntosRestantes;
        this.inicioTurno = dto.inicioTurno;
        this.ganadorId = dto.ganadorId;

        this.aliasPorJugadorId.clear();
        if (dto.participantes != null) {
            for (ParticipanteDTO p : dto.participantes) {
                if (p != null && p.jugadorId != null) {
                    this.aliasPorJugadorId.put(p.jugadorId, p.alias);
                }
            }
        }

        if (dto.yo != null) {
            this.miJugadorId = dto.yo.jugadorId;
            this.miAlias = dto.yo.alias;
            this.misSonaresRestantes = dto.yo.sonaresRestantes;
            this.misMisilesRestantes = dto.yo.misilesRestantes;
            this.misImpactos = dto.yo.impactos;
            this.misCasillasAtacadasConteo = dto.yo.casillasAtacadas;
            this.aliasPorJugadorId.put(this.miJugadorId, this.miAlias);
        }

        if (dto.rival != null) {
            this.rivalJugadorId = dto.rival.jugadorId;
            this.rivalAlias = dto.rival.alias;
            this.barcosEnemigosHundidosConteo = dto.rival.barcosHundidos;
            this.aliasPorJugadorId.put(this.rivalJugadorId, this.rivalAlias);
        } else {
            this.rivalJugadorId = null;
            this.rivalAlias = null;
            this.barcosEnemigosHundidosConteo = 0;
        }

        if (dto.tableroPropio != null && dto.tableroPropio.size() == AppConfig.TAMANO_TABLERO) {
            this.tableroPropio = new TableroMatriz(dto.tableroPropio);
        }
        if (dto.tableroAtaques != null && dto.tableroAtaques.size() == AppConfig.TAMANO_TABLERO) {
            this.tableroAtaques = new TableroMatriz(dto.tableroAtaques);
        }

        // Reconstruir Conjunto Set<String> de casillas ya atacadas a partir de tableroAtaques
        this.casillasAtacadas.clear();
        for (int f = 0; f < AppConfig.TAMANO_TABLERO; f++) {
            for (int c = 0; c < AppConfig.TAMANO_TABLERO; c++) {
                char sim = this.tableroAtaques.obtenerSimbolo(f, c);
                if (sim != '?') {
                    this.casillasAtacadas.add(Coordenada.desdeIndices(f, c).getTextoCanonico());
                }
            }
        }

        this.barcosPropios.clear();
        this.barcosPropiosPorTipo.clear();
        if (dto.barcosPropios != null) {
            for (BarcoPropioDTO b : dto.barcosPropios) {
                BarcoModelo bm = new BarcoModelo(b.tipo, b.casillas, b.impactos, b.hundido);
                this.barcosPropios.add(bm);
                this.barcosPropiosPorTipo.put(b.tipo, bm);
            }
        }

        this.barcosEnemigosHundidos.clear();
        if (dto.barcosEnemigosHundidos != null) {
            for (BarcoHundidoDTO bh : dto.barcosEnemigosHundidos) {
                this.barcosEnemigosHundidos.add(new BarcoModelo(bh.tipo, bh.casillas, bh.casillas, true));
            }
        }

        this.sonaresPropios.clear();
        if (dto.sonaresPropios != null) {
            for (SonarPropioDTO s : dto.sonaresPropios) {
                this.sonaresPropios.add(
                        new ObservacionSonarModelo(s.centro, s.segmentosIntactos, s.turnoNumero, s.fecha)
                );
            }
        }
    }

    // --- Métodos de validación e invariantes del dominio en Java (Sección 13 y 27) ---

    public boolean estaEsperandoJugador() {
        return "ESPERANDO_JUGADOR".equals(estado);
    }

    public boolean estaEnCurso() {
        return "EN_CURSO".equals(estado);
    }

    public boolean estaFinalizada() {
        return "FINALIZADA".equals(estado);
    }

    public boolean esMiTurno() {
        return estaEnCurso() && miJugadorId != null && miJugadorId.equals(jugadorActualId);
    }

    public void validarPuedeActuarEnTurno() {
        if (!estaEnCurso()) {
            throw new DomainValidationException("PARTIDA_NO_ACTIVA",
                    "La partida no está EN_CURSO (estado actual: " + estado + ").");
        }
        if (!esMiTurno()) {
            String nombreRival = rivalAlias != null ? rivalAlias : "el rival";
            throw new DomainValidationException("TURNO_AJENO",
                    "Ahora juega " + nombreRival + ". No tiene permitido enviar ataques durante este turno.");
        }
    }

    public void validarPrecondicionesDisparo(Coordenada coordenada) {
        validarPuedeActuarEnTurno();
        if (puntosRestantes < AppConfig.COSTO_DISPARO) {
            throw new DomainValidationException("PUNTOS_INSUFICIENTES",
                    "Disparo solicitado: requiere 1 punto. No se consumió nada.");
        }
        if (casillasAtacadas.contains(coordenada.getTextoCanonico())) {
            throw new DomainValidationException("CASILLA_YA_ATACADA",
                    "La casilla " + coordenada.getTextoCanonico() + " ya fue atacada previamente. No se consumió nada.");
        }
    }

    public void validarPrecondicionesSonar(Coordenada centro) {
        validarPuedeActuarEnTurno();
        if (!centro.esCentroSonarValido()) {
            throw new DomainValidationException("SONAR_FUERA_DE_ZONA",
                    "Sonar en " + centro.getTextoCanonico() + ": el centro debe estar entre B..I y filas 2..9. No se consumió nada.");
        }
        if (misSonaresRestantes <= 0) {
            throw new DomainValidationException("RECURSO_AGOTADO",
                    "Sonar solicitado: no quedan usos de sonar disponibles en la partida. No se consumió nada.");
        }
        if (puntosRestantes < AppConfig.COSTO_SONAR) {
            throw new DomainValidationException("PUNTOS_INSUFICIENTES",
                    "Sonar solicitado: requiere 2 puntos. No se consumió nada.");
        }
    }

    public void validarPrecondicionesMisil(Coordenada inicio, Orientacion orientacion) {
        validarPuedeActuarEnTurno();
        List<Coordenada> tresCasillas = inicio.calcularCasillasMisil(orientacion);
        if (misMisilesRestantes <= 0) {
            throw new DomainValidationException("RECURSO_AGOTADO",
                    "Misil solicitado: ya utilizó su único misil en la partida. No se consumió.");
        }
        if (puntosRestantes < AppConfig.COSTO_MISIL) {
            throw new DomainValidationException("PUNTOS_INSUFICIENTES",
                    "Misil solicitado: requiere 2 puntos. No se consumió.");
        }
        boolean algunaNueva = false;
        for (Coordenada c : tresCasillas) {
            if (!casillasAtacadas.contains(c.getTextoCanonico())) {
                algunaNueva = true;
                break;
            }
        }
        if (!algunaNueva) {
            throw new DomainValidationException("MISIL_SIN_CASILLAS_NUEVAS",
                    "Misil desde " + inicio.getTextoCanonico() + ": las tres casillas ya fueron atacadas. No se consumió.");
        }
    }

    public void validarPrecondicionesTerminarTurno() {
        validarPuedeActuarEnTurno();
        if (puntosRestantes >= AppConfig.PUNTOS_POR_TURNO) {
            throw new DomainValidationException("CIERRE_TURNO_INVALIDO",
                    "Terminar turno solo se admite después de consumir al menos un punto en el turno.");
        }
    }

    public String obtenerAliasPorId(String jugadorId) {
        if (jugadorId == null) {
            return "N/A";
        }
        return aliasPorJugadorId.getOrDefault(jugadorId, jugadorId);
    }

    // --- Getters encapsulados (colecciones inmodificables) ---

    public String getPartidaId() {
        return partidaId;
    }

    public String getCodigoIngresoCreador() {
        return codigoIngresoCreador;
    }

    public void setCodigoIngresoCreador(String codigoIngresoCreador) {
        this.codigoIngresoCreador = codigoIngresoCreador;
    }

    public String getEstado() {
        return estado;
    }

    public int getRevision() {
        return revision;
    }

    public String getModo() {
        return modo;
    }

    public int getTamano() {
        return tamano;
    }

    public int getTurnoNumero() {
        return turnoNumero;
    }

    public int getRonda() {
        return ronda;
    }

    public String getJugadorActualId() {
        return jugadorActualId;
    }

    public int getPuntosRestantes() {
        return puntosRestantes;
    }

    public String getInicioTurno() {
        return inicioTurno;
    }

    public String getGanadorId() {
        return ganadorId;
    }

    public String getMiJugadorId() {
        return miJugadorId;
    }

    public String getMiAlias() {
        return miAlias;
    }

    public int getMisSonaresRestantes() {
        return misSonaresRestantes;
    }

    public int getMisMisilesRestantes() {
        return misMisilesRestantes;
    }

    public int getMisImpactos() {
        return misImpactos;
    }

    public int getMisCasillasAtacadasConteo() {
        return misCasillasAtacadasConteo;
    }

    public String getRivalJugadorId() {
        return rivalJugadorId;
    }

    public String getRivalAlias() {
        return rivalAlias;
    }

    public int getBarcosEnemigosHundidosConteo() {
        return barcosEnemigosHundidosConteo;
    }

    public TableroMatriz getTableroPropio() {
        return tableroPropio;
    }

    public TableroMatriz getTableroAtaques() {
        return tableroAtaques;
    }

    public List<BarcoModelo> getBarcosPropios() {
        return Collections.unmodifiableList(barcosPropios);
    }

    public List<BarcoModelo> getBarcosEnemigosHundidos() {
        return Collections.unmodifiableList(barcosEnemigosHundidos);
    }

    public List<ObservacionSonarModelo> getSonaresPropios() {
        return Collections.unmodifiableList(sonaresPropios);
    }

    public Set<String> getCasillasAtacadas() {
        return Collections.unmodifiableSet(casillasAtacadas);
    }

    public Map<String, BarcoModelo> getBarcosPropiosPorTipo() {
        return Collections.unmodifiableMap(barcosPropiosPorTipo);
    }
}
