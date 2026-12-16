package ma.medrestore.gateway;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.cloud.gateway.filter.GatewayFilterChain;
import org.springframework.cloud.gateway.filter.GlobalFilter;
import org.springframework.core.Ordered;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.server.reactive.ServerHttpRequest;
import org.springframework.stereotype.Component;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.web.reactive.function.client.WebClient;
import org.springframework.web.server.ServerWebExchange;
import reactor.core.publisher.Mono;

import java.time.Duration;
import java.time.Instant;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.regex.Pattern;

@Component
public class GatewayAccessFilter implements GlobalFilter, Ordered {
    private static final Logger LOG = LoggerFactory.getLogger(GatewayAccessFilter.class);
    private static final String UUID_PART = "[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}";
    private static final Map<String, Pattern> ALLOWED = Map.of(
            "POST", Pattern.compile("^/api/(?:auth/(?:register|login|refresh|logout)|assets|restorations(?:/" + UUID_PART + "/retry)?)$"),
            "GET", Pattern.compile("^/api/(?:users/me|admin/users|assets(?:/" + UUID_PART + "(?:/(?:preview|download))?)?|restorations(?:/" + UUID_PART + ")?|models)$"),
            "PATCH", Pattern.compile("^/api/(?:users/me|admin/users/" + UUID_PART + "/(?:status|roles))$"),
            "DELETE", Pattern.compile("^/api/assets/" + UUID_PART + "$"));

    private final TokenVerifier verifier;
    private final ObjectMapper json;
    private final WebClient identity;
    private final String serviceToken;
    private final String validationUrl;

    GatewayAccessFilter(TokenVerifier verifier, ObjectMapper json,
                        @Value("${GATEWAY_SERVICE_TOKEN}") String serviceToken,
                        @Value("${gateway.identity-validation-url:http://identity-service:8081/internal/auth/session/validate}") String validationUrl) {
        this.verifier = verifier;
        this.json = json;
        this.serviceToken = serviceToken;
        this.validationUrl = validationUrl;
        this.identity = WebClient.create();
    }

    @Override public int getOrder() { return -100; }

    @Override
    public Mono<Void> filter(ServerWebExchange exchange, GatewayFilterChain chain) {
        String path = exchange.getRequest().getURI().getRawPath();
        HttpMethod method = exchange.getRequest().getMethod();
        if (method == null || !ALLOWED.getOrDefault(method.name(), Pattern.compile("(?!)")).matcher(path).matches())
            return problem(exchange, HttpStatus.NOT_FOUND, "NOT_FOUND", "Route unavailable");

        boolean publicAuth = "POST".equals(method.name()) && (path.equals("/api/auth/register")
                || path.equals("/api/auth/login") || path.equals("/api/auth/refresh"));
        String authorization = exchange.getRequest().getHeaders().getFirst(HttpHeaders.AUTHORIZATION);
        ServerHttpRequest.Builder forwarded = exchange.getRequest().mutate().headers(headers -> {
            headers.remove("X-Service-Token");
            headers.set("X-Service-Token", serviceToken);
        });
        if (publicAuth) return chain.filter(exchange.mutate().request(forwarded.build()).build());

        final TokenVerifier.Claims claims;
        try { claims = verifier.verify(authorization); }
        catch (IllegalArgumentException e) { return problem(exchange, HttpStatus.UNAUTHORIZED, "INVALID_SESSION", "Sign in required"); }

        return identity.post().uri(validationUrl).header(HttpHeaders.AUTHORIZATION, authorization)
                .header("X-Service-Token", serviceToken).exchangeToMono(response -> {
                    if (response.statusCode().value() == 401) return Mono.error(new InvalidSession());
                    if (!response.statusCode().is2xxSuccessful()) {
                        LOG.warn("Identity session validation returned HTTP {}", response.statusCode().value());
                        return Mono.error(new IdentityUnavailable());
                    }
                    return response.bodyToMono(String.class).map(body -> {
                        try { return json.readTree(body); }
                        catch (Exception e) { throw new IdentityUnavailable(); }
                    });
                }).timeout(Duration.ofSeconds(3))
                .map(session -> {
                    try {
                        UUID userId = UUID.fromString(session.path("userId").asText());
                        UUID sessionId = UUID.fromString(session.path("sessionId").asText());
                        Instant expiry = Instant.parse(session.path("expiresAt").asText());
                        JsonNode currentRoles = session.path("roles");
                        Set<String> names = new HashSet<>();
                        if (!currentRoles.isArray()) throw new IllegalArgumentException();
                        currentRoles.forEach(role -> names.add(role.asText()));
                        if (!userId.equals(claims.userId()) || !sessionId.equals(claims.sessionId())
                                || !expiry.isAfter(Instant.now()) || !names.equals(claims.roles()))
                            throw new InvalidSession();
                    } catch (InvalidSession e) { throw e;
                    } catch (Exception e) { throw new IdentityUnavailable(); }
                    return session;
                })
                .onErrorResume(InvalidSession.class, e -> problem(exchange, HttpStatus.UNAUTHORIZED, "INVALID_SESSION", "Sign in required").then(Mono.empty()))
                .onErrorResume(e -> {
                    LOG.warn("Identity session validation failed: {}", e.getClass().getSimpleName());
                    return problem(exchange, HttpStatus.SERVICE_UNAVAILABLE, "DEPENDENCY_UNAVAILABLE", "Identity service unavailable").then(Mono.empty());
                })
                .flatMap(session -> {
                    boolean admin = path.startsWith("/api/admin/");
                    boolean user = path.startsWith("/api/assets") || path.startsWith("/api/restorations") || path.equals("/api/models");
                    if (admin && !claims.roles().contains("ROLE_ADMIN") || user && !claims.roles().contains("ROLE_USER"))
                        return problem(exchange, HttpStatus.FORBIDDEN, "FORBIDDEN", "Insufficient role");
                    return chain.filter(exchange.mutate().request(forwarded.build()).build());
                });
    }

    private Mono<Void> problem(ServerWebExchange exchange, HttpStatus status, String code, String detail) {
        try {
            var response = exchange.getResponse();
            response.setStatusCode(status);
            response.getHeaders().setContentType(MediaType.parseMediaType("application/problem+json"));
            response.getHeaders().setCacheControl("no-store");
            if (status == HttpStatus.UNAUTHORIZED) response.getHeaders().set(HttpHeaders.WWW_AUTHENTICATE, "Bearer");
            byte[] body = json.writeValueAsBytes(Map.of("type", "about:blank", "title", status.getReasonPhrase(),
                    "status", status.value(), "detail", detail, "code", code,
                    "instance", exchange.getRequest().getPath().value()));
            return response.writeWith(Mono.just(response.bufferFactory().wrap(body)));
        } catch (Exception e) { return Mono.error(e); }
    }
    private static final class InvalidSession extends RuntimeException {}
    private static final class IdentityUnavailable extends RuntimeException {}
}
