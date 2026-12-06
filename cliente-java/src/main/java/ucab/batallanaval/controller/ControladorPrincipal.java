package ucab.batallanaval.controller;

import java.util.UUID;
import ucab.batallanaval.client.ApiException;
import ucab.batallanaval.client.ClienteApi;
import ucab.batallanaval.dto.ApiDtos.EstadisticasDTO;
import ucab.batallanaval.dto.ApiDtos.JugadorDTO;
import ucab.batallanaval.dto.ApiDtos.ListaPartidasDTO;
import ucab.batallanaval.dto.ApiDtos.PartidaCreadaDTO;
import ucab.batallanaval.dto.ApiDtos.ResumenPartidaDTO;
import ucab.batallanaval.dto.ApiDtos.SesionDTO;
import ucab.batallanaval.dto.ApiDtos.VistaPartidaDTO;
import ucab.batallanaval.model.SesionModelo;
import ucab.batallanaval.view.VistaJuego;
import ucab.batallanaval.view.VistaJuego.CredencialesInput;
import ucab.batallanaval.view.VistaJuego.DatosRegistroInput;

/**
 * Controlador MVC Principal de cuentas, sesiones y ciclo de partidas (Sección 8, 10, 13 y 27).
 *
 * Responsabilidad:
 * - Coordinar el menú inicial (Registrar, Iniciar sesión, Salir).
 * - Coordinar el menú de sesión autenticada (Crear partida, Unirse con código, Mis partidas, Estadísticas, Ayuda, Cerrar sesión).
 * - Delegar la gestión de una partida abierta a ControladorPartida.
 */
public class ControladorPrincipal {

    private final SesionModelo sesion;
    private final VistaJuego vista;
    private final ClienteApi clienteApi;
    private final ControladorPartida controladorPartida;

    public ControladorPrincipal(SesionModelo sesion, VistaJuego vista, ClienteApi clienteApi) {
        this.sesion = sesion;
        this.vista = vista;
        this.clienteApi = clienteApi;
        this.controladorPartida = new ControladorPartida(sesion, vista, clienteApi);
    }

    public void ejecutarAplicacion() {
        boolean ejecutando = true;
        while (ejecutando) {
            if (!sesion.estaAutenticado()) {
                int opcion = vista.mostrarMenuPrincipal();
                switch (opcion) {
                    case 1 -> registrarCuenta();
                    case 2 -> iniciarSesion();
                    case 0 -> {
                        vista.mostrarMensaje("Gracias por jugar Batalla Naval Táctica. ¡Hasta pronto!");
                        ejecutando = false;
                    }
                    default -> vista.mostrarMensaje("Opción inválida. Seleccione 1, 2 o 0.");
                }
            } else {
                int opcionSesion = vista.mostrarMenuSesion(sesion.getAlias());
                switch (opcionSesion) {
                    case 1 -> crearPartida();
                    case 2 -> unirseConCodigo();
                    case 3 -> misPartidasYContinuar();
                    case 4 -> consultarEstadisticas();
                    case 5 -> vista.mostrarReglasYAyuda();
                    case 0 -> cerrarSesion();
                    default -> vista.mostrarMensaje("Opción inválida. Seleccione entre 0 y 5.");
                }
            }
        }
    }

    private void registrarCuenta() {
        DatosRegistroInput datos = vista.pedirDatosRegistro();
        try {
            JugadorDTO creado = clienteApi.registrarJugador(datos.nombre(), datos.alias(), datos.password());
            vista.mostrarMensaje("Cuenta registrada exitosamente: " + creado.nombre
                    + " | Alias: " + creado.alias + " | ID: " + creado.jugadorId);
        } catch (ApiException ex) {
            vista.mostrarErrorDominioORed(ex.getCodigo(), ex.getMensajeServidor(), null);
        }
    }

    private void iniciarSesion() {
        CredencialesInput creds = vista.pedirCredencialesLogin(null);
        try {
            SesionDTO dto = clienteApi.iniciarSesion(creds.alias(), creds.password());
            sesion.iniciarSesionDesdeDTO(dto);
            vista.mostrarMensaje("Sesión iniciada como " + sesion.getNombre() + " (@" + sesion.getAlias() + ").");
        } catch (ApiException ex) {
            vista.mostrarErrorDominioORed(ex.getCodigo(), ex.getMensajeServidor(), null);
        }
    }

    private void crearPartida() {
        UUID requestId = UUID.randomUUID();
        while (true) {
            try {
                PartidaCreadaDTO creada = clienteApi.crearPartida(sesion.getToken(), requestId);
                vista.mostrarPartidaCreada(creada);
                controladorPartida.gestionarPartida(creada.partidaId, creada.codigo);
                return;
            } catch (ApiException ex) {
                if (ex.esNoAutenticado401()) {
                    vista.mostrarErrorDominioORed(ex.getCodigo(), ex.getMensajeServidor(), null);
                    sesion.cerrarSesionLocal();
                    return;
                }
                if (ex.requiereConservarSolicitudPendiente()) {
                    vista.mostrarErrorDominioORed(ex.getCodigo(), ex.getMensajeServidor(), null);
                    if (vista.confirmarReintentoOperacionPendiente("CREAR_PARTIDA (requestId=" + requestId + ")")) {
                        continue;
                    }
                    return;
                }
                vista.mostrarErrorDominioORed(ex.getCodigo(), ex.getMensajeServidor(), null);
                return;
            }
        }
    }

    private void unirseConCodigo() {
        String codigo = vista.pedirCodigoIngreso();
        if (codigo.isBlank()) {
            vista.mostrarMensaje("El código no puede estar vacío.");
            return;
        }
        UUID requestId = UUID.randomUUID();
        while (true) {
            try {
                VistaPartidaDTO vistaPartida = clienteApi.unirseAPartida(sesion.getToken(), requestId, codigo);
                vista.mostrarMensaje("Ingreso confirmado a la partida " + vistaPartida.partidaId + " (revisión " + vistaPartida.revision + ").");
                controladorPartida.gestionarPartida(vistaPartida.partidaId, null);
                return;
            } catch (ApiException ex) {
                if (ex.esNoAutenticado401()) {
                    vista.mostrarErrorDominioORed(ex.getCodigo(), ex.getMensajeServidor(), null);
                    sesion.cerrarSesionLocal();
                    return;
                }
                if (ex.requiereConservarSolicitudPendiente()) {
                    vista.mostrarErrorDominioORed(ex.getCodigo(), ex.getMensajeServidor(), null);
                    if (vista.confirmarReintentoOperacionPendiente("UNIRSE_PARTIDA código " + codigo)) {
                        continue;
                    }
                    return;
                }
                vista.mostrarErrorDominioORed(ex.getCodigo(), ex.getMensajeServidor(), null);
                return;
            }
        }
    }

    private void misPartidasYContinuar() {
        try {
            ListaPartidasDTO lista = clienteApi.listarPartidas(sesion.getToken(), null);
            sesion.actualizarCachePartidas(lista.partidas);
            String seleccionadaId = vista.seleccionarPartidaDeLista(lista.partidas);
            if (seleccionadaId != null) {
                String codigoCreador = sesion.buscarPartidaPorId(seleccionadaId)
                        .map( (ResumenPartidaDTO r) -> r.codigo )
                        .orElse(null);
                controladorPartida.gestionarPartida(seleccionadaId, codigoCreador);
            }
        } catch (ApiException ex) {
            if (ex.esNoAutenticado401()) {
                sesion.cerrarSesionLocal();
            }
            vista.mostrarErrorDominioORed(ex.getCodigo(), ex.getMensajeServidor(), null);
        }
    }

    private void consultarEstadisticas() {
        try {
            EstadisticasDTO stats = clienteApi.consultarMisEstadisticas(sesion.getToken());
            vista.mostrarEstadisticasPersonales(sesion.getAlias(), stats);
        } catch (ApiException ex) {
            if (ex.esNoAutenticado401()) {
                sesion.cerrarSesionLocal();
            }
            vista.mostrarErrorDominioORed(ex.getCodigo(), ex.getMensajeServidor(), null);
        }
    }

    private void cerrarSesion() {
        try {
            clienteApi.cerrarSesionActual(sesion.getToken());
        } catch (ApiException ignored) {
            // Si ya estaba vencida en el servidor, igual limpiamos la sesión en memoria local
        } finally {
            String alias = sesion.getAlias();
            sesion.cerrarSesionLocal();
            vista.mostrarMensaje("Sesión cerrada correctamente para " + alias + ".");
        }
    }
}
