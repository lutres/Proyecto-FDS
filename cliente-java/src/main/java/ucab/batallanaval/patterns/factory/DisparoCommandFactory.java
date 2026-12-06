package ucab.batallanaval.patterns.factory;

import ucab.batallanaval.model.Coordenada;
import ucab.batallanaval.model.PartidaModelo;
import ucab.batallanaval.patterns.command.AccionCommand;
import ucab.batallanaval.patterns.command.DisparoCommand;
import ucab.batallanaval.view.VistaJuego;

/**
 * Creador concreto (Factory Method) para la acción DISPARO.
 */
public final class DisparoCommandFactory extends AccionCommandFactory {

    @Override
    public AccionCommand crearComando(PartidaModelo modelo, VistaJuego vista) {
        String entrada = vista.pedirCoordenada("Coordenada de disparo (A1..J10)");
        Coordenada coord = Coordenada.parsear(entrada);
        return new DisparoCommand(modelo.getRevision(), coord);
    }
}
