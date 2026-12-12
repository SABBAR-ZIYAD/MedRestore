package ma.medrestore.identity.user;

import org.springframework.dao.DuplicateKeyException;
import org.springframework.http.HttpStatus;
import org.springframework.security.crypto.argon2.Argon2PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

@Service
public class RegistrationService {
    private final UserRepository users;
    private final Argon2PasswordEncoder passwordEncoder = Argon2PasswordEncoder.defaultsForSpringSecurity_v5_8();

    public RegistrationService(UserRepository users) {
        this.users = users;
    }

    public UserRecord register(RegistrationRequest request) {
        String email = request.email() == null ? "" : request.email().trim().toLowerCase(java.util.Locale.ROOT);
        String fullName = request.fullName() == null ? "" : request.fullName().trim();
        if (email.isBlank() || !email.matches("^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$") || fullName.isBlank()
                || request.password().codePointCount(0, request.password().length()) < 12
                || request.password().codePointCount(0, request.password().length()) > 128) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Validation failed");
        }
        try {
            return users.createUser(email, fullName, passwordEncoder.encode(request.password()));
        } catch (DuplicateKeyException exception) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Email already exists");
        }
    }
}
