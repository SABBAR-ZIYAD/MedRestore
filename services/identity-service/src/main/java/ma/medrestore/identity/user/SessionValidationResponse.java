package ma.medrestore.identity.user;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

public record SessionValidationResponse(UUID userId, UUID sessionId, List<String> roles, Instant expiresAt) {}
