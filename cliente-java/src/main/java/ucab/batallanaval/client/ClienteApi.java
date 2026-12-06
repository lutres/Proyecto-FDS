package ucab.batallanaval.client;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.net.http.HttpTimeoutException;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.UUID;
import ucab.batallanaval.config.AppConfig;
import ucab.batallanaval.dto.ApiDtos.AccionRequestDTO;
import ucab.batallanaval.dto.ApiDtos.CrearPartidaRequestDTO;
import ucab.batallanaval.dto.ApiDtos.ErrorApiDTO;
import ucab.batallanaval.dto.ApiDtos.EstadisticasDTO;
import ucab.batallanaval.dto.ApiDtos.HistorialDTO;
import ucab.batallanaval.dto.ApiDtos.JugadorDTO;
import ucab.batallanaval.dto.ApiDtos.ListaPartidasDTO;
import ucab.batallanaval.dto.ApiDtos.LoginRequestDTO;
import ucab.batallanaval.dto.ApiDtos.PartidaCreadaDTO;
import ucab.batallanaval.dto.ApiDtos.RegistroRequestDTO;
import ucab.batallanaval.dto.ApiDtos.RespuestaAccionDTO;
import ucab.batallanaval.dto.ApiDtos.ResultadoPartidaDTO;
import ucab.batallanaval.dto.ApiDtos.SaludDTO;
import ucab.batallanaval.dto.ApiDtos.SesionDTO;
import ucab.batallanaval.dto.ApiDtos.UnirseRequestDTO;
import ucab.batallanaval.dto.ApiDtos.VistaPartidaDTO;

/**
 * Componente ClienteApi Java (Sección 13, 14 y 27).
 * Responsabilidad: HTTP con java.net.http.HttpClient, serialización JSON con Jackson,
 * encabezado Authorization: Bearer, tiempos máximos (5s conexión, 10s petición) y traducción de errores.
 */
public class ClienteApi {

    private final AppConfig config;
    private final HttpClient httpClient;
    private final ObjectMapper objectMapper;

    public ClienteApi(AppConfig config) {
        this.config = config;
        this.httpClient = HttpClient.newBuilder()
                .version(HttpClient.Version.HTTP_1_1)
                .connectTimeout(Duration.ofSeconds(config.getConnectTimeoutSeconds()))
                .build();
        this.objectMapper = new ObjectMapper();
    }

    public SaludDTO consultarSalud() throws ApiException {
        HttpRequest req = baseRequest("/salud", null).GET().build();
        return enviarYParsear(req, SaludDTO.class, 200);
    }

    public JugadorDTO registrarJugador(String nombre, String alias, String password) throws ApiException {
        RegistroRequestDTO body = new RegistroRequestDTO(nombre, alias, password);
        HttpRequest req = postJsonRequest("/jugadores", null, body);
        return enviarYParsear(req, JugadorDTO.class, 201);
    }

    public SesionDTO iniciarSesion(String alias, String password) throws ApiException {
        LoginRequestDTO body = new LoginRequestDTO(alias, password);
        HttpRequest req = postJsonRequest("/sesiones", null, body);
        return enviarYParsear(req, SesionDTO.class, 200);
    }

    public void cerrarSesionActual(String token) throws ApiException {
        HttpRequest req = baseRequest("/sesiones/actual", token).DELETE().build();
        enviarSinCuerpoRespuesta(req, 204);
    }

    public JugadorDTO consultarMiPerfil(String token) throws ApiException {
        HttpRequest req = baseRequest("/jugadores/me", token).GET().build();
        return enviarYParsear(req, JugadorDTO.class, 200);
    }

    public EstadisticasDTO consultarMisEstadisticas(String token) throws ApiException {
        HttpRequest req = baseRequest("/jugadores/me/estadisticas", token).GET().build();
        return enviarYParsear(req, EstadisticasDTO.class, 200);
    }

    public PartidaCreadaDTO crearPartida(String token, UUID requestId) throws ApiException {
        CrearPartidaRequestDTO body = new CrearPartidaRequestDTO(requestId);
        HttpRequest req = postJsonRequest("/partidas", token, body);
        return enviarYParsear(req, PartidaCreadaDTO.class, 201);
    }

    public ListaPartidasDTO listarPartidas(String token, String filtroEstadoOpcional) throws ApiException {
        String ruta = "/partidas";
        if (filtroEstadoOpcional != null && !filtroEstadoOpcional.isBlank()) {
            ruta += "?estado=" + URLEncoder.encode(filtroEstadoOpcional.trim(), StandardCharsets.UTF_8);
        }
        HttpRequest req = baseRequest(ruta, token).GET().build();
        return enviarYParsear(req, ListaPartidasDTO.class, 200);
    }

    public VistaPartidaDTO unirseAPartida(String token, UUID requestId, String codigo) throws ApiException {
        UnirseRequestDTO body = new UnirseRequestDTO(requestId, codigo);
        HttpRequest req = postJsonRequest("/partidas/unirse", token, body);
        return enviarYParsear(req, VistaPartidaDTO.class, 200);
    }

    public VistaPartidaDTO obtenerVistaPartida(String token, String partidaId) throws ApiException {
        HttpRequest req = baseRequest("/partidas/" + partidaId, token).GET().build();
        return enviarYParsear(req, VistaPartidaDTO.class, 200);
    }

    public RespuestaAccionDTO enviarAccion(String token, String partidaId, AccionRequestDTO solicitudAccion)
            throws ApiException {
        HttpRequest req = postJsonRequest("/partidas/" + partidaId + "/acciones", token, solicitudAccion);
        return enviarYParsear(req, RespuestaAccionDTO.class, 200);
    }

    public HistorialDTO obtenerHistorialPartida(String token, String partidaId) throws ApiException {
        HttpRequest req = baseRequest("/partidas/" + partidaId + "/historial", token).GET().build();
        return enviarYParsear(req, HistorialDTO.class, 200);
    }

    public ResultadoPartidaDTO obtenerResultadoPartida(String token, String partidaId) throws ApiException {
        HttpRequest req = baseRequest("/partidas/" + partidaId + "/resultado", token).GET().build();
        return enviarYParsear(req, ResultadoPartidaDTO.class, 200);
    }

    private HttpRequest.Builder baseRequest(String endpointRelativo, String token) {
        HttpRequest.Builder builder = HttpRequest.newBuilder()
                .uri(URI.create(config.getBaseUrl() + endpointRelativo))
                .timeout(Duration.ofSeconds(config.getRequestTimeoutSeconds()))
                .header("Accept", "application/json");
        if (token != null && !token.isBlank()) {
            builder.header("Authorization", "Bearer " + token);
        }
        return builder;
    }

    private HttpRequest postJsonRequest(String endpointRelativo, String token, Object payload) throws ApiException {
        try {
            String json = objectMapper.writeValueAsString(payload);
            return baseRequest(endpointRelativo, token)
                    .header("Content-Type", "application/json; charset=UTF-8")
                    .POST(HttpRequest.BodyPublishers.ofString(json, StandardCharsets.UTF_8))
                    .build();
        } catch (IOException e) {
            throw new ApiException(422, "ERROR_SERIALIZACION_JSON", "No se pudo serializar la solicitud JSON.", null);
        }
    }

    private <T> T enviarYParsear(HttpRequest req, Class<T> responseType, int expectedStatus) throws ApiException {
        HttpResponse<String> response = ejecutarHttp(req);
        int status = response.statusCode();
        String body = response.body();

        if (status == expectedStatus || (status >= 200 && status < 300)) {
            try {
                T dto = objectMapper.readValue(body, responseType);
                if (dto == null) {
                    throw new ApiException(500, "DTO_VACIO", "La respuesta JSON del servidor está vacía.", null);
                }
                return dto;
            } catch (IOException e) {
                throw new ApiException(500, "JSON_RESPUESTA_INVALIDO",
                        "No se pudo interpretar el DTO JSON devuelto por el servidor.", null);
            }
        }
        throw construirExcepcionDesdeRespuesta(status, body);
    }

    private void enviarSinCuerpoRespuesta(HttpRequest req, int expectedStatus) throws ApiException {
        HttpResponse<String> response = ejecutarHttp(req);
        int status = response.statusCode();
        if (status == expectedStatus || (status >= 200 && status < 300)) {
            return;
        }
        throw construirExcepcionDesdeRespuesta(status, response.body());
    }

    private HttpResponse<String> ejecutarHttp(HttpRequest req) throws ApiException {
        try {
            return httpClient.send(req, HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
        } catch (HttpTimeoutException e) {
            throw new ApiException(
                    "TIMEOUT_RED",
                    "Tiempo de espera agotado al comunicarse con el servidor (" + config.getRequestTimeoutSeconds() + "s).",
                    e
            );
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new ApiException("CONEXION_INTERRUMPIDA", "La operación de red fue interrumpida.", e);
        } catch (IOException e) {
            throw new ApiException(
                    "SERVIDOR_NO_DISPONIBLE",
                    "No se pudo conectar con la API en " + config.getBaseUrl() + ". Verifique que Uvicorn esté activo.",
                    e
            );
        }
    }

    private ApiException construirExcepcionDesdeRespuesta(int status, String body) {
        if (body != null && !body.isBlank()) {
            try {
                ErrorApiDTO errorDto = objectMapper.readValue(body, ErrorApiDTO.class);
                if (errorDto != null && errorDto.codigo != null) {
                    return new ApiException(status, errorDto.codigo, errorDto.mensaje, errorDto.revisionActual);
                }
            } catch (IOException ignored) {
            }
        }
        return new ApiException(status, "ERROR_HTTP_" + status,
                "El servidor rechazó la operación con código HTTP " + status + ".", null);
    }
}
