package ma.medrestore.gateway;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.KeyFactory;
import java.security.PublicKey;
import java.security.Signature;
import java.security.spec.X509EncodedKeySpec;
import java.time.Instant;
import java.util.Base64;
import java.util.HashSet;
import java.util.Set;
import java.util.UUID;

@Component
public class TokenVerifier {
    public record Claims(UUID userId, UUID sessionId, Set<String> roles) {}
    private final PublicKey key;
    private final ObjectMapper json;

    TokenVerifier(@Value("${JWT_PUBLIC_KEY_PATH}") String path, ObjectMapper json) {
        this.json = json;
        try {
            String pem = Files.readString(Path.of(path), StandardCharsets.US_ASCII)
                    .replace("-----BEGIN PUBLIC KEY-----", "")
                    .replace("-----END PUBLIC KEY-----", "").replaceAll("\\s", "");
            key = KeyFactory.getInstance("RSA").generatePublic(
                    new X509EncodedKeySpec(Base64.getDecoder().decode(pem)));
        } catch (Exception e) {
            throw new IllegalStateException("Unable to load Gateway JWT verification key", e);
        }
    }

    Claims verify(String authorization) {
        try {
            if (authorization == null || !authorization.startsWith("Bearer ")) throw new IllegalArgumentException();
            String[] parts = authorization.substring(7).split("\\.");
            if (parts.length != 3) throw new IllegalArgumentException();
            JsonNode header = decode(parts[0]);
            if (!"RS256".equals(header.path("alg").asText())) throw new IllegalArgumentException();
            Signature signature = Signature.getInstance("SHA256withRSA");
            signature.initVerify(key);
            signature.update((parts[0] + "." + parts[1]).getBytes(StandardCharsets.US_ASCII));
            if (!signature.verify(Base64.getUrlDecoder().decode(parts[2]))) throw new IllegalArgumentException();
            JsonNode claims = decode(parts[1]);
            long now = Instant.now().getEpochSecond();
            if (!"medrestore-identity".equals(claims.path("iss").asText())
                    || !"medrestore-api".equals(claims.path("aud").asText())
                    || !claims.hasNonNull("jti") || !claims.has("iat") || !claims.has("exp")
                    || claims.path("iat").asLong(Long.MAX_VALUE) > now
                    || claims.path("exp").asLong(0) <= now
                    || claims.path("exp").asLong(0) - claims.path("iat").asLong(0) > 900)
                throw new IllegalArgumentException();
            UUID user = UUID.fromString(claims.path("sub").asText());
            UUID session = UUID.fromString(claims.path("sid").asText());
            JsonNode roles = claims.path("roles");
            if (!roles.isArray() || roles.isEmpty()) throw new IllegalArgumentException();
            Set<String> names = new HashSet<>();
            for (JsonNode role : roles) {
                if (!role.isTextual() || !("ROLE_USER".equals(role.asText()) || "ROLE_ADMIN".equals(role.asText())))
                    throw new IllegalArgumentException();
                names.add(role.asText());
            }
            if (names.size() != roles.size()) throw new IllegalArgumentException();
            return new Claims(user, session, names);
        } catch (Exception e) {
            throw new IllegalArgumentException("Invalid access token");
        }
    }

    private JsonNode decode(String part) throws Exception {
        return json.readTree(Base64.getUrlDecoder().decode(part));
    }
}
