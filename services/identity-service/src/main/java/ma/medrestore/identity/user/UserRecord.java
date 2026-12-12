package ma.medrestore.identity.user;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

public record UserRecord(UUID id, String email, String fullName, String status,
                         List<String> roles, Instant createdAt) {}
