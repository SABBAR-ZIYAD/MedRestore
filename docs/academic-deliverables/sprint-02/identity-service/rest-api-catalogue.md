# Catalogue des API REST — Identity Service (`:8081`)

Contrat OpenAPI machine-readable associé : [contracts/openapi/identity-service.yaml](../../contracts/openapi/identity-service.yaml).

## 1. Endpoints publics et utilisateur (via API Gateway)

| Méthode | Chemin | Contrôleur | Auth Gateway | Rôles | Codes HTTP | Description |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register` | `AuthController.register` | Public (sans JWT) | Anonyme | `201`, `400`, `409` | Crée un utilisateur `ACTIVE` (`ROLE_USER`), hachage Argon2id, e-mail normalisé `trim/lower`. |
| `POST` | `/api/auth/login` | `AuthController.login` | Public (sans JWT) | Anonyme | `200`, `400`, `401`, `403` | Authentifie Argon2id, crée une session 7 j, délivre JWT RS256 + cookies `refresh_token` et `XSRF-TOKEN`. |
| `POST` | `/api/auth/refresh` | `AuthController.refresh` | Public + Origin/CSRF | Anonyme (cookies) | `200`, `401`, `403` | Vérifie `Origin` + cookie/en-tête HMAC `XSRF-TOKEN`, rotation atomique du refresh token SHA-256. |
| `POST` | `/api/auth/logout` | `AuthController.logout` | JWT + Session active | Authentifié | `204`, `401`, `403` | Vérifie `Origin` + CSRF HMAC, révoque la session (`revoked_at`) et expire les cookies (`Max-Age=0`). |
| `GET` | `/api/users/me` | `ProfileController.get` | JWT + Session active | Authentifié | `200`, `401`, `403` | Retourne le profil (`UserRecord`) de l'utilisateur courant. |
| `PATCH` | `/api/users/me` | `ProfileController.update` | JWT + Session active | Authentifié | `200`, `400`, `401`, `403` | Met à jour `fullName` (`@NotBlank`, max 150 car.). |

## 2. Endpoints internes inter-services

| Méthode | Chemin | Contrôleur | Auth | Codes HTTP | Usage |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `POST` | `/internal/auth/session/validate` | `InternalAuthController.validate` | `X-Service-Token` (`GATEWAY_SERVICE_TOKEN`) + Bearer JWT | `200`, `401`, `403` | Appelé par `GatewayAccessFilter` (`WebClient` timeout 3 s) pour valider signature RS256 et session active non révoquée en BDD. |
| `GET` | `/actuator/health` (+ `/liveness`, `/readiness`) | Spring Actuator | Réseau interne | `200`, `503` | Sondes Docker Compose et Eureka. |

## 3. Routes prévues au Gateway mais non implémentées dans `identity-service`

`GatewayAccessFilter` autorise également pour `ROLE_ADMIN` les motifs suivants, pour lesquels **aucun contrôleur n'existe dans le code actuel** (le routage retournerait `404 Not Found` via Spring MVC) :
- `GET /api/admin/users`
- `PATCH /api/admin/users/{id}/status`
- `PATCH /api/admin/users/{id}/roles`

## 4. Contraintes DTO et erreurs observées

- **Modèle d'erreur réel** (`ProblemDetails`) : `{ "type", "title", "status", "detail", "instance", "code", "errors": [{ "field", "message" }] }` (sans champ `traceId`).
- **Validation** : `RegistrationRequest` (`email` `@Email`, `password` min 12 / max 128 car., `fullName` `@NotBlank` max 150), `LoginRequest` (`email` max 254, `password` min 1 max 128), `ProfileUpdateRequest` (`fullName` `@NotBlank` max 150).
- **Rate limiting** : aucun filtre `429 Too Many Requests` n'est implémenté dans le code actuel.
