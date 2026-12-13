package ma.medrestore.identity.user;

public record TokenResponse(String accessToken, String tokenType, long expiresIn) {}
