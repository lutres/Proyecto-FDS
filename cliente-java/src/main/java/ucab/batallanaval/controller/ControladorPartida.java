package ucab.batallanaval.controller;

import java.util.HashMap;
import java.util.Map;
import ucab.batallanaval.client.ApiException;
import ucab.batallanaval.client.ClienteApi;
import ucab.batallanaval.dto.ApiDtos.HistorialDTO;
import ucab.batallanaval.dto.ApiDtos.RespuestaAccionDTO;
import ucab.batallanaval.dto.ApiDtos.ResultadoPartidaDTO;
import ucab.batallanaval.dto.ApiDtos.SesionDTO;
import ucab.batallanaval.dto.ApiDtos.VistaPartidaDTO;
import ucab.batallanaval.model.DomainValidationException;
import ucab.batallanaval.model.PartidaModelo;
import ucab.batallanaval.model.SesionModelo;
import ucab.batallanaval.patterns.command.AccionCommand;
import ucab.batallanaval.patterns.factory.AccionCommandFactory;
import ucab.batallanaval.patterns.factory.DisparoCommandFactory;
import ucab.batallanaval.patterns.factory.MisilCommandFactory;
import ucab.batallanaval.patterns.factory.SonarCommandFactory;
import ucab.batallanaval.patterns.factory.TerminarTurnoCommandFactory;
import ucab.batallanaval.view.VistaJuego;
import ucab.batallanaval.view.VistaJuego.CredencialesInput;

/**
 * Controlador MVC de una Partida Activa (Sección 13 y 27).
 *
 * Responsabilidad:
 * - Coordinar la interacción entre VistaJuego, PartidaModelo y ClienteApi.
 * - Despachar polimórficamente la construcción de acciones usando un Mapa de Factory Methods
 *   (Map<Integer, AccionCommandFactory>) sin condicionales dispersos en la vista.
 * - Ejecutar rigurosamente el Flujo de 8 pasos de una acción (Sección 27):
 *   1. Actualizar GET de la partida y comprobar si el usuario puede actuar.
 *   2. Construir una acción de dominio (Factory Method -> Command) y validar entrada, costo y recurso visibles.
 *   3. Crear UUID para esa operación y guardar en memoria cuerpo y revisionBase (comandoPendiente).
 *   4. Enviar POST con Bearer. No modificar matrices, puntos ni recursos antes de confirmar.
 *   5. Con 200, validar DTO, actualizar el modelo desde vista y presentar resultado.
 *   6. Con 409 de revisión, refrescar y solicitar otra decisión; no transformar automáticamente la acción rechazada en un ataque nuevo.
 *   7. Con timeout o 503, conservar la solicitud pendiente y ofrecer reintentar el mismo cuerpo. Bloquear nuevas mutaciones hasta resolverla.
 *   8. Si una confirmación proviene de un reintento, realizar GET para mostrar el estado más reciente.
 */
public class ControladorPartida {

    private final SesionModelo sesion;
    private final VistaJuego vista;
    private final ClienteApi clienteApi;

    /**
     * ESTRUCTURA DE DATOS 4 (parte B): MAPA (Map<Integer, AccionCommandFactory>)
     * Asocia la opción del menú de partida con su Factory Method concreto sin usar bloques if/else en la vista.
     */
    private final Map<Integer, AccionCommandFactory> fabricasPorOpcion = new HashMap<>();

    private AccionCommand comandoPendiente;

    public ControladorPartida(SesionModelo sesion, VistaJuego vista, ClienteApi clienteApi) {
        this.sesion = sesion;
        this.vista = vista;
        this.clienteApi = clienteApi;

        this.fabricasPorOpcion.put(2, new DisparoCommandFactory());
        this.fabricasPorOpcion.put(3, new SonarCommandFactory());
        this.fabricasPorOpcion.put(4, new MisilCommandFactory());
        this.fabricasPorOpcion.put(7, new TerminarTurnoCommandFactory());
    }

    public void gestionarPartida(String partidaId, String codigoInicialCreadorOpcional) {
        PartidaModelo modelo = new PartidaModelo();
        modelo.setCodigoIngresoCreador(codigoInicialCreadorOpcional);
        this.comandoPendiente = null;

        if (!refrescarEstadoDesdeServidor(modelo, partidaId)) {
            return;
        }
        if (modelo.estaFinalizada()) {
            consultarYMostrarResultadoFinal(modelo);
        }

        boolean enMenuPartida = true;
        while (enMenuPartida && sesion.estaAutenticado()) {
            String descPendiente = comandoPendiente != null ? comandoPendiente.getDescripcionHumana() : null;
            int opcion = vista.mostrarMenuPartida(modelo, comandoPendiente != null, descPendiente);

            switch (opcion) {
                case 1 -> {
                    if (refrescarEstadoDesdeServidor(modelo, partidaId)) {
                        vista.mostrarTablerosYEstado(modelo);
                        if (modelo.estaFinalizada()) {
                            consultarYMostrarResultadoFinal(modelo);
                        }
                    }
                }
                case 2, 3, 4, 7 -> procesarOpcionMutadora(opcion, modelo, partidaId);
                case 5 -> consultarYMostrarHistorial(modelo, partidaId);
                case 6 -> {
                    if (comandoPendiente != null) {
                        resolverSolicitudPendiente(modelo, partidaId);
                    } else if (refrescarEstadoDesdeServidor(modelo, partidaId)) {
                        vista.mostrarMensaje("Estado actualizado (revisión " + modelo.getRevision() + ").");
                        if (modelo.estaFinalizada()) {
                            consultarYMostrarResultadoFinal(modelo);
                        }
                    }
                }
                case 0 -> {
                    vista.mostrarMensaje("Saliendo al menú de sesión. Todas las acciones confirmadas permanecen guardadas.");
                    enMenuPartida = false;
                }
                default -> vista.mostrarMensaje("Opción no válida. Elija entre 0 y 7.");
            }
        }
    }

    private void procesarOpcionMutadora(int opcionMenu, PartidaModelo modelo, String partidaId) {
        // Paso 7: Si existe una solicitud pendiente por timeout o 503, bloquear nuevas mutaciones hasta resolverla
        if (comandoPendiente != null) {
            resolverSolicitudPendiente(modelo, partidaId);
            return;
        }

        // Paso 1: Actualizar GET de la partida y comprobar si el usuario puede actuar
        if (!refrescarEstadoDesdeServidor(modelo, partidaId)) {
            return;
        }
        if (modelo.estaFinalizada()) {
            vista.mostrarMensaje("La partida ya ha finalizado. No se aceptan ataques nuevos.");
            consultarYMostrarResultadoFinal(modelo);
            return;
        }
        if (!modelo.esMiTurno()) {
            vista.mostrarPantallaEsperaRival(modelo);
            return;
        }

        AccionCommandFactory factory = fabricasPorOpcion.get(opcionMenu);
        if (factory == null) {
            return;
        }

        try {
            // Paso 2 y 3: Construir acción de dominio mediante Factory Method, validar entrada/costo/recurso
            // y fijar UUID y revisionBase en el objeto Command.
            AccionCommand nuevoComando = factory.construirYValidar(modelo, vista);
            this.comandoPendiente = nuevoComando;

            // Paso 4..8: Enviar POST con Bearer sin mutar el modelo local antes de confirmar
            enviarComandoAlServidor(modelo, partidaId, nuevoComando, false);
        } catch (DomainValidationException ex) {
            this.comandoPendiente = null;
            vista.mostrarErrorDominioORed(ex.getCodigo(), ex.getMessage(), null);
        }
    }

    private void resolverSolicitudPendiente(PartidaModelo modelo, String partidaId) {
        if (comandoPendiente == null) {
            return;
        }
        boolean deseaReintentar = vista.confirmarReintentoOperacionPendiente(comandoPendiente.getDescripcionHumana());
        if (deseaReintentar) {
            enviarComandoAlServidor(modelo, partidaId, comandoPendiente, true);
        } else {
            vista.mostrarMensaje("La solicitud pendiente se mantiene bloqueando nuevas mutaciones hasta que se resuelva o salga de la partida.");
        }
    }

    private void enviarComandoAlServidor(
            PartidaModelo modelo,
            String partidaId,
            AccionCommand comando,
            boolean provieneDeReintento
    ) {
        try {
            // Paso 4: Enviar POST con Bearer. No modificar matrices, puntos ni recursos antes de confirmar.
            RespuestaAccionDTO respuesta = comando.ejecutar(clienteApi, sesion.getToken(), partidaId);

            // Paso 5: Con 200, limpiar pendiente, validar DTO, actualizar el modelo desde vista y presentar resultado
            this.comandoPendiente = null;
            modelo.sincronizarConVistaServidor(respuesta.vista);
            vista.mostrarConfirmacionAccion(respuesta, modelo);

            // Paso 8: Si una confirmación proviene de un reintento, realizar GET para mostrar el estado más reciente
            if (provieneDeReintento) {
                refrescarEstadoDesdeServidor(modelo, partidaId);
            }

            if (modelo.estaFinalizada()) {
                consultarYMostrarResultadoFinal(modelo);
            }
        } catch (ApiException ex) {
            manejarExcepcionAccion(ex, modelo, partidaId, comando);
        }
    }

    private void manejarExcepcionAccion(
            ApiException ex,
            PartidaModelo modelo,
            String partidaId,
            AccionCommand comandoActivo
    ) {
        if (ex.esNoAutenticado401()) {
            // En caso de 401, permitir iniciar sesión nuevamente y reintentar la operación pendiente con la misma cuenta e id.
            vista.mostrarErrorDominioORed(ex.getCodigo(), ex.getMensajeServidor(), null);
            if (reautenticarMismoParticipante()) {
                enviarComandoAlServidor(modelo, partidaId, comandoActivo, true);
            }
            return;
        }

        if (ex.requiereConservarSolicitudPendiente()) {
            // Paso 7: Con timeout o 503, conservar la solicitud pendiente y ofrecer reintentar el mismo cuerpo.
            this.comandoPendiente = comandoActivo;
            vista.mostrarErrorDominioORed(ex.getCodigo(), ex.getMensajeServidor(), null);
            if (vista.confirmarReintentoOperacionPendiente(comandoActivo.getDescripcionHumana())) {
                enviarComandoAlServidor(modelo, partidaId, comandoActivo, true);
            }
            return;
        }

        // Errores definitivos de validación o conflicto (400, 403, 404, 409, 422): no reservan el requestId
        this.comandoPendiente = null;
        vista.mostrarErrorDominioORed(ex.getCodigo(), ex.getMensajeServidor(), ex.getRevisionActual());

        // Paso 6: Con 409 de revisión (o turno ajeno), refrescar y solicitar otra decisión
        if (ex.esRevisionDesactualizada409() || ex.getStatusCode() == 409) {
            refrescarEstadoDesdeServidor(modelo, partidaId);
            vista.mostrarMensaje("Partida refrescada a la revisión " + modelo.getRevision() + ". Elija su siguiente decisión.");
        }
    }

    public boolean refrescarEstadoDesdeServidor(PartidaModelo modelo, String partidaId) {
        try {
            VistaPartidaDTO dto = clienteApi.obtenerVistaPartida(sesion.getToken(), partidaId);
            modelo.sincronizarConVistaServidor(dto);
            return true;
        } catch (ApiException ex) {
            if (ex.esNoAutenticado401() && reautenticarMismoParticipante()) {
                try {
                    VistaPartidaDTO dto = clienteApi.obtenerVistaPartida(sesion.getToken(), partidaId);
                    modelo.sincronizarConVistaServidor(dto);
                    return true;
                } catch (ApiException ex2) {
                    vista.mostrarErrorDominioORed(ex2.getCodigo(), ex2.getMensajeServidor(), ex2.getRevisionActual());
                    return false;
                }
            }
            vista.mostrarErrorDominioORed(ex.getCodigo(), ex.getMensajeServidor(), ex.getRevisionActual());
            return false;
        }
    }

    private void consultarYMostrarHistorial(PartidaModelo modelo, String partidaId) {
        if (!refrescarEstadoDesdeServidor(modelo, partidaId)) {
            return;
        }
        try {
            HistorialDTO hist = clienteApi.obtenerHistorialPartida(sesion.getToken(), partidaId);
            vista.mostrarHistorial(modelo, hist.eventos);
        } catch (ApiException ex) {
            vista.mostrarErrorDominioORed(ex.getCodigo(), ex.getMensajeServidor(), ex.getRevisionActual());
        }
    }

    private void consultarYMostrarResultadoFinal(PartidaModelo modelo) {
        try {
            ResultadoPartidaDTO resultado = clienteApi.obtenerResultadoPartida(sesion.getToken(), modelo.getPartidaId());
            vista.mostrarResumenPartidaFinalizada(modelo, resultado);
        } catch (ApiException ex) {
            vista.mostrarErrorDominioORed(ex.getCodigo(), ex.getMensajeServidor(), ex.getRevisionActual());
        }
    }

    /**
     * Reautentica al usuario cuando el token vence (401), garantizando que continúe como el mismo participante
     * y nunca como el rival (Sección 27).
     */
    private boolean reautenticarMismoParticipante() {
        String jugadorIdOriginal = sesion.getJugadorId();
        String aliasOriginal = sesion.getAlias();
        CredencialesInput creds = vista.pedirCredencialesLogin(aliasOriginal);
        try {
            SesionDTO nuevaSesion = clienteApi.iniciarSesion(creds.alias(), creds.password());
            if (jugadorIdOriginal != null && !jugadorIdOriginal.equals(nuevaSesion.jugador.jugadorId)) {
                vista.mostrarErrorDominioORed(
                        "CAMBIO_CUENTA_NO_PERMITIDO",
                        "No se permite continuar una partida abierta iniciando sesión como otro participante.",
                        null
                );
                return false;
            }
            sesion.iniciarSesionDesdeDTO(nuevaSesion);
            vista.mostrarMensaje("Sesión renovada correctamente para " + sesion.getAlias() + ".");
            return true;
        } catch (ApiException ex) {
            vista.mostrarErrorDominioORed(ex.getCodigo(), ex.getMensajeServidor(), null);
            sesion.cerrarSesionLocal();
            return false;
        }
    }
}
