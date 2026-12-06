package ucab.batallanaval.model;

/**
 * Orientación permitida para el ataque con misil lineal de tres casillas.
 */
public enum Orientacion {
    HORIZONTAL,
    VERTICAL;

    public static Orientacion parsear(String entrada) {
        if (entrada == null) {
            throw new DomainValidationException("ORIENTACION_INVALIDA", "Debe indicar la orientación (HORIZONTAL o VERTICAL).");
        }
        String limpia = entrada.trim().toUpperCase();
        if ("H".equals(limpia) || "HORIZONTAL".equals(limpia) || "1".equals(limpia)) {
            return HORIZONTAL;
        }
        if ("V".equals(limpia) || "VERTICAL".equals(limpia) || "2".equals(limpia)) {
            return VERTICAL;
        }
        throw new DomainValidationException("ORIENTACION_INVALIDA",
                "Orientación inválida '" + entrada + "'. Use HORIZONTAL (H) o VERTICAL (V).");
    }
}
