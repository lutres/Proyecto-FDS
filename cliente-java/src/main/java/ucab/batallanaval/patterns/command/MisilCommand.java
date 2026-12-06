package ucab.batallanaval.patterns.command;

import ucab.batallanaval.dto.ApiDtos.AccionRequestDTO;
import ucab.batallanaval.model.Coordenada;
import ucab.batallanaval.model.Orientacion;
import ucab.batallanaval.model.PartidaModelo;

/**
 * Comando concreto para la acción MISIL lineal (costo 2 puntos, 1 uso por partida).
 */
public final class MisilCommand extends BaseAccionCommand {

    private final Coordenada inicio;
    private final Orientacion orientacion;

    public MisilCommand(int revisionBase, Coordenada inicio, Orientacion orientacion) {
        super(revisionBase, "MISIL");
        this.inicio = inicio;
        this.orientacion = orientacion;
    }

    public Coordenada getInicio() {
        return inicio;
    }

    public Orientacion getOrientacion() {
        return orientacion;
    }

    @Override
    public String getDescripcionHumana() {
        return "MISIL desde " + inicio.getTextoCanonico() + " " + orientacion.name() + " (revisionBase=" + getRevisionBase() + ")";
    }

    @Override
    public void validarEnModelo(PartidaModelo modelo) {
        modelo.validarPrecondicionesMisil(inicio, orientacion);
    }

    @Override
    public AccionRequestDTO construirDtoSolicitud() {
        return AccionRequestDTO.crearMisil(getRequestId(), getRevisionBase(), inicio.getTextoCanonico(), orientacion.name());
    }
}
