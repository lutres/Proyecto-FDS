package ucab.batallanaval.model;

import java.util.Collections;
import java.util.List;

/**
 * Entidad inmutable del Modelo que representa un barco propio (o enemigo hundido).
 */
public final class BarcoModelo {

    private final String tipo;
    private final List<String> casillas;
    private final List<String> impactos;
    private final boolean hundido;

    public BarcoModelo(String tipo, List<String> casillas, List<String> impactos, boolean hundido) {
        this.tipo = tipo;
        this.casillas = casillas != null ? List.copyOf(casillas) : Collections.emptyList();
        this.impactos = impactos != null ? List.copyOf(impactos) : Collections.emptyList();
        this.hundido = hundido;
    }

    public String getTipo() {
        return tipo;
    }

    public List<String> getCasillas() {
        return casillas;
    }

    public List<String> getImpactos() {
        return impactos;
    }

    public boolean isHundido() {
        return hundido;
    }

    public int getLongitud() {
        return casillas.size();
    }
}
