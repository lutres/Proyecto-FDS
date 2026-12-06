package ucab.batallanaval.patterns.command;

import java.util.UUID;
import ucab.batallanaval.client.ApiException;
import ucab.batallanaval.client.ClienteApi;
import ucab.batallanaval.dto.ApiDtos.AccionRequestDTO;
import ucab.batallanaval.dto.ApiDtos.RespuestaAccionDTO;

/**
 * Clase base abstracta para los comandos de acción táctica.
 * Garantiza que requestId y revisionBase permanezcan inmutables durante los reintentos (Sección 26 y 27).
 */
public abstract class BaseAccionCommand implements AccionCommand {

    private final UUID requestId;
    private final int revisionBase;
    private final String tipo;

    protected BaseAccionCommand(int revisionBase, String tipo) {
        this(UUID.randomUUID(), revisionBase, tipo);
    }

    protected BaseAccionCommand(UUID requestId, int revisionBase, String tipo) {
        this.requestId = requestId;
        this.revisionBase = revisionBase;
        this.tipo = tipo;
    }

    @Override
    public final UUID getRequestId() {
        return requestId;
    }

    @Override
    public final int getRevisionBase() {
        return revisionBase;
    }

    @Override
    public final String getTipo() {
        return tipo;
    }

    @Override
    public final RespuestaAccionDTO ejecutar(ClienteApi clienteApi, String token, String partidaId) throws ApiException {
        AccionRequestDTO payload = construirDtoSolicitud();
        return clienteApi.enviarAccion(token, partidaId, payload);
    }
}
