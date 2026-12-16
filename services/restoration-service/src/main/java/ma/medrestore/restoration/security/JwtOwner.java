package ma.medrestore.restoration.security;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ResponseStatusException;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.KeyFactory;
import java.security.PublicKey;
import java.security.Signature;
import java.security.spec.X509EncodedKeySpec;
import java.time.Instant;
import java.util.Base64;
import java.util.UUID;

@Component
public class JwtOwner {
    private final PublicKey publicKey;
    private final ObjectMapper json;

    public JwtOwner(@Value("${JWT_PUBLIC_KEY_PATH}") String path, ObjectMapper json) {
        this.json = json;
        try {
            String pem = Files.readString(Path.of(path), StandardCharsets.US_ASCII)
                    .replace("-----BEGIN PUBLIC KEY-----", "")
                    .replace("-----END PUBLIC KEY-----", "").replaceAll("\\s", "");
            publicKey = KeyFactory.getInstance("RSA").generatePublic(
                    new X509EncodedKeySpec(Base64.getDecoder().decode(pem)));
        } catch (Exception e) {
            throw new IllegalStateException("Unable to load JWT verification key", e);
        }
    }

    public UUID owner(String authorization) {
        try {
            if (authorization == null || !authorization.startsWith("Bearer ")) throw invalid();
            String[] parts = authorization.substring(7).split("\\.", -1);
            if (parts.length != 3) throw invalid();
            JsonNode header = json.readTree(Base64.getUrlDecoder().decode(parts[0]));
            if (!"RS256".equals(header.path("alg").asText()) || header.has("crit")) throw invalid();
            Signature signature = Signature.getInstance("SHA256withRSA");
            signature.initVerify(publicKey);
            signature.update((parts[0] + "." + parts[1]).getBytes(StandardCharsets.US_ASCII));
            if (!signature.verify(Base64.getUrlDecoder().decode(parts[2]))) throw invalid();
            JsonNode claims = json.readTree(Base64.getUrlDecoder().decode(parts[1]));
            if (!"medrestore-identity".equals(claims.path("iss").asText())
                    || !"medrestore-api".equals(claims.path("aud").asText())
                    || claims.path("exp").asLong(0) <= Instant.now().getEpochSecond()
                    || claims.path("iat").asLong(Long.MAX_VALUE) > Instant.now().getEpochSecond()
                    || !claims.path("roles").isArray()) throw invalid();
            boolean user = false;
            for (JsonNode role : claims.path("roles")) user |= "ROLE_USER".equals(role.asText());
            if (!user) throw new ResponseStatusException(HttpStatus.FORBIDDEN, "ROLE_USER required");
            UUID.fromString(claims.path("sid").asText());
            return UUID.fromString(claims.path("sub").asText());
        } catch (ResponseStatusException e) {
            throw e;
        } catch (Exception e) {
            throw invalid();
        }
    }

    private static ResponseStatusException invalid() {
        return new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid bearer token");
    }
}
