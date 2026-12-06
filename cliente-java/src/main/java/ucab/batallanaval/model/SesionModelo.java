package ucab.batallanaval.model;

import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import ucab.batallanaval.dto.ApiDtos.ParticipanteDTO;
import ucab.batallanaval.dto.ApiDtos.ResumenPartidaDTO;
import ucab.batallanaval.dto.ApiDtos.SesionDTO;

/**
 * Modelo de Sesión de la instancia cliente Java (Sección 13, 15 y 27).
 *
 * - Conserva el token Bearer en memoria por instancia (nunca en variables globales estáticas ni impreso en pantalla).
 * - Utiliza un MAPA (Map<String, ResumenPartidaDTO>) para indexar y buscar partidas propias por partidaId en O(1).
 */
public class SesionModelo {

    private String token;
    private String jugadorId;
    private String nombre;
    private String alias;

    /**
     * ESTRUCTURA DE DATOS 4 (parte A): MAPA (Map<String, ResumenPartidaDTO>)
     * Justificación: Permite buscar por clave (partidaId) cualquier partida del jugador en tiempo O(1)
     * preservando el orden de inserción (creación descendente) mediante LinkedHashMap.
     */
    private final Map<String, ResumenPartidaDTO> partidasPorId = new LinkedHashMap<>();

    public void iniciarSesionDesdeDTO(SesionDTO dto) {
        if (dto == null || dto.token == null || dto.jugador == null) {
            throw new DomainValidationException("SESION_INVALIDA", "Datos de sesión incompletos.");
        }
        this.token = dto.token;
        this.jugadorId = dto.jugador.jugadorId;
        this.nombre = dto.jugador.nombre;
        this.alias = dto.jugador.alias;
    }

    public void cerrarSesionLocal() {
        this.token = null;
        this.jugadorId = null;
        this.nombre = null;
        this.alias = null;
        this.partidasPorId.clear();
    }

    public boolean estaAutenticado() {
        return token != null && !token.isBlank() && jugadorId != null;
    }

    public void actualizarCachePartidas(List<ResumenPartidaDTO> lista) {
        this.partidasPorId.clear();
        if (lista != null) {
            for (ResumenPartidaDTO item : lista) {
                if (item != null && item.partidaId != null) {
                    this.partidasPorId.put(item.partidaId, item);
                }
            }
        }
    }

    public Optional<ResumenPartidaDTO> buscarPartidaPorId(String partidaId) {
        if (partidaId == null) {
            return Optional.empty();
        }
        return Optional.ofNullable(partidasPorId.get(partidaId.trim()));
    }

    public Map<String, ResumenPartidaDTO> getPartidasPorId() {
        return Collections.unmodifiableMap(partidasPorId);
    }

    public String getToken() {
        return token;
    }

    public String getJugadorId() {
        return jugadorId;
    }

    public String getNombre() {
        return nombre;
    }

    public String getAlias() {
        return alias;
    }

    public static String formatearParticipantes(List<ParticipanteDTO> participantes) {
        if (participantes == null || participantes.isEmpty()) {
            return "Sin participantes";
        }
        if (participantes.size() == 1) {
            return participantes.get(0).alias + " (esperando rival)";
        }
        return participantes.get(0).alias + " contra " + participantes.get(1).alias;
    }
}
