package ucab.batallanaval;

import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import ucab.batallanaval.client.ApiException;
import ucab.batallanaval.client.ClienteApi;
import ucab.batallanaval.config.AppConfig;
import ucab.batallanaval.dto.ApiDtos.PartidaCreadaDTO;
import ucab.batallanaval.dto.ApiDtos.RespuestaAccionDTO;
import ucab.batallanaval.dto.ApiDtos.SaludDTO;
import ucab.batallanaval.dto.ApiDtos.SesionDTO;
import ucab.batallanaval.dto.ApiDtos.VistaPartidaDTO;
import ucab.batallanaval.model.Coordenada;
import ucab.batallanaval.model.PartidaModelo;
import ucab.batallanaval.model.SesionModelo;
import ucab.batallanaval.patterns.command.DisparoCommand;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Prueba de integración de extremo a extremo (Java ClienteApi + Modelo + Command <-> FastAPI Uvicorn + SQLite).
 */
class EndToEndJavaPythonTest {

    @Test
    void testIntegracionDosClientesJavaContraServidorPython() throws Exception {
        Path pythonExe = Path.of("..", "backend", ".venv", "Scripts", "python.exe").toAbsolutePath().normalize();
        if (!Files.exists(pythonExe)) {
            return; // En caso de entorno distinto
        }
        Path tempDb = Files.createTempFile("e2e_batalla_naval_", ".db");
        int port = 18089;

        ProcessBuilder pb = new ProcessBuilder(
                pythonExe.toString(), "-m", "uvicorn", "app.main:app",
                "--host", "127.0.0.1", "--port", String.valueOf(port)
        );
        pb.directory(new File("../backend").getCanonicalFile());
        pb.environment().put("BATALLA_NAVAL_DB_PATH", tempDb.toAbsolutePath().toString());
        pb.redirectErrorStream(true);

        Process serverProcess = pb.start();
        try {
            AppConfig config = new AppConfig("http://127.0.0.1:" + port + "/api/v1", 5, 10);
            ClienteApi clienteApi = new ClienteApi(config);

            // Esperar a que Uvicorn esté disponible
            SaludDTO salud = null;
            for (int i = 0; i < 30; i++) {
                try {
                    salud = clienteApi.consultarSalud();
                    if (salud != null && salud.disponible) {
                        break;
                    }
                } catch (ApiException ignored) {
                    Thread.sleep(200);
                }
            }
            assertNotNull(salud, "El servidor FastAPI no respondió a GET /salud");
            assertEquals(1, salud.versionContrato);

            // Registrar e iniciar sesión con dos instancias de SesionModelo independientes (Ana y Luis)
            clienteApi.registrarJugador("Ana Pérez", "ana_e2e", "ClaveAna2026");
            clienteApi.registrarJugador("Luis Gómez", "luis_e2e", "ClaveLuis2026");

            SesionModelo sesionAna = new SesionModelo();
            SesionDTO dtoAna = clienteApi.iniciarSesion("ana_e2e", "ClaveAna2026");
            sesionAna.iniciarSesionDesdeDTO(dtoAna);

            SesionModelo sesionLuis = new SesionModelo();
            SesionDTO dtoLuis = clienteApi.iniciarSesion("luis_e2e", "ClaveLuis2026");
            sesionLuis.iniciarSesionDesdeDTO(dtoLuis);

            // Ana crea partida y Luis se une con el código
            PartidaCreadaDTO creada = clienteApi.crearPartida(sesionAna.getToken(), UUID.randomUUID());
            assertEquals("ESPERANDO_JUGADOR", creada.estado);
            assertEquals(0, creada.revision);

            VistaPartidaDTO vistaLuis = clienteApi.unirseAPartida(sesionLuis.getToken(), UUID.randomUUID(), creada.codigo);
            assertEquals("EN_CURSO", vistaLuis.estado);
            assertEquals(1, vistaLuis.revision);

            // Sincronizar los dos PartidaModelo de Java
            PartidaModelo modeloAna = new PartidaModelo();
            modeloAna.sincronizarConVistaServidor(clienteApi.obtenerVistaPartida(sesionAna.getToken(), creada.partidaId));

            PartidaModelo modeloLuis = new PartidaModelo();
            modeloLuis.sincronizarConVistaServidor(vistaLuis);

            // Determinar quién tiene el primer turno sorteado y ejecutar un DisparoCommand
            SesionModelo actorSesion = modeloAna.esMiTurno() ? sesionAna : sesionLuis;
            PartidaModelo actorModelo = modeloAna.esMiTurno() ? modeloAna : modeloLuis;

            DisparoCommand comandoDisparo = new DisparoCommand(actorModelo.getRevision(), Coordenada.parsear("D4"));
            comandoDisparo.validarEnModelo(actorModelo);

            RespuestaAccionDTO resp1 = comandoDisparo.ejecutar(clienteApi, actorSesion.getToken(), creada.partidaId);
            assertEquals(2, resp1.revision);

            // Reintentar exactamente el mismo DisparoCommand (idempotencia por requestId)
            RespuestaAccionDTO respReintento = comandoDisparo.ejecutar(clienteApi, actorSesion.getToken(), creada.partidaId);
            assertEquals(resp1.revision, respReintento.revision);
            assertEquals(resp1.requestId, respReintento.requestId);

            actorModelo.sincronizarConVistaServidor(respReintento.vista);
            assertTrue(actorModelo.getCasillasAtacadas().contains("D4"));
            assertEquals(1, actorModelo.getPuntosRestantes());
        } finally {
            serverProcess.destroyForcibly();
            serverProcess.waitFor();
            Files.deleteIfExists(tempDb);
        }
    }
}
