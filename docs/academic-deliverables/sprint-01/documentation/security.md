# T1.11 — Stratégie de sécurité

## 1. Vue d'ensemble (Défense en profondeur)

MedRestore met en œuvre une sécurité multicouche vérifiée dans le code source :

1. **Périmètre réseau & Edge TLS (Nginx)** : Seul le conteneur `nginx` est exposé à l'hôte sur `127.0.0.1:8443` en HTTPS (`TLSv1.2` / `TLSv1.3`). Tous les réseaux applicatifs (`service`, `database`, `messaging`, `storage`) sont isolés (`internal: true`). Nginx injecte les en-têtes `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin` et une Content Security Policy stricte (`default-src 'self'; script-src 'self'; img-src 'self' blob: data:; frame-ancestors 'none'`).
2. **Filtrage centralisé à l'API Gateway (`GatewayAccessFilter` + `TokenVerifier`)** :
   - Liste blanche stricte des couples `(Méthode, URI)` correspondant aux 20 opérations publiques ; toute route `/internal/**`, `/actuator/**` ou inconnue retourne `404 NOT_FOUND`.
   - Écrasement systématique de l'en-tête client `X-Service-Token` par le secret `GATEWAY_SERVICE_TOKEN` afin d'empêcher toute usurpation d'appel interne depuis l'extérieur.
   - Vérification locale de la signature `RS256` du JWT grâce à la clé publique RSA (`/run/secrets/jwt-public.pem`), contrôle de l'émetteur (`iss=medrestore-identity`), de l'audience (`aud=medrestore-api`), de la durée maximale (`exp - iat <= 900s`), de l'expiration et du format des rôles (`ROLE_USER`, `ROLE_ADMIN`).
   - Validation synchrone de session active auprès d'Identity (`POST /internal/auth/session/validate`, timeout 3 s) : vérifie que la session n'est pas révoquée, que l'utilisateur est `ACTIVE` et que ses rôles actuels en base correspondent exactement aux rôles du JWT. En cas d'indisponibilité d'Identity, la Gateway applique le principe **fail-closed** (`503 DEPENDENCY_UNAVAILABLE`).
   - Vérification RBAC par préfixe de route (`/api/admin/**` → `ROLE_ADMIN` ; `/api/assets/**`, `/api/restorations/**`, `/api/models` → `ROLE_USER`).
3. **Défense locale dans chaque microservice Java** :
   - `asset-service` et `restoration-service` disposent chacun d'un `GatewayTokenFilter` (`OncePerRequestFilter`) vérifiant en temps constant (`MessageDigest.isEqual`) la présence du `GATEWAY_SERVICE_TOKEN` sur `/api/assets/**`, `/api/restorations/**` et `/api/models`.
   - Chaque service re-vérifie indépendamment la signature `RS256` et le rôle `ROLE_USER` via `JwtOwner`, et extrait l'identité propriétaire (`sub`) uniquement depuis le JWT vérifié — **jamais depuis le corps JSON ou un paramètre client**.
4. **Isolation des endpoints internes (`/internal/**`)** :
   - Chaque endpoint interne exige un jeton dédié dans `X-Service-Token`, comparé en temps constant :
     - `GATEWAY_SERVICE_TOKEN` → `/internal/auth/session/validate`
     - `RESTORATION_SERVICE_TOKEN` → `/internal/assets/{id}`, `/reservations`
     - `INFERENCE_SERVICE_TOKEN` → `/internal/assets/{id}/content`, `/internal/assets/results`
     - `ASSET_SERVICE_TOKEN` → `/internal/restorations/{jobId}/result-authorization`

## 2. Gestion des mots de passe, jetons et cookies

| Mécanisme | Implémentation réelle vérifiée | Détails & Limites |
| :--- | :--- | :--- |
| **Hachage des mots de passe** | `Argon2PasswordEncoder.defaultsForSpringSecurity_v5_8()` (`RegistrationService`, `LoginService`) | Contrainte d'inscription : 12 à 128 points de code Unicode ; email normalisé (`trim().toLowerCase(ROOT)`). |
| **Access Token JWT** | `JwtSigner` (`SHA256withRSA` / `RS256`) | Clé privée RSA montée uniquement dans `identity-service`. Durée de vie `900 s` (15 min) plafonnée par l'expiration de session. Conservé **uniquement en mémoire JavaScript** (`frontend/js/api.js`, jamais en `localStorage`). |
| **Session & Refresh Token** | `RefreshTokenService` + tables `sessions` & `refresh_tokens` | Session absolue de **7 jours**. Jeton aléatoire CSPRNG (`SecureRandom`, 32 octets encodés Base64URL). Seul le condensat **SHA-256** est stocké en base ; rotation atomique (`UPDATE refresh_tokens`) à chaque rafraîchissement. |
| **Cookies & Protection CSRF** | `AuthController.addCookies` + `RefreshTokenService.csrf` | Cookie `medrestore_refresh` (`HttpOnly`, `Secure`, `Path=/api/auth`, `Max-Age=7j`) ; cookie `medrestore_csrf` (`HttpOnly=false`, `Secure`, `Path=/`) contenant un HMAC-SHA256 de `sessionId.refreshToken` signé avec `CSRF_SIGNING_SECRET`. Les routes `POST /api/auth/refresh` et `POST /api/auth/logout` vérifient `TRUSTED_ORIGIN` et l'égalité en temps constant entre `medrestore_csrf` et l'en-tête `X-CSRF-Token`. |
| **Accès aux images privées** | `AssetController`, `OfficialResultAuthorization`, `frontend/js/api.js` | SeaweedFS n'est jamais exposé au client. Les prévisualisations et téléchargements passent par `fetch` authentifié avec `Authorization: Bearer ...` et sont affichés via `URL.createObjectURL(blob)` puis révoqués (`URL.revokeObjectURL`). Les actifs `RESTORED` exigent en plus une confirmation `result-authorization` auprès de Restoration. |
| **Sécurité des fichiers & ML** | `ImageProcessor`, `ModelManifest` | Vérification de signature réelle via `ImageIO`, rejet multi-frames, ré-encodage sans EXIF (après rotation 1–8) pour éviter tout payload caché. Chargement des modèles PyTorch avec `weights_only=True` et contrôle d'intégrité **SHA-256** obligatoire au démarrage du worker. |

## 3. Écarts de sécurité identifiés par rapport à la spécification de référence

Pour garantir une documentation fidèle au code réel :
1. **Absence de limitation de débit (Rate Limiting)** : Aucun compteur `429 Too Many Requests` / `Retry-After` (prévu à l'origine dans EC-08) n'est implémenté dans `identity-service` ou `gateway`.
2. **Endpoints `/api/admin/**` et bootstrap admin non implémentés** : Bien que `GatewayAccessFilter` autorise `/api/admin/**` pour `ROLE_ADMIN` et que `compose.yaml` injecte `ADMIN_EMAIL`/`ADMIN_PASSWORD`, `identity-service` ne possède pas encore de contrôleur admin ni de création initiale de compte administrateur.
3. **Attribut `SameSite=Lax` et `Origin` sur `login`/`register`** : `AuthController` utilise `jakarta.servlet.http.Cookie` sans appeler `setAttribute("SameSite", "Lax")`, et contrôle l'en-tête `Origin` uniquement sur `/refresh` et `/logout` (pas sur `/register` ni `/login`).
4. **En-tête `Authorization` transmis en aval** : Après validation de session, la Gateway transmet l'en-tête `Authorization` vers les services backend qui re-vérifient le JWT, conformément au modèle *Zero Trust* interne.
