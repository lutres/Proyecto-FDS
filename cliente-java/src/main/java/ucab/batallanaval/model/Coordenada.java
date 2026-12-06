package ucab.batallanaval.model;

import java.util.ArrayList;
import java.util.List;
import java.util.Objects;
import java.util.regex.Pattern;

/**
 * Entidad de valor inmutable que representa una coordenada del tablero 10x10 (Sección 2, 5, 6 y 7).
 * Normaliza únicamente espacios laterales y minúsculas a mayúsculas, y valida con ^[A-J](?:[1-9]|10)$.
 * Analiza toda la parte numérica (de modo que A10 sea fila 10 / índice 9 y nunca el segundo carácter aislado).
 */
public final class Coordenada {

    private static final Pattern PATRON_CANONICO = Pattern.compile("^[A-J](?:[1-9]|10)$");
    private static final String COLUMNAS = "ABCDEFGHIJ";

    private final int fila;     // 0..9 (corresponde a filas 1..10)
    private final int columna;  // 0..9 (corresponde a columnas A..J)
    private final String textoCanonico;

    private Coordenada(int fila, int columna, String textoCanonico) {
        this.fila = fila;
        this.columna = columna;
        this.textoCanonico = textoCanonico;
    }

    public static Coordenada parsear(String entradaCruda) {
        if (entradaCruda == null) {
            throw new DomainValidationException("COORDENADA_INVALIDA", "La coordenada no puede ser nula.");
        }
        String limpia = entradaCruda.trim().toUpperCase();
        if (!PATRON_CANONICO.matcher(limpia).matches()) {
            throw new DomainValidationException(
                    "COORDENADA_INVALIDA",
                    "Coordenada '" + entradaCruda + "' inválida. Debe estar entre A1 y J10 (sin ceros a la izquierda ni espacios internos)."
            );
        }
        int colIdx = COLUMNAS.indexOf(limpia.charAt(0));
        int numFila = Integer.parseInt(limpia.substring(1));
        int filaIdx = numFila - 1;
        return new Coordenada(filaIdx, colIdx, limpia);
    }

    public static Coordenada desdeIndices(int fila, int columna) {
        if (fila < 0 || fila >= 10 || columna < 0 || columna >= 10) {
            throw new DomainValidationException("COORDENADA_FUERA_TABLERO", "Índices fuera del tablero 10x10.");
        }
        String texto = "" + COLUMNAS.charAt(columna) + (fila + 1);
        return new Coordenada(fila, columna, texto);
    }

    /**
     * Condición de Sonar (Sección 6):
     * El centro debe estar en las columnas B a I (índices 1..8) y filas 2 a 9 (índices 1..8)
     * para mantener las nueve casillas 3x3 dentro del tablero.
     */
    public boolean esCentroSonarValido() {
        return fila >= 1 && fila <= 8 && columna >= 1 && columna <= 8;
    }

    /**
     * Condición de Misil lineal (Sección 7):
     * HORIZONTAL: columna inicial entre A y H (índices 0..7).
     * VERTICAL: fila inicial entre 1 y 8 (índices 0..7).
     */
    public boolean esInicioMisilValido(Orientacion orientacion) {
        if (orientacion == Orientacion.HORIZONTAL) {
            return columna >= 0 && columna <= 7;
        }
        return fila >= 0 && fila <= 7;
    }

    public List<Coordenada> calcularCasillasMisil(Orientacion orientacion) {
        if (!esInicioMisilValido(orientacion)) {
            throw new DomainValidationException(
                    "MISIL_FUERA_DE_TABLERO",
                    "Misil desde " + textoCanonico + " " + orientacion.name().toLowerCase() + ": sale del tablero. No se consumió."
            );
        }
        List<Coordenada> resultado = new ArrayList<>(3);
        for (int i = 0; i < 3; i++) {
            if (orientacion == Orientacion.HORIZONTAL) {
                resultado.add(desdeIndices(fila, columna + i));
            } else {
                resultado.add(desdeIndices(fila + i, columna));
            }
        }
        return resultado;
    }

    public int getFila() {
        return fila;
    }

    public int getColumna() {
        return columna;
    }

    public String getTextoCanonico() {
        return textoCanonico;
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (!(o instanceof Coordenada that)) return false;
        return fila == that.fila && columna == that.columna;
    }

    @Override
    public int hashCode() {
        return Objects.hash(fila, columna);
    }

    @Override
    public String toString() {
        return textoCanonico;
    }
}
