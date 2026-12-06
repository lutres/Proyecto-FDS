package ucab.batallanaval.patterns.factory;

import ucab.batallanaval.model.PartidaModelo;
import ucab.batallanaval.patterns.command.AccionCommand;
import ucab.batallanaval.patterns.command.TerminarTurnoCommand;
import ucab.batallanaval.view.VistaJuego;

/**
 * Creador concreto (Factory Method) para la acción TERMINAR_TURNO.
 */
public final class TerminarTurnoCommandFactory extends AccionCommandFactory {

    @Override
    public AccionCommand crearComando(PartidaModelo modelo, VistaJuego vista) {
        return new TerminarTurnoCommand(modelo.getRevision());
    }
}
