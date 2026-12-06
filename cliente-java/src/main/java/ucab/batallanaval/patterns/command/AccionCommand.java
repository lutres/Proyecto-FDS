package ucab.batallanaval.patterns.command;

import java.util.UUID;
import ucab.batallanaval.client.ApiException;
import ucab.batallanaval.client.ClienteApi;
import ucab.batallanaval.dto.ApiDtos.AccionRequestDTO;
import ucab.batallanaval.dto.ApiDtos.RespuestaAccionDTO;
import ucab.batallanaval.model.PartidaModelo;

/**
 * PATRÓN DE DISEÑO 1: COMMAND (Sección 13, 27 y Anexo A).
 *
 * Representa una solicitud de acción táctica (DISPARO, SONAR, MISIL, TERMINAR_TURNO)
 * como un objeto independiente que encapsula:
 * - Su propio identificador de operación lógica (UUID requestId).
 * - La versión del estado utilizada para decidir (revisionBase).
 * - La validación de precondiciones sobre el Modelo.
 * - El cuerpo de la petición HTTP que se conserva intacto en memoria para reintentos idempotentes.
 */
public interface AccionCommand {

    UUID getRequestId();

    int getRevisionBase();

    String getTipo();

    String getDescripcionHumana();

    void validarEnModelo(PartidaModelo modelo);

    AccionRequestDTO construirDtoSolicitud();

    RespuestaAccionDTO ejecutar(ClienteApi clienteApi, String token, String partidaId) throws ApiException;
}
