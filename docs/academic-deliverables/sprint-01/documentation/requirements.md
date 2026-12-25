# T1.1 — Besoins fonctionnels, non fonctionnels et contraintes opérationnelles

## 1. Contexte et périmètre vérifié

**MedRestore** est une plateforme académique de débruitage et de restauration d'images médicales (niveaux de gris) conçue selon une architecture microservices distribuée. L'application combine une interface web statique servie par Nginx, une API Gateway réactive, trois microservices métiers Java 21 / Spring Boot, un worker d'inférence Python / PyTorch, une découverte Eureka, un serveur de configuration centralisée, trois bases PostgreSQL 17 logiques, un courtier RabbitMQ et un stockage objet SeaweedFS compatible S3.

> [!IMPORTANT]
> Conformément au code source réel analysé sur la branche `task/rebuild-academic-deliverables` (`b1bc179`), MedRestore est un prototype académique. Il ne constitue ni un dispositif médical certifié ni une solution validée pour le diagnostic clinique.

## 2. Besoins fonctionnels (FR)

Chaque exigence distingue son statut réel dans l'implémentation inspectée :
- **Implémenté** : présent dans le code Java/Python/Frontend.
- **Vérifié** : couvert par tests unitaires, tests d'intégration ou smoke tests documentés.
- **Partiel / Planifié** : prévu dans le routage Gateway ou le schéma SQL, mais sans contrôleur ou composant complet dans le code actuel.

### 2.1 Gestion des identités et des accès (Identity Service & Gateway)

| ID | Exigence fonctionnelle | Service responsable | Statut réel | Preuve dans le code |
| :--- | :--- | :--- | :--- | :--- |
| **FR-01** | Création d'un compte utilisateur avec normalisation de l'email, hachage Argon2id et attribution exclusive du rôle `ROLE_USER`. | Identity | Implémenté & Vérifié (smoke) | `AuthController.register`, `RegistrationService`, `UserRepository.createUser`, `V1__identity_mvp_schema.sql` |
| **FR-02** | Authentification par email/mot de passe avec émission d'un JWT `RS256` (15 min) et de cookies `medrestore_refresh` (HttpOnly) + `medrestore_csrf`. | Identity / Gateway | Implémenté & Vérifié (smoke) | `AuthController.login`, `LoginService`, `RefreshTokenService.issue`, `JwtSigner` |
| **FR-03** | Renouvellement atomique de session (rotation du hash de refresh token + CSRF double-submit + contrôle `Origin`) et déconnexion avec révocation de session. | Identity | Implémenté & Vérifié (smoke) | `AuthController.refresh`, `AuthController.logout`, `RefreshTokenService` |
| **FR-04** | Consultation et mise à jour du profil personnel (`fullName`) de l'utilisateur connecté. | Identity | Implémenté & Vérifié (smoke) | `ProfileController.get`, `ProfileController.update`, `UserRepository.findProfile` |
| **FR-05** | Contrôle d'accès basé sur les rôles (`ROLE_USER`, `ROLE_ADMIN`) et validation de session active à chaque requête protégée. | Gateway / Identity | Implémenté (user) & Vérifié (smoke) | `GatewayAccessFilter`, `InternalAuthController.validate`, `SessionValidationService`, `JwtOwner` |
| **FR-37** | Consultation paginée des comptes utilisateurs par un administrateur. | Identity | **Planifié / Manquant** | Autorisé dans `GatewayAccessFilter` (`/api/admin/users`), **aucun `AdminController` implémenté** dans `identity-service` |
| **FR-38** | Gestion des rôles utilisateurs (`ROLE_USER`, `ROLE_ADMIN`) avec protection du dernier administrateur actif. | Identity | **Planifié / Manquant** | Route autorisée dans `GatewayAccessFilter`, table `user_roles` prête, **contrôleur/service absents** |
| **FR-39 / FR-40** | Activation et suspension des comptes utilisateurs avec révocation des sessions. | Identity | **Planifié / Manquant** | Colonne `users.status` (`ACTIVE`/`SUSPENDED`) en SQL, **aucun endpoint d'administration implémenté** |

### 2.2 Gestion des images médicales (Asset Service & SeaweedFS)

| ID | Exigence fonctionnelle | Service responsable | Statut réel | Preuve dans le code |
| :--- | :--- | :--- | :--- | :--- |
| **FR-06** | Téléversement d'une image source originale (`multipart/form-data`) avec stockage binaire privé dans SeaweedFS S3. | Asset | Implémenté & Vérifié (smoke) | `AssetController.upload`, `StorageClient.put` |
| **FR-07** | Validation stricte du format (PNG/JPEG réel via `ImageIO`), mono-frame, taille ≤ 10 Mo, dimensions ≤ 4096×4096, pixels ≤ 16 MP, correction d'orientation EXIF 1–8 et ré-encodage sans métadonnées. | Asset | Implémenté & Vérifié (JUnit) | `ImageProcessor.original`, `ImageProcessorTest` |
| **FR-08** | Choix du mode de conservation : `TEMPORARY` (expiration à +24 h) ou `PERSISTENT` (`expires_at IS NULL`). | Asset | Implémenté & Vérifié | `AssetController.upload`, `V3__asset_lifecycle_outbox.sql` (`assets_expiry_check`) |
| **FR-09** | Persistance des métadonnées d'image (propriétaire, type `ORIGINAL`/`RESTORED`, dimensions, taille, MIME, clé S3 unique) dans `asset_db`. | Asset | Implémenté & Vérifié | `AssetRepository.create`, `V1__asset_mvp_schema.sql` |
| **FR-10** | Consultation paginée de l'espace de travail personnel (`PERSISTENT` `ORIGINAL` uniquement, tri stable `created_at DESC, id DESC`). | Asset | Implémenté & Vérifié (smoke) | `AssetController.list`, `AssetRepository.list` |
| **FR-11** | Prévisualisation inline et téléchargement sécurisés d'une image originale possédée par l'utilisateur. | Asset | Implémenté & Vérifié (smoke) | `AssetController.preview`, `AssetController.download` |
| **FR-12** | Suppression logique puis physique (S3 + DB) d'une image possédée et de ses résultats dérivés, bloquée (`409 Conflict`) en cas de réservation active. | Asset | Implémenté & Vérifié (MVP lab) | `AssetController.delete`, `AssetRepository.delete`, `DeletionWorker.process` |
| **FR-13** | Expiration automatique des images temporaires non réservées après échéance et publication des événements `asset.expired` / `asset.deleted`. | Asset | Implémenté (non testé en horloge longue) | `DeletionWorker.expire`, `AssetRepository.expireBatch`, `AssetMessaging.publish` |

### 2.3 Orchestration des restaurations (Restoration Service)

| ID | Exigence fonctionnelle | Service responsable | Statut réel | Preuve dans le code |
| :--- | :--- | :--- | :--- | :--- |
| **FR-14** | Soumission d'un job de restauration avec vérification de propriété/disponibilité, réservation de l'image source et écriture atomique (job + tentative 1 + outbox `restoration.requested`) avant `202 Accepted`. | Restoration / Asset | Implémenté & Vérifié (MVP lab) | `RestorationController.submit`, `AssetClient.reserve`, `JobRepository.create` |
| **FR-15 / FR-16 / FR-17** | Sélection du mode `AUTOMATIC` (modèle par défaut `DNCNN`) ou `MANUAL` (sélection par `modelVersionId` ou nom de famille `DNCNN`/`LIGHT_UNET`). | Restoration | Implémenté & Vérifié | `RestorationController.submit`, `ModelController.list`, `JobRepository.defaultModel/modelById/model` |
| **FR-18** | Traitement asynchrone découplé via RabbitMQ (`medrestore.exchange` → `inference.jobs`). | Restoration / Inference | Implémenté (MVP testé par événements synthétiques) | `RestorationMessaging`, `worker.py` |
| **FR-19 / FR-34** | Consultation détaillée de l'état d'un job (`PENDING`, `PROCESSING`, `COMPLETED`, `FAILED`), de ses tentatives, modèle/version, durée et indicateurs de disponibilité. | Restoration | Implémenté & Vérifié | `RestorationController.get`, `JobRepository.get` |
| **FR-20** | Reprise automatique (max 3 tentatives, délais 5 s et 15 s, timeout 60 s) et relance manuelle (`POST /api/restorations/{jobId}/retry` créant un nouveau job avec `retryOfJobId`). | Restoration | Implémenté & Vérifié (MVP lab) | `JobStateMachine.failed`, `RecoveryWorker.recover`, `RestorationController.retry` |
| **FR-21** | Traçabilité immuable de la version exacte du modèle (`model_version_id`) utilisée pour chaque job et ses relances. | Restoration / Inference | Implémenté | `V1__restoration_mvp_schema.sql`, `JobRepository` |
| **FR-33 / FR-35** | Consultation de l'historique persistant des restaurations et soumission de multiples jobs indépendants sur une même image source persistante. | Restoration | Implémenté | `RestorationController.list`, `JobRepository.page`, `asset_reservations(asset_id, job_id)` |

### 2.4 Inférence et restitution (Inference Service, Asset & Frontend)

| ID | Exigence fonctionnelle | Service responsable | Statut réel | Preuve dans le code |
| :--- | :--- | :--- | :--- | :--- |
| **FR-22 / FR-23 / FR-24** | Chargement de l'image source via REST interne, composition alpha sur fond noir, conversion niveaux de gris `L`, redimensionnement bilinéaire à la taille du checkpoint (ex. 64×64 ou 224×224) et normalisation `[0.0, 1.0]`. | Inference | Implémenté & Vérifié (pytest) | `worker_processor._compute`, `medrestore/predict.py`, `test_worker.py` |
| **FR-25 / FR-26** | Chargement sécurisé (`weights_only=True`, vérification SHA-256 via `ModelManifest`) et exécution CPU PyTorch de `DnCNN` / `LightUNet` (et `ResidualLightUNet` dans le catalogue REST). | Inference | Implémenté & Vérifié (pytest sur poids synthétiques) | `worker_models.py`, `medrestore/models/dncnn.py`, `unet.py` |
| **FR-27 / FR-28 / FR-29** | Encodage PNG niveaux de gris 8 bits, enregistrement privé via `POST /internal/assets/results`, mesure de `inferenceDurationMs` et publication `inference.started` / `inference.succeeded` / `inference.failed`. | Inference / Asset / Restoration | Implémenté & Vérifié (tests isolés) | `worker.py`, `ResultController.java`, `JobStateMachine` |
| **FR-30 / FR-31 / FR-32 / FR-36** | Autorisation officielle du résultat (`result-authorization`), prévisualisation/comparaison côte à côte, téléchargement PNG et suppression d'un résultat officiel. | Asset / Restoration / Frontend | Implémenté (backend + UI) | `OfficialResultController`, `OfficialResultAuthorization`, `restoration-detail.js` |

> [!WARNING]
> **Note d'écart sur FR-23** : L'énoncé initial ciblait un redimensionnement fixe à `64 × 64`. L'implémentation réelle (`V4__model_sized_results.sql`, `ImageProcessorTest`, `worker_processor.py`, `test_worker.py`) adapte la dimension de sortie à l'attribut `image_size` du checkpoint (`64×64` pour `DnCNN`, `224×224` pour `LightUNet`, jusqu'à `4096×4096`).

## 3. Besoins non fonctionnels (NFR) et contraintes opérationnelles

| ID | Catégorie | Exigence / Objectif | Réalité implémentée dans le code | Statut |
| :--- | :--- | :--- | :--- | :--- |
| **NFR-01** | Sécurité | Authentification JWT asymétrique | Signature `RS256` (RSA) dans `JwtSigner`, vérification stricte (`iss`, `aud`, `exp <= 900s`, `sid`, `roles`) dans `TokenVerifier`, `JwtVerifier`, `JwtOwner` + vérification session active en DB par la Gateway. | **Implémenté** |
| **NFR-02** | Sécurité | Contrôle d'accès RBAC | Vérification des rôles à la Gateway (`GatewayAccessFilter`) et localement (`JwtOwner` exige `ROLE_USER`). Endpoints admin non implémentés. | **Partiel** |
| **NFR-03** | Sécurité | Isolation de propriété des ressources | Chaque requête SQL filtre par `owner_id` / `user_id` extrait du JWT ; les ressources étrangères retournent `404`. Les appels internes exigent `X-Service-Token` en comparaison temps constant (`MessageDigest.isEqual`). | **Implémenté** |
| **NFR-04** | Sécurité | Transport chiffré HTTPS et cookies sécurisés | Nginx écoute en `443 ssl` (TLSv1.2/1.3) exposé uniquement sur `127.0.0.1:8443` ; cookies `Secure`, `HttpOnly` sur refresh ; contrôle `Origin` sur `refresh`/`logout` (et non sur `login`/`register` côté Java). `SameSite=Lax` non positionné via `jakarta.servlet.http.Cookie`. | **Partiel** |
| **NFR-05** | Sécurité | Validation sécurisée des téléversements | `ImageProcessor` vérifie taille, MIME réel via `ImageIO`, mono-frame, dimensions, pixels, EXIF et ré-encode l'image sans métadonnées. | **Implémenté & Vérifié** |
| **NFR-06** | Conformité / Lab | Données synthétiques / anonymisées uniquement | Règle projet + suppression EXIF. Aucun détecteur OCR de texte brûlé dans les pixels. | **Contraint par procédure** |
| **NFR-07 / NFR-12** | Cycle de vie | Expiration automatique à 24 h après état terminal | `DeletionWorker` scanne toutes les 5 min ; `AssetRepository.terminal` prolonge `expires_at` à `GREATEST(expires_at, terminalAt + 24h)` après libération de réservation. | **Implémenté** *(non testé sur horloge 24 h)* |
| **NFR-08 / NFR-09 / NFR-10** | Performance | API métadonnées p95 ≤ 500 ms, soumission p95 ≤ 1 s, inférence ≤ 10 s | Architecture non bloquante sur la soumission (`202` avant inférence), exécution CPU PyTorch bornée à 60 s. **Aucun benchmark de charge (k6) n'a été exécuté.** | **Objectif non mesuré** |
| **NFR-11** | Capacité | Taille maximale d'upload 10 Mo | `10_000_000` octets dans `ImageProcessor`, `MAX_UPLOAD_BYTES` dans `main.py`/`worker_processor.py`, `client_max_body_size 11m` dans Nginx. | **Implémenté** |
| **NFR-13** | Scalabilité | Workers d'inférence découplés | Worker Python conteneurisé indépendamment (`compose.inference.yaml`), QoS `prefetch=1`, slot unique par instance. | **Implémenté** *(multi-instances non testé)* |
| **NFR-14 / NFR-15** | Fiabilité | Retries contrôlés et idempotence | 3 tentatives max, délais 5 s / 15 s, deadline 60 s (`RecoveryWorker` 10 s), verrouillage `FOR UPDATE OF j`, index unique `(job_id, attempt_number)` sur `assets` et `processing_attempts`. | **Implémenté** |
| **NFR-16** | Résilience | Isolation des pannes | Panne `identity-service` → Gateway fail-closed `503`. Panne RabbitMQ/Worker → jobs durables en `outbox_messages` et `202` conservé. Partage d'un unique conteneur PostgreSQL (`postgres`). | **Implémenté** *(panne broker en direct non validée)* |
| **NFR-17 / NFR-18** | Données | Persistance des jobs et propriété exclusive des données | 3 bases PostgreSQL isolées par rôles dédiés (`10-create-databases.sh`), Flyway par service, aucune clé étrangère inter-bases. | **Implémenté & Vérifié** |
| **NFR-19 / NFR-25** | Déploiement | Déploiement indépendant et conteneurisé | 6 images Java Temurin JRE 21 + Nginx + PostgreSQL + RabbitMQ + SeaweedFS + worker Python optionnel ; 5 réseaux Docker (`edge` + 4 réseaux `internal: true`). | **Implémenté** |
| **NFR-20 / NFR-21 / NFR-22** | Observabilité | Logs structurés, métriques, santé, tracing | **Écart majeur vs baseline** : probes Actuator `/actuator/health` exposées + `/health` Python ; logs console Docker ; propagation optionnelle de l'en-tête AMQP `traceparent` dans `worker.py`. **Aucune pile Prometheus / Grafana / Jaeger ni Micrometer Tracing n'est déployée.** | **Partiel / Manquant** |
| **NFR-23** | Documentation | Contrats OpenAPI / AsyncAPI | Contrats OpenAPI 3.1 + AsyncAPI 3.0 + JSON Schemas présents dans `docs/contracts/` avec scripts Python personnalisés (`validate_contracts.py`), mais **dérive constatée** avec l'implémentation (`/api` non strippé, `DELETE` sans corps JSON, absence d'admin et de 429). | **Partiel** |
| **NFR-24** | Qualité | Tests unitaires/intégration et CI | GitHub Actions (`backend-ci.yml`) et `Jenkinsfile` configurés ; tests unitaires Java (JUnit), Python (`pytest`) et Frontend (`node --test`). Tests Java Spring Boot utilisent `@MockitoBean` pour les repositories. | **Implémenté** |
| **NFR-26** | Traçabilité ML | Traçabilité modèle/version | Table `model_versions`, manifeste JSON avec SHA-256 vérifié au démarrage (`ModelManifest`), script `register_models.py`. **Aucun poids `.pt` réel embarqué dans Git.** | **Implémenté** *(poids externes requis)* |
