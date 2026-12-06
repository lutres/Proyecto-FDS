package ucab.batallanaval.view;

import java.util.List;
import ucab.batallanaval.dto.ApiDtos.EstadisticasDTO;
import ucab.batallanaval.dto.ApiDtos.EventoHistorialDTO;
import ucab.batallanaval.dto.ApiDtos.PartidaCreadaDTO;
import ucab.batallanaval.dto.ApiDtos.RespuestaAccionDTO;
import ucab.batallanaval.dto.ApiDtos.ResultadoPartidaDTO;
import ucab.batallanaval.dto.ApiDtos.ResumenPartidaDTO;
import ucab.batallanaval.model.PartidaModelo;

/**
 * Contrato de la Vista dentro de la arquitectura MVC (Sección 10, 13 y 29).
 *
 * Permite desacoplar completamente el Modelo y los Controladores de la interfaz por consola,
 * de forma que en la Fase 2 pueda sustituirse por una implementación JavaFX sin cambiar la lógica.
 */
public interface VistaJuego {

    record DatosRegistroInput(String nombre, String alias, String password) {
    }

    record CredencialesInput(String alias, String password) {
    }

    int mostrarMenuPrincipal();

    int mostrarMenuSesion(String aliasJugador);

    int mostrarMenuPartida(PartidaModelo partida, boolean hayOperacionPendiente, String descripcionPendiente);

    DatosRegistroInput pedirDatosRegistro();

    CredencialesInput pedirCredencialesLogin(String aliasFijoOpcional);

    String pedirCodigoIngreso();

    String seleccionarPartidaDeLista(List<ResumenPartidaDTO> partidas);

    String pedirCoordenada(String etiqueta);

    String pedirOrientacionMisil();

    boolean confirmarReintentoOperacionPendiente(String descripcionOperacion);

    void mostrarPartidaCreada(PartidaCreadaDTO creada);

    void mostrarTablerosYEstado(PartidaModelo partida);

    void mostrarConfirmacionAccion(RespuestaAccionDTO respuesta, PartidaModelo partidaActualizada);

    void mostrarHistorial(PartidaModelo partida, List<EventoHistorialDTO> eventos);

    void mostrarEstadisticasPersonales(String alias, EstadisticasDTO stats);

    void mostrarResumenPartidaFinalizada(PartidaModelo partida, ResultadoPartidaDTO resultado);

    void mostrarPantallaEsperaRival(PartidaModelo partida);

    void mostrarReglasYAyuda();

    void mostrarMensaje(String mensaje);

    void mostrarErrorDominioORed(String codigo, String mensaje, Integer revisionActual);
}
