package ucab.batallanaval.patterns.command;

import ucab.batallanaval.dto.ApiDtos.AccionRequestDTO;
import ucab.batallanaval.model.Coordenada;
import ucab.batallanaval.model.PartidaModelo;

/**
 * Comando concreto para la acción SONAR (costo 2 puntos, 2 usos por partida).
 */
public final class SonarCommand extends BaseAccionCommand {

    private final Coordenada centro;

    public SonarCommand(int revisionBase, Coordenada centro) {
        super(revisionBase, "SONAR");
        this.centro = centro;
    }

    public Coordenada getCentro() {
        return centro;
    }

    @Override
    public String getDescripcionHumana() {
        return "SONAR en centro " + centro.getTextoCanonico() + " (revisionBase=" + getRevisionBase() + ")";
    }

    @Override
    public void validarEnModelo(PartidaModelo modelo) {
        modelo.validarPrecondicionesSonar(centro);
    }

    @Override
    public AccionRequestDTO construirDtoSolicitud() {
        return AccionRequestDTO.crearSonar(getRequestId(), getRevisionBase(), centro.getTextoCanonico());
    }
}
