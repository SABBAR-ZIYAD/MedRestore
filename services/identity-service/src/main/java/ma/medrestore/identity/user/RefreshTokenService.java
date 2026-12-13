package ma.medrestore.identity.user;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.time.Instant;
import java.util.Base64;
import java.util.UUID;

@Service
public class RefreshTokenService {
    private final UserRepository users;
    private final JwtSigner jwtSigner;
    private final byte[] csrfSecret;
    private final SecureRandom random = new SecureRandom();

    public RefreshTokenService(UserRepository users, JwtSigner jwtSigner,
                               @Value("${CSRF_SIGNING_SECRET}") String csrfSecret) {
        this.users = users;
        this.jwtSigner = jwtSigner;
        this.csrfSecret = csrfSecret.getBytes(StandardCharsets.UTF_8);
    }

    public AuthResult issue(UserRepository.UserCredentials credentials) {
        Instant now = Instant.now();
        Instant sessionExpiry = now.plusSeconds(7 * 24 * 3600);
        UUID sessionId = users.createSession(credentials.id(), sessionExpiry);
        String refresh = randomToken();
        users.storeRefreshToken(sessionId, sha256(refresh), sessionExpiry);
        String csrf = csrf(sessionId, refresh);
        return new AuthResult(new TokenResponse(jwtSigner.sign(credentials.id(), sessionId, credentials.roles(), now,
                now.plusSeconds(900)), "Bearer", 900), refresh, csrf);
    }

    public AuthResult refresh(String refresh, String csrfCookie, String csrfHeader) {
        if (refresh == null || csrfCookie == null || csrfHeader == null || !MessageDigest.isEqual(
                csrfCookie.getBytes(StandardCharsets.UTF_8), csrfHeader.getBytes(StandardCharsets.UTF_8))) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN, "Invalid CSRF token");
        }
        UserRepository.RefreshSession session = users.findRefreshSession(sha256(refresh));
        if (session == null || !MessageDigest.isEqual(csrfCookie.getBytes(StandardCharsets.UTF_8),
                csrf(session.sessionId(), refresh).getBytes(StandardCharsets.UTF_8))) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid refresh token");
        }
        Instant now = Instant.now();
        if (!session.expiresAt().isAfter(now) || !"ACTIVE".equals(session.status())) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid session");
        }
        String next = randomToken();
        users.rotateRefreshToken(session.sessionId(), sha256(next), session.expiresAt());
        Instant expiry = now.plusSeconds(Math.min(900, Math.max(1, session.expiresAt().getEpochSecond() - now.getEpochSecond())));
        return new AuthResult(new TokenResponse(jwtSigner.sign(session.userId(), session.sessionId(), session.roles(), now, expiry),
                "Bearer", expiry.getEpochSecond() - now.getEpochSecond()), next, csrf(session.sessionId(), next));
    }

    public void logout(String bearer, String csrfCookie, String csrfHeader) {
        if (bearer == null || !bearer.startsWith("Bearer ") || csrfCookie == null || csrfHeader == null
                || !MessageDigest.isEqual(csrfCookie.getBytes(StandardCharsets.UTF_8), csrfHeader.getBytes(StandardCharsets.UTF_8))) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN, "Invalid logout credentials");
        }
        try {
            String payload = bearer.substring(7).split("\\.")[1];
            String json = new String(Base64.getUrlDecoder().decode(payload), StandardCharsets.UTF_8);
            String session = json.replaceAll(".*\\\"sid\\\":\\\"([^\\\"]+)\\\".*", "$1");
            UUID sessionId = UUID.fromString(session);
            if (users.revokeSession(sessionId) == 0) {
                throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid session");
            }
        } catch (ResponseStatusException exception) { throw exception;
        } catch (Exception exception) { throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid session"); }
    }

    private String csrf(UUID session, String refresh) {
        try {
            Mac mac = Mac.getInstance("HmacSHA256"); mac.init(new SecretKeySpec(csrfSecret, "HmacSHA256"));
            return Base64.getUrlEncoder().withoutPadding().encodeToString(mac.doFinal((session + "." + refresh).getBytes(StandardCharsets.UTF_8)));
        } catch (Exception e) { throw new IllegalStateException("Unable to sign CSRF token", e); }
    }
    private String randomToken() { byte[] bytes = new byte[32]; random.nextBytes(bytes); return Base64.getUrlEncoder().withoutPadding().encodeToString(bytes); }
    private static String sha256(String value) { try { return Base64.getUrlEncoder().withoutPadding().encodeToString(MessageDigest.getInstance("SHA-256").digest(value.getBytes(StandardCharsets.UTF_8))); } catch (Exception e) { throw new IllegalStateException(e); } }
}
