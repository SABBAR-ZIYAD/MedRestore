# Architecture Interne — Asset Service (`:8082`)

Diagramme associé : [IA-02-asset.drawio](diagrams/drawio/IA-02-asset.drawio) · [PNG](diagrams/png/IA-02-asset.png) · [SVG](diagrams/svg/IA-02-asset.svg).

## Couches et composants vérifiés

1. **Web & Sécurité (`ma.medrestore.asset.asset`, `.security`)** :
   - `AssetController` (`/api/assets`) : orchestre téléversement, pagination, métadonnées, flux de prévisualisation/téléchargement (`no-store`) et suppression asynchrone (`202`/`204`).
   - `InternalAssetController` (`/internal/assets`) et `ResultController` (`/internal/assets/results`) : servent `restoration-service` et `inference-service` via jetons `X-Service-Token` dédiés.
   - `GatewayTokenFilter` + `JwtOwner` : protège les routes `/api/assets/**` par double barrière (jeton interne Gateway + signature RS256 du sujet propriétaire).
2. **Traitement Médias & Workers (`ImageProcessor`, `OfficialResultAuthorization`, `DeletionWorker`, `AssetMessaging`)** :
   - `ImageProcessor` : vérifie les octets magiques PNG/JPEG, décode via `ImageIO`, applique les 8 orientations EXIF sans conserver les métadonnées sensibles, puis ré-encode.
   - `OfficialResultAuthorization` : client HTTP synchrone (`connectTimeout 2 s`, `requestTimeout 10 s`) interrogeant `restoration-service` avant toute lecture utilisateur d'un actif `RESTORED` (*fail-closed*).
   - `DeletionWorker` : `@Scheduled(30000)` purge les objets SeaweedFS passés à `DELETING`, confirme `absent()` (`HTTP 404`) puis valide `DELETED` + outbox ; `@Scheduled(300000)` identifie par lots les actifs `TEMPORARY` expirés sans réservation active.
   - `AssetMessaging` : relie `outbox_messages` et la file `asset.events` à intervalle fixe de 5 s.
3. **Persistance JDBC & Objet (`AssetRepository`, `StorageClient`)** :
   - `AssetRepository` (`JdbcTemplate`) : gère `assets`, `asset_reservations` et `outbox_messages` sur `asset_db`.
   - `StorageClient` (MinIO Java SDK `8.5.17`) : isole l'accès au bucket privé `medrestore-assets` hébergé par SeaweedFS S3 (`:8333`).
