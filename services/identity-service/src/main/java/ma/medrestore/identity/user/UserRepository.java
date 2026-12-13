package ma.medrestore.identity.user;

import org.springframework.dao.DuplicateKeyException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;

import java.util.UUID;
import java.util.List;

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

    public record UserCredentials(UUID id, String passwordHash, String status, List<String> roles) {}
}
