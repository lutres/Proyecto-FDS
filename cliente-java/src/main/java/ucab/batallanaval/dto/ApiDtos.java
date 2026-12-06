package ucab.batallanaval.dto;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.List;
import java.util.UUID;

/**
 * Objetos de Transferencia de Datos (DTO) para serializar/deserializar JSON con Jackson
 * siguiendo exactamente el contrato de /api/v1 (Sección 14 a 20 y Anexo C).
 */
public final class ApiDtos {

    private ApiDtos() {
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class SaludDTO {
        public boolean disponible;
        public int versionContrato;
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class ErrorApiDTO {
        public String codigo;
        public String mensaje;
        public Integer revisionActual;
    }

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public static class RegistroRequestDTO {
        public String nombre;
        public String alias;
        public String password;

        public RegistroRequestDTO() {
        }

        public RegistroRequestDTO(String nombre, String alias, String password) {
            this.nombre = nombre;
            this.alias = alias;
            this.password = password;
        }
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class JugadorDTO {
        public String jugadorId;
        public String nombre;
        public String alias;
    }

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public static class LoginRequestDTO {
        public String alias;
        public String password;

        public LoginRequestDTO() {
        }

        public LoginRequestDTO(String alias, String password) {
            this.alias = alias;
            this.password = password;
        }
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class SesionDTO {
        public String token;
        public String tipo;
        public int expiraEnSegundos;
        public JugadorDTO jugador;
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class EstadisticasDTO {
        public String jugadorId;
        public int partidasFinalizadas;
        public int victorias;
        public int derrotas;
        public int impactos;
        public int casillasAtacadas;
        public double precision;
    }

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public static class CrearPartidaRequestDTO {
        public UUID requestId;

        public CrearPartidaRequestDTO() {
        }

        public CrearPartidaRequestDTO(UUID requestId) {
            this.requestId = requestId;
        }
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class PartidaCreadaDTO {
        public String partidaId;
        public String codigo;
        public String estado;
        public int revision;
        public String modo;
        public int tamano;
        public String creadorId;
    }

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public static class UnirseRequestDTO {
        public UUID requestId;
        public String codigo;

        public UnirseRequestDTO() {
        }

        public UnirseRequestDTO(UUID requestId, String codigo) {
            this.requestId = requestId;
            this.codigo = codigo;
        }
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class ParticipanteDTO {
        public String jugadorId;
        public String alias;
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class ResumenPartidaDTO {
        public String partidaId;
        public String estado;
        public String modo;
        public int tamano;
        public List<ParticipanteDTO> participantes;
        public int turnoNumero;
        public String jugadorActualId;
        public int revision;
        public String creadaEn;
        public String codigo;
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class ListaPartidasDTO {
        public List<ResumenPartidaDTO> partidas;
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class YoDTO {
        public String jugadorId;
        public String alias;
        public int sonaresRestantes;
        public int misilesRestantes;
        public int impactos;
        public int casillasAtacadas;
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class RivalDTO {
        public String jugadorId;
        public String alias;
        public int barcosHundidos;
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class BarcoPropioDTO {
        public String tipo;
        public List<String> casillas;
        public List<String> impactos;
        public boolean hundido;
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class BarcoHundidoDTO {
        public String tipo;
        public List<String> casillas;
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class SonarPropioDTO {
        public String centro;
        public int segmentosIntactos;
        public int turnoNumero;
        public String fecha;
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class VistaPartidaDTO {
        public String partidaId;
        public String estado;
        public int revision;
        public String modo;
        public int tamano;
        public List<ParticipanteDTO> participantes;
        public List<ParticipanteDTO> orden;
        public int turnoNumero;
        public int ronda;
        public String jugadorActualId;
        public int puntosRestantes;
        public String inicioTurno;
        public YoDTO yo;
        public RivalDTO rival;
        public List<String> tableroPropio;
        public List<String> tableroAtaques;
        public List<BarcoPropioDTO> barcosPropios;
        public List<BarcoHundidoDTO> barcosEnemigosHundidos;
        public List<SonarPropioDTO> sonaresPropios;
        public String ganadorId;
    }

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public static class AccionRequestDTO {
        @JsonProperty("requestId")
        public UUID requestId;

        @JsonProperty("revisionBase")
        public int revisionBase;

        @JsonProperty("tipo")
        public String tipo;

        @JsonProperty("coordenada")
        public String coordenada;

        @JsonProperty("centro")
        public String centro;

        @JsonProperty("inicio")
        public String inicio;

        @JsonProperty("orientacion")
        public String orientacion;

        public AccionRequestDTO() {
        }

        public static AccionRequestDTO crearDisparo(UUID requestId, int revisionBase, String coordenada) {
            AccionRequestDTO dto = new AccionRequestDTO();
            dto.requestId = requestId;
            dto.revisionBase = revisionBase;
            dto.tipo = "DISPARO";
            dto.coordenada = coordenada;
            return dto;
        }

        public static AccionRequestDTO crearSonar(UUID requestId, int revisionBase, String centro) {
            AccionRequestDTO dto = new AccionRequestDTO();
            dto.requestId = requestId;
            dto.revisionBase = revisionBase;
            dto.tipo = "SONAR";
            dto.centro = centro;
            return dto;
        }

        public static AccionRequestDTO crearMisil(UUID requestId, int revisionBase, String inicio, String orientacion) {
            AccionRequestDTO dto = new AccionRequestDTO();
            dto.requestId = requestId;
            dto.revisionBase = revisionBase;
            dto.tipo = "MISIL";
            dto.inicio = inicio;
            dto.orientacion = orientacion;
            return dto;
        }

        public static AccionRequestDTO crearTerminarTurno(UUID requestId, int revisionBase) {
            AccionRequestDTO dto = new AccionRequestDTO();
            dto.requestId = requestId;
            dto.revisionBase = revisionBase;
            dto.tipo = "TERMINAR_TURNO";
            return dto;
        }
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class ResultadoCasillaDTO {
        public String coordenada;
        public String resultado;
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class ResultadoAccionDetalleDTO {
        public String tipo;
        public List<ResultadoCasillaDTO> casillas;
        public List<BarcoHundidoDTO> barcosHundidos;
        public String centro;
        public Integer segmentosIntactos;
        public Boolean cierraTurno;
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class RespuestaAccionDTO {
        public UUID requestId;
        public int revision;
        public ResultadoAccionDetalleDTO resultado;
        public VistaPartidaDTO vista;
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class EventoHistorialDTO {
        public int eventoId;
        public int turnoNumero;
        public int ronda;
        public String actorId;
        public String tipo;
        public String fecha;
        public List<ResultadoCasillaDTO> casillas;
        public List<BarcoHundidoDTO> barcosHundidos;
        public String centro;
        public Integer segmentosIntactos;
        public Integer duracionTurnoSegundos;
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class HistorialDTO {
        public String partidaId;
        public List<EventoHistorialDTO> eventos;
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class ResumenParticipanteFinalDTO {
        public String jugadorId;
        public String alias;
        public int turnosJugados;
        public int impactos;
        public int casillasAtacadas;
        public int barcosHundidos;
        public double precision;
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public static class ResultadoPartidaDTO {
        public String partidaId;
        public String estado;
        public String ganadorId;
        public String finalizadaEn;
        public List<ResumenParticipanteFinalDTO> participantes;
    }
}
