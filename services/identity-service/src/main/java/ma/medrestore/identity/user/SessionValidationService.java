package ma.medrestore.identity.user;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Base64;
import java.util.UUID;

@Service
public class SessionValidationService {
    private final UserRepository users;
    private final String gatewayToken;
    private final JwtVerifier verifier;

    public SessionValidationService(UserRepository users, @Value("${GATEWAY_SERVICE_TOKEN}") String gatewayToken,
                                    JwtVerifier verifier) {
        this.users = users; this.gatewayToken = gatewayToken; this.verifier = verifier;
    }

    public SessionValidationResponse validate(String authorization, String serviceToken) {
        if (serviceToken == null || !MessageDigest.isEqual(gatewayToken.getBytes(StandardCharsets.UTF_8), serviceToken.getBytes(StandardCharsets.UTF_8))) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN, "Invalid service scope");
        }
        try {
            JwtVerifier.Claims claims = verifier.verify(authorization);
            UUID sessionId = claims.sessionId();
            SessionValidationResponse result = users.findActiveSession(sessionId);
            if (result == null) throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid session");
            if (!result.userId().equals(claims.userId())) throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid session");
            return result;
        } catch (ResponseStatusException e) { throw e;
        } catch (Exception e) { throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid session"); }
    }
}
