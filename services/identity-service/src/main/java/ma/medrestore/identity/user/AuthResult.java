package ma.medrestore.identity.user;

public record AuthResult(TokenResponse token, String refreshToken, String csrfToken) {}
