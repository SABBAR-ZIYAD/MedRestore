package ma.medrestore.identity.user;

import org.springframework.dao.DuplicateKeyException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;

import java.util.UUID;
import java.util.List;
import java.util.Map;

@Repository
public class UserRepository {
    private final JdbcTemplate jdbc;

    public UserRepository(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    @Transactional
    public UserRecord createUser(String email, String fullName, String passwordHash) {
        UUID id = UUID.randomUUID();
        try {
            jdbc.update("INSERT INTO users (id, email, full_name, password_hash, status) VALUES (?, ?, ?, ?, 'ACTIVE')",
                    id, email, fullName, passwordHash);
            jdbc.update("INSERT INTO user_roles (user_id, role_id) SELECT ?, id FROM roles WHERE name = 'ROLE_USER'",
                    id);
        } catch (DuplicateKeyException exception) {
            throw exception;
        }
        return jdbc.queryForObject("""
                SELECT u.id, u.email, u.full_name, u.status, u.created_at,
                       ARRAY_AGG(r.name ORDER BY r.name) AS roles
                FROM users u
                JOIN user_roles ur ON ur.user_id = u.id
                JOIN roles r ON r.id = ur.role_id
                WHERE u.id = ?
                GROUP BY u.id, u.email, u.full_name, u.status, u.created_at
                """, (rs, rowNum) -> new UserRecord(
                rs.getObject("id", UUID.class), rs.getString("email"),
                rs.getString("full_name"), rs.getString("status"),
                java.util.Arrays.asList((String[]) rs.getArray("roles").getArray()),
                rs.getTimestamp("created_at").toInstant()), id);
    }

    public UserCredentials findCredentials(String email) {
        return jdbc.query("SELECT u.id, u.password_hash, u.status, ARRAY_AGG(r.name ORDER BY r.name) AS roles "
                        + "FROM users u JOIN user_roles ur ON ur.user_id = u.id JOIN roles r ON r.id = ur.role_id "
                        + "WHERE u.email = ? GROUP BY u.id, u.password_hash, u.status",
                (rs, rowNum) -> new UserCredentials(rs.getObject("id", UUID.class), rs.getString("password_hash"),
                        rs.getString("status"), java.util.Arrays.asList((String[]) rs.getArray("roles").getArray())), email)
                .stream().findFirst().orElse(null);
    }

    @Transactional
    public UUID createSession(UUID userId, java.time.Instant expiresAt) {
        UUID sessionId = UUID.randomUUID();
        jdbc.update("INSERT INTO sessions (id, user_id, expires_at) VALUES (?, ?, ?)",
                sessionId, userId, java.sql.Timestamp.from(expiresAt));
        return sessionId;
    }

    public void storeRefreshToken(UUID sessionId, String tokenHash, java.time.Instant expiresAt) {
        jdbc.update("INSERT INTO refresh_tokens (session_id, token_hash, expires_at) VALUES (?, ?, ?)",
                sessionId, tokenHash, java.sql.Timestamp.from(expiresAt));
    }

    public RefreshSession findRefreshSession(String tokenHash) {
        return jdbc.query("SELECT s.id session_id, s.user_id, s.expires_at, u.status, ARRAY_AGG(r.name ORDER BY r.name) roles "
                        + "FROM refresh_tokens t JOIN sessions s ON s.id=t.session_id JOIN users u ON u.id=s.user_id "
                        + "JOIN user_roles ur ON ur.user_id=u.id JOIN roles r ON r.id=ur.role_id "
                        + "WHERE t.token_hash=? GROUP BY s.id,s.user_id,s.expires_at,u.status",
                (rs, n) -> new RefreshSession(rs.getObject("session_id", UUID.class), rs.getObject("user_id", UUID.class),
                        rs.getTimestamp("expires_at").toInstant(), rs.getString("status"),
                        java.util.Arrays.asList((String[]) rs.getArray("roles").getArray())), tokenHash)
                .stream().findFirst().orElse(null);
    }

    @Transactional
    public void rotateRefreshToken(UUID sessionId, String tokenHash, java.time.Instant expiresAt) {
        jdbc.update("UPDATE refresh_tokens SET token_hash=?, expires_at=? WHERE session_id=?",
                tokenHash, java.sql.Timestamp.from(expiresAt), sessionId);
    }

    @Transactional
    public int revokeSession(UUID sessionId) {
        jdbc.update("UPDATE sessions SET revoked_at=CURRENT_TIMESTAMP WHERE id=? AND revoked_at IS NULL", sessionId);
        return jdbc.update("DELETE FROM refresh_tokens WHERE session_id=?", sessionId);
    }

    public SessionValidationResponse findActiveSession(UUID sessionId) {
        return jdbc.query("SELECT s.user_id, s.id, s.expires_at, ARRAY_AGG(r.name ORDER BY r.name) roles "
                        + "FROM sessions s JOIN users u ON u.id=s.user_id JOIN user_roles ur ON ur.user_id=u.id "
                        + "JOIN roles r ON r.id=ur.role_id WHERE s.id=? AND s.revoked_at IS NULL "
                        + "AND s.expires_at>CURRENT_TIMESTAMP AND u.status='ACTIVE' GROUP BY s.user_id,s.id,s.expires_at",
                (rs, n) -> new SessionValidationResponse(rs.getObject("user_id", UUID.class),
                        rs.getObject("id", UUID.class), java.util.Arrays.asList((String[]) rs.getArray("roles").getArray()),
                        rs.getTimestamp("expires_at").toInstant()), sessionId).stream().findFirst().orElse(null);
    }

    public Map<String, Object> findProfile(UUID userId) {
        return jdbc.queryForObject("SELECT id,email,full_name,status,created_at FROM users WHERE id=? AND status='ACTIVE'",
                (rs, n) -> Map.of("id", rs.getObject("id", UUID.class), "email", rs.getString("email"),
                        "fullName", rs.getString("full_name"), "status", rs.getString("status"),
                        "createdAt", rs.getTimestamp("created_at").toInstant()), userId);
    }

    @Transactional
    public void updateFullName(UUID userId, String fullName) {
        if (fullName == null || fullName.isBlank()) throw new IllegalArgumentException("fullName is required");
        jdbc.update("UPDATE users SET full_name=? WHERE id=? AND status='ACTIVE'", fullName, userId);
    }

    public record RefreshSession(UUID sessionId, UUID userId, java.time.Instant expiresAt,
                                 String status, java.util.List<String> roles) {}

    public record UserCredentials(UUID id, String passwordHash, String status, List<String> roles) {}
}
