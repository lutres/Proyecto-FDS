package ucab.batallanaval.client;

/**
 * Excepción que traduce un rechazo HTTP del servidor ({codigo, mensaje, revisionActual?})
 * o un fallo de transporte/timeout en información estructurada para el Controlador MVC (Sección 20 y 27).
 */
public class ApiException extends Exception {

    private final int statusCode;
    private final String codigo;
    private final String mensajeServidor;
    private final Integer revisionActual;
    private final boolean falloTransporteOTimeout;

    public ApiException(int statusCode, String codigo, String mensajeServidor, Integer revisionActual) {
        super(mensajeServidor);
        this.statusCode = statusCode;
        this.codigo = codigo != null ? codigo : "ERROR_HTTP_" + statusCode;
        this.mensajeServidor = mensajeServidor != null ? mensajeServidor : "Error del servidor.";
        this.revisionActual = revisionActual;
        this.falloTransporteOTimeout = false;
    }

    public ApiException(String codigo, String mensajeTransporte, Throwable cause) {
        super(mensajeTransporte, cause);
        this.statusCode = 0;
        this.codigo = codigo;
        this.mensajeServidor = mensajeTransporte;
        this.revisionActual = null;
        this.falloTransporteOTimeout = true;
    }

    public int getStatusCode() {
        return statusCode;
    }

    public String getCodigo() {
        return codigo;
    }

    public String getMensajeServidor() {
        return mensajeServidor;
    }

    public Integer getRevisionActual() {
        return revisionActual;
    }

    /**
     * Indica si el fallo requiere conservar la operación pendiente para reintentar con el mismo UUID
     * (timeout de red, error de conexión o 503 PERSISTENCIA_NO_DISPONIBLE, según Sección 27 paso 7).
     */
    public boolean requiereConservarSolicitudPendiente() {
        if (falloTransporteOTimeout) {
            return true;
        }
        return statusCode == 503 && !"GENERACION_FALLIDA".equals(codigo);
    }

    public boolean esNoAutenticado401() {
        return statusCode == 401;
    }

    public boolean esRevisionDesactualizada409() {
        return statusCode == 409 && "REVISION_DESACTUALIZADA".equals(codigo);
    }
}
