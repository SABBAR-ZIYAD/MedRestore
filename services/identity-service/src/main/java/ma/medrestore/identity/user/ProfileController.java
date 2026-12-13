package ma.medrestore.identity.user;

import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

@RestController
@RequestMapping("/api/users/me")
public class ProfileController {
    private final JwtVerifier verifier;
    private final UserRepository users;

    public ProfileController(JwtVerifier verifier, UserRepository users) { this.verifier = verifier; this.users = users; }

    @GetMapping
    public ResponseEntity<?> get(@RequestHeader(value = "Authorization", required = false) String authorization) {
        return ResponseEntity.ok(users.findProfile(verifier.verify(authorization).userId()));
    }

    @PatchMapping
    public ResponseEntity<?> update(@RequestHeader(value = "Authorization", required = false) String authorization,
                                    @Valid @RequestBody ProfileUpdateRequest request) {
        JwtVerifier.Claims claims = verifier.verify(authorization);
        users.updateFullName(claims.userId(), request.fullName().trim());
        return ResponseEntity.ok(users.findProfile(claims.userId()));
    }
}
