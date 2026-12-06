package ucab.batallanaval.model;

/**
 * Excepción de validación de invariantes y reglas locales del Modelo Java (MVC).
 */
public class DomainValidationException extends RuntimeException {

    private final String codigo;

    public DomainValidationException(String codigo, String mensaje) {
        super(mensaje);
        this.codigo = codigo;
    }

    public String getCodigo() {
        return codigo;
    }
}
