# Architecture Interne — Identity Service (`:8081`)

Diagramme associé : [IA-01-identity.drawio](diagrams/drawio/IA-01-identity.drawio) · [PNG](diagrams/png/IA-01-identity.png) · [SVG](diagrams/svg/IA-01-identity.svg).

## Organisation en couches (réelle)

`identity-service` est une application Spring Boot 4.1.3 (Java 21) utilisant **Spring JDBC (`JdbcTemplate`) sans JPA/Hibernate** et les migrations Flyway (`V1__identity_mvp_schema.sql`).

1. **Couche Web & Gestion globale des exceptions (`ma.medrestore.identity.auth` / `.user`)** :
   - `AuthController` (`/api/auth/*`) : vérifie `Origin` (`trustedOrigin`) sur `/refresh` et `/logout` et gère les cookies `refresh_token` (`HttpOnly; Secure; Path=/api/auth`) et `XSRF-TOKEN`.
   - `ProfileController` (`/api/users/me`) : extrait le sujet via `JwtVerifier.verify(auth)`.
   - `InternalAuthController` (`/internal/auth/session/validate`) : expose le contrôle d'état de session pour `API Gateway`.
   - `ProblemDetailsHandler` (`@RestControllerAdvice`) : transforme `ResponseStatusException`, `MethodArgumentNotValidException` et erreurs de parsing en réponses `application/problem+json` (`ProblemDetails` / `FieldError`).
2. **Couche Métier & Sécurité cryptographique** :
   - `RegistrationService` : encode les mots de passe avec `Argon2PasswordEncoder` (Spring Security Crypto), normalise `email.trim().toLowerCase(Locale.ROOT)`, associe `ROLE_USER` dans `user_roles`.
   - `LoginService` : vérifie le mot de passe Argon2id et le statut `ACTIVE` avant de déléguer l'émission à `RefreshTokenService`.
   - `RefreshTokenService` : génère un secret aléatoire (stocké en hachage SHA-256 dans `refresh_tokens`), émet un jeton CSRF HMAC-SHA256 lié au `sessionId` (validation en temps constant `MessageDigest.isEqual`) et assure la rotation atomique lors du rafraîchissement.
   - `SessionValidationService` : contrôle `X-Service-Token` par rapport à `GATEWAY_SERVICE_TOKEN` (`MessageDigest.isEqual`), vérifie le JWT via `JwtVerifier`, puis appelle `UserRepository.findActiveSession()`.
   - `JwtSigner` & `JwtVerifier` : signature et validation RS256 (`SHA256withRSA`, clé privée/publique PEM via `JWT_PRIVATE_KEY_PATH` / `JWT_PUBLIC_KEY_PATH`).
3. **Couche Persistance JDBC & Records (`UserRepository`, `DTO/Records`)** :
   - `UserRepository` exécute des requêtes SQL paramétrées sur `identity_db` avec `@Transactional` pour l'inscription, l'ouverture de session et la rotation de refresh tokens.
   - Aucun mapping ORM : les entités et DTO sont portés par des `record` Java immuables (`UserRecord`, `TokenResponse`, `SessionValidationResponse`, `AuthResult`, `RegistrationRequest`, `LoginRequest`, `ProfileUpdateRequest`, `UserCredentials`, `RefreshSession`).
