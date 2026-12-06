package ucab.batallanaval.model;

/**
 * Entidad inmutable del Modelo que representa una observación privada de Sonar del propio jugador.
 */
public final class ObservacionSonarModelo {

    private final String centro;
    private final int segmentosIntactos;
    private final int turnoNumero;
    private final String fecha;

    public ObservacionSonarModelo(String centro, int segmentosIntactos, int turnoNumero, String fecha) {
        this.centro = centro;
        this.segmentosIntactos = segmentosIntactos;
        this.turnoNumero = turnoNumero;
        this.fecha = fecha;
    }

    public String getCentro() {
        return centro;
    }

    public int getSegmentosIntactos() {
        return segmentosIntactos;
    }

    public int getTurnoNumero() {
        return turnoNumero;
    }

    public String getFecha() {
        return fecha;
    }
}
