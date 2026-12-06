package ucab.batallanaval.config;

import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Properties;

/**
 * Concentra las constantes de URL, timeouts, tamaño del tablero y costos de acciones (Sección 2 y 27).
 * Carga la configuración desde archivo externo ./config.properties, classpath o variables de entorno.
 * Ninguna vista, controlador o entidad contiene URLs ni reglas mágicas dispersas.
 */
public final class AppConfig {

    public static final String MODO_FIJO = "TACTICO";
    public static final int TAMANO_TABLERO = 10;
    public static final int PUNTOS_POR_TURNO = 2;
    public static final int COSTO_DISPARO = 1;
    public static final int COSTO_SONAR = 2;
    public static final int COSTO_MISIL = 2;
    public static final int COSTO_TERMINAR_TURNO = 0;

    private final String baseUrl;
    private final int connectTimeoutSeconds;
    private final int requestTimeoutSeconds;

    public AppConfig() {
        Properties props = new Properties();
        cargarDesdeClasspath(props);
        cargarDesdeArchivoExterno(props, Path.of("config.properties"));

        String envUrl = System.getenv("BATALLA_NAVAL_BASE_URL");
        String rawUrl = (envUrl != null && !envUrl.isBlank())
                ? envUrl.trim()
                : props.getProperty("api.baseUrl", "http://127.0.0.1:8000/api/v1").trim();

        if (rawUrl.endsWith("/")) {
            rawUrl = rawUrl.substring(0, rawUrl.length() - 1);
        }
        this.baseUrl = rawUrl;
        this.connectTimeoutSeconds = parseIntSafe(props.getProperty("api.connectTimeoutSeconds"), 5);
        this.requestTimeoutSeconds = parseIntSafe(props.getProperty("api.requestTimeoutSeconds"), 10);
    }

    public AppConfig(String baseUrl, int connectTimeoutSeconds, int requestTimeoutSeconds) {
        this.baseUrl = baseUrl.endsWith("/") ? baseUrl.substring(0, baseUrl.length() - 1) : baseUrl;
        this.connectTimeoutSeconds = connectTimeoutSeconds;
        this.requestTimeoutSeconds = requestTimeoutSeconds;
    }

    private void cargarDesdeClasspath(Properties props) {
        try (InputStream in = AppConfig.class.getClassLoader().getResourceAsStream("config.properties")) {
            if (in != null) {
                props.load(in);
            }
        } catch (IOException ignored) {
        }
    }

    private void cargarDesdeArchivoExterno(Properties props, Path path) {
        if (Files.exists(path) && Files.isRegularFile(path)) {
            try (InputStream in = new FileInputStream(path.toFile())) {
                props.load(in);
            } catch (IOException ignored) {
            }
        }
    }

    private int parseIntSafe(String val, int fallback) {
        if (val == null || val.isBlank()) {
            return fallback;
        }
        try {
            return Integer.parseInt(val.trim());
        } catch (NumberFormatException e) {
            return fallback;
        }
    }

    public String getBaseUrl() {
        return baseUrl;
    }

    public int getConnectTimeoutSeconds() {
        return connectTimeoutSeconds;
    }

    public int getRequestTimeoutSeconds() {
        return requestTimeoutSeconds;
    }
}
