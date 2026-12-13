package ma.medrestore.identity.user;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/internal/auth")
public class InternalAuthController {
    private final SessionValidationService sessions;

    public InternalAuthController(SessionValidationService sessions) { this.sessions = sessions; }

    @PostMapping("/session/validate")
    public ResponseEntity<SessionValidationResponse> validate(
            @RequestHeader(value = "Authorization", required = false) String authorization,
            @RequestHeader(value = "X-Service-Token", required = false) String serviceToken) {
        return ResponseEntity.ok(sessions.validate(authorization, serviceToken));
    }
}
