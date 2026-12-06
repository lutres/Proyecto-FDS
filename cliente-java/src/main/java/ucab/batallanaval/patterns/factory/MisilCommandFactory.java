package ucab.batallanaval.patterns.factory;

import ucab.batallanaval.model.Coordenada;
import ucab.batallanaval.model.Orientacion;
import ucab.batallanaval.model.PartidaModelo;
import ucab.batallanaval.patterns.command.AccionCommand;
import ucab.batallanaval.patterns.command.MisilCommand;
import ucab.batallanaval.view.VistaJuego;

/**
 * Creador concreto (Factory Method) para la acción MISIL lineal.
 */
public final class MisilCommandFactory extends AccionCommandFactory {

    @Override
    public AccionCommand crearComando(PartidaModelo modelo, VistaJuego vista) {
        String entradaInicio = vista.pedirCoordenada("Casilla inicial del misil (A1..J10)");
        Coordenada inicio = Coordenada.parsear(entradaInicio);
        String entradaOrientacion = vista.pedirOrientacionMisil();
        Orientacion orientacion = Orientacion.parsear(entradaOrientacion);
        return new MisilCommand(modelo.getRevision(), inicio, orientacion);
    }
}
