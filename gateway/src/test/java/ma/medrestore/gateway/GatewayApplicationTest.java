package ma.medrestore.gateway;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.cloud.gateway.route.RouteLocator;
import org.springframework.context.ApplicationContext;
import org.springframework.http.HttpStatus;
import org.springframework.mock.http.server.reactive.MockServerHttpRequest;
import org.springframework.mock.web.server.MockServerWebExchange;
import reactor.core.publisher.Mono;
import java.util.concurrent.atomic.AtomicReference;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.KeyPairGenerator;
import java.util.Base64;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest
class GatewayApplicationTest {
    private static final String TEST_KEY = createTestKey();
    @DynamicPropertySource
    static void properties(DynamicPropertyRegistry registry) {
        registry.add("JWT_PUBLIC_KEY_PATH", () -> TEST_KEY);
        registry.add("GATEWAY_SERVICE_TOKEN", () -> "synthetic-gateway-token");
    }

    private static String createTestKey() {
        try {
            var pair = KeyPairGenerator.getInstance("RSA").generateKeyPair();
            var path = Files.createTempFile("gateway-test-public-", ".pem");
            String pem = "-----BEGIN PUBLIC KEY-----\n"
                    + Base64.getMimeEncoder(64, new byte[]{'\n'}).encodeToString(pair.getPublic().getEncoded())
                    + "\n-----END PUBLIC KEY-----\n";
            Files.writeString(path, pem, StandardCharsets.US_ASCII);
            path.toFile().deleteOnExit();
            return path.toString();
        } catch (Exception e) { throw new IllegalStateException(e); }
    }
    @Autowired
    private ApplicationContext context;
    @Autowired
    private GatewayAccessFilter access;

    @Test
    void startsReactiveGatewayWithThreeServiceRoutes() {
        RouteLocator routes = context.getBean(RouteLocator.class);
        assertThat(routes.getRoutes().collectList().block()).hasSize(3);
    }

    @Test
    void uploadPathRequiresAuthenticationAndInternalPathIsHidden() {
        var upload = MockServerWebExchange.from(MockServerHttpRequest.post("/api/assets"));
        access.filter(upload, exchange -> Mono.empty()).block();
        assertThat(upload.getResponse().getStatusCode()).isEqualTo(HttpStatus.UNAUTHORIZED);

        var internal = MockServerWebExchange.from(MockServerHttpRequest.post("/internal/auth/session/validate"));
        access.filter(internal, exchange -> Mono.empty()).block();
        assertThat(internal.getResponse().getStatusCode()).isEqualTo(HttpStatus.NOT_FOUND);
    }

    @Test
    void publicLoginOverwritesCallerServiceToken() {
        var request = MockServerHttpRequest.post("/api/auth/login")
                .header("X-Service-Token", "untrusted-caller-token");
        var exchange = MockServerWebExchange.from(request);
        var forwarded = new AtomicReference<String>();
        access.filter(exchange, next -> {
            forwarded.set(next.getRequest().getHeaders().getFirst("X-Service-Token"));
            return Mono.empty();
        }).block();
        assertThat(forwarded.get()).isEqualTo("synthetic-gateway-token");
    }
}
