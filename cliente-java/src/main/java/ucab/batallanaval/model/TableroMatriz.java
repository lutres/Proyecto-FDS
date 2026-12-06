package ucab.batallanaval.model;

import java.util.List;
import ucab.batallanaval.config.AppConfig;

/**
 * ESTRUCTURA DE DATOS 1: MATRIZ (char[10][10]) (Sección 13 y 36).
 *
 * Justificación académica:
 * El tablero de juego tiene dimensiones fijas de 10 filas (1..10) por 10 columnas (A..J).
 * Utilizar una matriz bidimensional char[][] garantiza acceso espacial directo en tiempo O(1)
 * mediante índices (fila, columna), localidad en memoria y verificación estricta de límites.
 * Además, ofrece copias defensivas para que la Vista nunca pueda mutar directamente la matriz del Modelo.
 */
public final class TableroMatriz {

    private final char[][] casillas;

    public TableroMatriz(char simboloInicial) {
        this.casillas = new char[AppConfig.TAMANO_TABLERO][AppConfig.TAMANO_TABLERO];
        for (int f = 0; f < AppConfig.TAMANO_TABLERO; f++) {
            for (int c = 0; c < AppConfig.TAMANO_TABLERO; c++) {
                this.casillas[f][c] = simboloInicial;
            }
        }
    }

    public TableroMatriz(List<String> filasServidor) {
        if (filasServidor == null || filasServidor.size() != AppConfig.TAMANO_TABLERO) {
            throw new DomainValidationException("TABLERO_INVALIDO", "El tablero debe contener exactamente 10 filas.");
        }
        this.casillas = new char[AppConfig.TAMANO_TABLERO][AppConfig.TAMANO_TABLERO];
        for (int f = 0; f < AppConfig.TAMANO_TABLERO; f++) {
            String linea = filasServidor.get(f);
            if (linea == null || linea.length() != AppConfig.TAMANO_TABLERO) {
                throw new DomainValidationException("TABLERO_INVALIDO",
                        "La fila " + (f + 1) + " del tablero no contiene 10 columnas.");
            }
            for (int c = 0; c < AppConfig.TAMANO_TABLERO; c++) {
                this.casillas[f][c] = linea.charAt(c);
            }
        }
    }

    public char obtenerSimbolo(int fila, int columna) {
        if (fila < 0 || fila >= AppConfig.TAMANO_TABLERO || columna < 0 || columna >= AppConfig.TAMANO_TABLERO) {
            throw new IndexOutOfBoundsException("Coordenada fuera de la matriz 10x10.");
        }
        return casillas[fila][columna];
    }

    public char obtenerSimbolo(Coordenada coord) {
        return obtenerSimbolo(coord.getFila(), coord.getColumna());
    }

    /**
     * Devuelve una copia defensiva de la matriz 10x10 para cumplir con la regla MVC:
     * "La Vista no modifica listas o matrices del modelo directamente".
     */
    public char[][] obtenerCopiaMatriz() {
        char[][] copia = new char[AppConfig.TAMANO_TABLERO][AppConfig.TAMANO_TABLERO];
        for (int f = 0; f < AppConfig.TAMANO_TABLERO; f++) {
            System.arraycopy(this.casillas[f], 0, copia[f], 0, AppConfig.TAMANO_TABLERO);
        }
        return copia;
    }
}
