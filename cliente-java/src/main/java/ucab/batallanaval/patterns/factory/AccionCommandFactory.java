package ucab.batallanaval.patterns.factory;

import ucab.batallanaval.model.PartidaModelo;
import ucab.batallanaval.patterns.command.AccionCommand;
import ucab.batallanaval.view.VistaJuego;

/**
 * PATRÓN DE DISEÑO 2: FACTORY METHOD (Sección 13 y Anexo A).
 *
 * Define el método de construcción abstracto crearComando(...) para instanciar las variantes
 * polimórficas de AccionCommand (Disparo, Sonar, Misil y TerminarTurno) sin condicionales
 * repartidos por la Vista ni el Controlador.
 */
public abstract class AccionCommandFactory {

    /**
     * Método plantilla que verifica que sea el turno del usuario, construye la variante concreta
     * mediante el Factory Method y valida sus precondiciones sobre el Modelo antes de retornar el Command.
     */
    public final AccionCommand construirYValidar(PartidaModelo modelo, VistaJuego vista) {
        modelo.validarPuedeActuarEnTurno();
        AccionCommand comando = crearComando(modelo, vista);
        comando.validarEnModelo(modelo);
        return comando;
    }

    /**
     * Factory Method implementado por cada creador concreto.
     */
    public abstract AccionCommand crearComando(PartidaModelo modelo, VistaJuego vista);
}
