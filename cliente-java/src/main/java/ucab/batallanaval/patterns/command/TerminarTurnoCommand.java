package ucab.batallanaval.patterns.command;

import ucab.batallanaval.dto.ApiDtos.AccionRequestDTO;
import ucab.batallanaval.model.PartidaModelo;

/**
 * Comando concreto para la acción TERMINAR_TURNO (costo 0 puntos, requiere haber gastado al menos 1 punto).
 */
public final class TerminarTurnoCommand extends BaseAccionCommand {

    public TerminarTurnoCommand(int revisionBase) {
        super(revisionBase, "TERMINAR_TURNO");
    }

    @Override
    public String getDescripcionHumana() {
        return "TERMINAR_TURNO (revisionBase=" + getRevisionBase() + ")";
    }

    @Override
    public void validarEnModelo(PartidaModelo modelo) {
        modelo.validarPrecondicionesTerminarTurno();
    }

    @Override
    public AccionRequestDTO construirDtoSolicitud() {
        return AccionRequestDTO.crearTerminarTurno(getRequestId(), getRevisionBase());
    }
}
