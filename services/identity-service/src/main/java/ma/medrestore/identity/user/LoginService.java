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
    private final RefreshTokenService refreshTokens;
    private final Argon2PasswordEncoder passwordEncoder = Argon2PasswordEncoder.defaultsForSpringSecurity_v5_8();

    public LoginService(UserRepository users, JwtSigner jwtSigner, RefreshTokenService refreshTokens) {
        this.users = users;
        this.jwtSigner = jwtSigner;
        this.refreshTokens = refreshTokens;
    }

    public AuthResult login(LoginRequest request) {
        String email = request.email() == null ? "" : request.email().trim().toLowerCase(java.util.Locale.ROOT);
        if (email.isBlank() || request.password() == null || request.password().isBlank()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Validation failed");
        }
        UserRepository.UserCredentials credentials = users.findCredentials(email);
        if (credentials == null || !passwordEncoder.matches(request.password(), credentials.passwordHash())
                || !"ACTIVE".equals(credentials.status())) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid credentials");
        }
        return refreshTokens.issue(credentials);
    }
}
