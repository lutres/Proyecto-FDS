package ucab.batallanaval.patterns.factory;

import ucab.batallanaval.model.Coordenada;
import ucab.batallanaval.model.PartidaModelo;
import ucab.batallanaval.patterns.command.AccionCommand;
import ucab.batallanaval.patterns.command.SonarCommand;
import ucab.batallanaval.view.VistaJuego;

/**
 * Creador concreto (Factory Method) para la acción SONAR.
 */
public final class SonarCommandFactory extends AccionCommandFactory {

    @Override
    public AccionCommand crearComando(PartidaModelo modelo, VistaJuego vista) {
        String entrada = vista.pedirCoordenada("Centro del sonar 3x3 (B2..I9)");
        Coordenada centro = Coordenada.parsear(entrada);
        return new SonarCommand(modelo.getRevision(), centro);
    }
}
