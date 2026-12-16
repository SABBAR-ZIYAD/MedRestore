package ma.medrestore.asset.asset;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

class OfficialResultAuthorizationTest {
    @Test
    void acceptsOnlyMatchingOfficialResultAndFailsClosed() throws Exception {
        UUID job = UUID.randomUUID(), result = UUID.randomUUID(), owner = UUID.randomUUID();
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/internal/restorations/", exchange -> {
            boolean validToken = "asset-test-token".equals(exchange.getRequestHeaders().getFirst("X-Service-Token"));
            String response = "{\"jobId\":\"" + job + "\",\"resultAssetId\":\"" + result + "\"}";
            int status = validToken && exchange.getRequestURI().getQuery().contains("ownerId=" + owner)
                    ? 200 : 404;
            byte[] body = response.getBytes(StandardCharsets.UTF_8);
            exchange.sendResponseHeaders(status, body.length);
            try (var output = exchange.getResponseBody()) { output.write(body); }
        });
        server.start();
        try {
            var authorization = new OfficialResultAuthorization(new ObjectMapper(),
                    "http://127.0.0.1:" + server.getAddress().getPort(), "asset-test-token");
            assertDoesNotThrow(() -> authorization.require(job, result, owner));
            ResponseStatusException mismatch = assertThrows(ResponseStatusException.class,
                    () -> authorization.require(job, UUID.randomUUID(), owner));
            assertEquals(HttpStatus.SERVICE_UNAVAILABLE, mismatch.getStatusCode());
        } finally {
            server.stop(0);
        }
        var unavailable = new OfficialResultAuthorization(new ObjectMapper(),
                "http://127.0.0.1:" + server.getAddress().getPort(), "asset-test-token");
        assertEquals(HttpStatus.SERVICE_UNAVAILABLE, assertThrows(ResponseStatusException.class,
                () -> unavailable.require(job, result, owner)).getStatusCode());
    }
}
