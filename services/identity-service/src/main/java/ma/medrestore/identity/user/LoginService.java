package ma.medrestore.identity.user;

import org.springframework.http.HttpStatus;
import org.springframework.security.crypto.argon2.Argon2PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

import java.time.Duration;
import java.time.Instant;

@Service
public class LoginService {
    private final UserRepository users;
    private final JwtSigner jwtSigner;
    private final Argon2PasswordEncoder passwordEncoder = Argon2PasswordEncoder.defaultsForSpringSecurity_v5_8();

    public LoginService(UserRepository users, JwtSigner jwtSigner) {
        this.users = users;
        this.jwtSigner = jwtSigner;
    }

    public TokenResponse login(LoginRequest request) {
        String email = request.email() == null ? "" : request.email().trim().toLowerCase(java.util.Locale.ROOT);
        if (email.isBlank() || request.password() == null || request.password().isBlank()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Validation failed");
        }
        UserRepository.UserCredentials credentials = users.findCredentials(email);
        if (credentials == null || !passwordEncoder.matches(request.password(), credentials.passwordHash())
                || !"ACTIVE".equals(credentials.status())) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid credentials");
        }
        Instant issuedAt = Instant.now();
        Instant sessionExpiry = issuedAt.plus(Duration.ofDays(7));
        Instant tokenExpiry = issuedAt.plusSeconds(900);
        var sessionId = users.createSession(credentials.id(), sessionExpiry);
        return new TokenResponse(jwtSigner.sign(credentials.id(), sessionId, credentials.roles(), issuedAt, tokenExpiry),
                "Bearer", 900);
    }
}
