package ucab.batallanaval.patterns.command;

import ucab.batallanaval.dto.ApiDtos.AccionRequestDTO;
import ucab.batallanaval.model.Coordenada;
import ucab.batallanaval.model.PartidaModelo;

/**
 * Comando concreto para la acción DISPARO (costo 1 punto).
 */
public final class DisparoCommand extends BaseAccionCommand {

    private final Coordenada coordenada;

    public DisparoCommand(int revisionBase, Coordenada coordenada) {
        super(revisionBase, "DISPARO");
        this.coordenada = coordenada;
    }

    public Coordenada getCoordenada() {
        return coordenada;
    }

    @Override
    public String getDescripcionHumana() {
        return "DISPARO a " + coordenada.getTextoCanonico() + " (revisionBase=" + getRevisionBase() + ")";
    }

    @Override
    public void validarEnModelo(PartidaModelo modelo) {
        modelo.validarPrecondicionesDisparo(coordenada);
    }

    @Override
    public AccionRequestDTO construirDtoSolicitud() {
        return AccionRequestDTO.crearDisparo(getRequestId(), getRevisionBase(), coordenada.getTextoCanonico());
    }
}
