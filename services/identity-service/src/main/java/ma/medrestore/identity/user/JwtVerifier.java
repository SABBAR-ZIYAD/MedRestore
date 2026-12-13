package ma.medrestore.identity.user;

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
public class JwtVerifier {
    private final PublicKey publicKey;

    public JwtVerifier(@Value("${JWT_PUBLIC_KEY_PATH}") String path) {
        try {
            String pem = Files.readString(Path.of(path), StandardCharsets.US_ASCII)
                    .replace("-----BEGIN PUBLIC KEY-----", "")
                    .replace("-----END PUBLIC KEY-----", "").replaceAll("\\s", "");
            publicKey = KeyFactory.getInstance("RSA").generatePublic(
                    new X509EncodedKeySpec(Base64.getDecoder().decode(pem)));
        } catch (Exception e) { throw new IllegalStateException("Unable to load JWT verification key", e); }
    }

    public Claims verify(String authorization) {
        try {
            if (authorization == null || !authorization.startsWith("Bearer ")) throw invalid();
            String[] parts = authorization.substring(7).split("\\.");
            if (parts.length != 3) throw invalid();
            String header = decode(parts[0]);
            if (!header.contains("\"alg\":\"RS256\"")) throw invalid();
            Signature signature = Signature.getInstance("SHA256withRSA");
            signature.initVerify(publicKey); signature.update((parts[0] + "." + parts[1]).getBytes(StandardCharsets.US_ASCII));
            if (!signature.verify(Base64.getUrlDecoder().decode(parts[2]))) throw invalid();
            String payload = decode(parts[1]);
            if (!payload.contains("\"iss\":\"medrestore-identity\"") || !payload.contains("\"aud\":\"medrestore-api\"")) throw invalid();
            long exp = number(payload, "exp");
            if (exp <= Instant.now().getEpochSecond()) throw invalid();
            return new Claims(UUID.fromString(string(payload, "sub")), UUID.fromString(string(payload, "sid")), exp);
        } catch (ResponseStatusException e) { throw e;
        } catch (Exception e) { throw invalid(); }
    }

    private static String decode(String value) { return new String(Base64.getUrlDecoder().decode(value), StandardCharsets.UTF_8); }
    private static String string(String json, String name) { return json.replaceAll(".*\\\"" + name + "\\\":\\\"([^\\\"]+)\\\".*", "$1"); }
    private static long number(String json, String name) { return Long.parseLong(json.replaceAll(".*\\\"" + name + "\\\":([0-9]+).*", "$1")); }
    private static ResponseStatusException invalid() { return new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid session"); }
    public record Claims(UUID userId, UUID sessionId, long expiresAt) {}
}
