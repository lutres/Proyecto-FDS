package ucab.batallanaval;

import ucab.batallanaval.client.ClienteApi;
import ucab.batallanaval.config.AppConfig;
import ucab.batallanaval.controller.ControladorPrincipal;
import ucab.batallanaval.model.SesionModelo;
import ucab.batallanaval.view.VistaConsola;
import ucab.batallanaval.view.VistaJuego;

/**
 * Punto de entrada de la aplicación cliente Java por consola para Batalla Naval Táctica (Fase 1).
 *
 * Ensambla la arquitectura MVC (SesionModelo + VistaConsola + ControladorPrincipal + ClienteApi).
 * Cada proceso de terminal mantiene su propia instancia de SesionModelo sin variables estáticas compartidas.
 */
public final class Main {

    private Main() {
    }

    public static void main(String[] args) {
        AppConfig config = new AppConfig();
        ClienteApi clienteApi = new ClienteApi(config);
        SesionModelo sesionModelo = new SesionModelo();
        VistaJuego vistaConsola = new VistaConsola();

        ControladorPrincipal controlador = new ControladorPrincipal(sesionModelo, vistaConsola, clienteApi);
        controlador.ejecutarAplicacion();
    }
}
