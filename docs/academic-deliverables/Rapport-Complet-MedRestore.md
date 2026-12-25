# MedRestore — Dossier Complet d'Architecture et Conception Microservices

> **Consolidation Intégrale Sprints 1 & 2, Modèles BPMN/UML/ERD, Contrats Formels et Validation Code Source (T1.1–T2.15)**
> Branche Git : `task/rebuild-academic-deliverables` (`b1bc179`) — Généré le 2026-12-25 12:13 UTC


---

# Chapitre 1 — Introduction, Exigences Fonctionnelles et Non Fonctionnelles (T1.1)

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


---

# Chapitre 2 — Acteurs, Domaines Métier et Décomposition Microservices (T1.2–T1.4)

## 1. Acteurs humains

L'analyse du schéma SQL (`V1__identity_mvp_schema.sql`), des contrôleurs REST, du filtre Gateway (`GatewayAccessFilter.java`) et du frontend (`frontend/pages/`) identifie trois profils d'acteurs humains :

| Acteur | Rôle technique | Description et responsabilités | Accès et permissions réels |
| :--- | :--- | :--- | :--- |
| **Visiteur (Anonyme)** | Aucun rôle stocké | Utilisateur non authentifié interagissant avec les pages publiques (`/login`, `/register`). | Peut appeler `POST /api/auth/register`, `POST /api/auth/login` et `POST /api/auth/refresh` (avec cookies valides). Tout autre appel `/api/**` est rejeté en `401 Unauthorized` par `GatewayAccessFilter`. |
| **Utilisateur authentifié** | `ROLE_USER` | Utilisateur principal de la plateforme (chercheur, praticien ou testeur académique manipulant des images synthétiques/anonymisées). Attribué automatiquement lors de l'inscription (`UserRepository.createUser`). | Accès à son profil (`/api/users/me`), gestion de ses images (`/api/assets/**` : upload, liste persistante, métadonnées, prévisualisation, téléchargement, suppression), consultation des modèles (`/api/models`), soumission, suivi et relance manuelle de ses jobs (`/api/restorations/**`). Strictement isolé à ses propres ressources (`owner_id` / `user_id`). |
| **Administrateur** | `ROLE_ADMIN` | Rôle prévu pour la gouvernance des comptes utilisateurs (consultation, suspension/activation, gestion des rôles) sans accès privilégié aux images des utilisateurs. | **Statut d'implémentation** : le rôle `ROLE_ADMIN` est créé par Flyway `V1` et contrôlé par `GatewayAccessFilter` sur `/api/admin/**`, mais **aucun contrôleur `/api/admin/**`, aucun bootstrap d'admin et aucune vue frontend d'administration ne sont implémentés** dans le code actuel. Par conception (`JwtOwner`), un compte possédant uniquement `ROLE_ADMIN` (sans `ROLE_USER`) reçoit `403 Forbidden` sur `/api/assets/**`, `/api/restorations/**` et `/api/models`. |

## 2. Acteurs et composants techniques internes (machine-à-machine)

Plusieurs composants système agissent comme acteurs techniques authentifiés sur les interfaces privées (`/internal/**`) ou le courtier AMQP :

| Acteur technique | Identité / Credential | Rôle dans le système | Endpoints / Files autorisés |
| :--- | :--- | :--- | :--- |
| **API Gateway (`api-gateway`)** | `GATEWAY_SERVICE_TOKEN` (`X-Service-Token`) | Point d'entrée unique des appels publics `/api/**`. Vérifie les JWT `RS256` et délègue la validation de session active à Identity. | `POST /internal/auth/session/validate` + propagation vers les routes publiques des 3 services Java. |
| **Restoration Service** | `RESTORATION_SERVICE_TOKEN` (`X-Service-Token`) & utilisateur RabbitMQ `restoration_user` | Orchestrateur du cycle de vie des jobs de restauration. | `GET /internal/assets/{id}`, `POST /internal/assets/{id}/reservations`, `DELETE /internal/assets/{id}/reservations/{jobId}` ; publie sur `medrestore.exchange` (`restoration.*`) et consomme `restoration.events`. |
| **Asset Service** | `ASSET_SERVICE_TOKEN` (`X-Service-Token`) & utilisateur RabbitMQ `asset_user` | Gardien exclusif des images et de leur cycle de vie. | `GET /internal/restorations/{jobId}/result-authorization` ; publie sur `medrestore.exchange` (`asset.*`) et consomme `asset.events`. |
| **Inference Worker (`inference-service`)** | `INFERENCE_SERVICE_TOKEN` (`X-Service-Token`) & utilisateur RabbitMQ `inference_user` | Exécuteur asynchrone des modèles PyTorch de débruitage. | `GET /internal/assets/{id}/content`, `POST /internal/assets/results` ; consomme `inference.jobs` et publie sur `medrestore.exchange` (`inference.*`). |
| **Orchestres de santé / Docker** | Aucun token (réseau Docker `service` interne) | Sondes de disponibilité (`healthcheck` Compose). | `GET /actuator/health/readiness` (services Java), `GET /health` (worker Python). |

## 3. Matrice des permissions par ressource

| Ressource / Opération | Visiteur | `ROLE_USER` (propriétaire) | `ROLE_USER` (tiers) | `ROLE_ADMIN` seul |
| :--- | :---: | :---: | :---: | :---: |
| Inscription / Connexion / Refresh | Autorisé | Autorisé | Autorisé | Autorisé |
| Déconnexion / Profil personnel (`/api/users/me`) | `401` | Autorisé | Autorisé (son propre profil) | Autorisé (son propre profil) |
| Upload / Liste / Modèles | `401` | Autorisé | Autorisé | `403 Forbidden` |
| Métadonnées / Aperçu / Download / Delete d'un asset | `401` | Autorisé (si `AVAILABLE` et officiel si `RESTORED`) | `404 Not Found` (pas de fuite d'existence) | `403 Forbidden` |
| Soumission / Consultation / Relance d'un job | `401` | Autorisé | `404 Not Found` | `403 Forbidden` |
| Administration (`/api/admin/users/**`) | `401` | `403 Forbidden` | `403 Forbidden` | Routé par Gateway → `404` *(non implémenté dans Identity)* |
| Endpoints `/internal/**` via Gateway | `404` | `404` | `404` | `404` |

## 1. Identification des domaines métiers et sous-domaines (T1.3)

L'architecture de **MedRestore** s'articule autour de quatre domaines métiers distincts (alignés sur les principes *Domain-Driven Design* de contexte borné et d'autonomie des données) et d'une couche d'infrastructure transverse :

| Domaine / Sous-domaine | Type de domaine | Responsabilités clés | Entités / Concepts principaux | Service propriétaire |
| :--- | :--- | :--- | :--- | :--- |
| **Identité, Authentification et Sessions** | Domaine de support (*Supporting*) | Enregistrement des utilisateurs, hachage sécurisé Argon2id, émission et vérification de jetons JWT `RS256`, gestion des sessions actives, rotation des refresh tokens et protection CSRF. | `users`, `roles`, `user_roles`, `sessions`, `refresh_tokens` | **Identity Service** (`identity-service`, port `8081`, DB `identity_db`) |
| **Gestion et Cycle de vie des Actifs Visuels** | Domaine cœur (*Core — Stockage & Gouvernance*) | Ingestion sécurisée PNG/JPEG, validation structurelle, correction d'orientation EXIF, suppression des métadonnées, stockage objet privé S3, réservations concurrentes de sources, purge physique asynchrone et expiration temporaire (24 h). | `assets` (`ORIGINAL` / `RESTORED`), `asset_reservations`, `outbox_messages` | **Asset Service** (`asset-service`, port `8082`, DB `asset_db`, SeaweedFS) |
| **Orchestration des Restaurations et Catalogue Modèles** | Domaine cœur (*Core — Workflow & Traçabilité*) | Catalogue des versions de modèles disponibles (`DNCNN`, `LIGHT_UNET`), soumission de jobs, machine à états (`PENDING` → `PROCESSING` → `COMPLETED`/`FAILED`), gestion des 3 tentatives, timeouts 60 s, relance manuelle et autorisation officielle des résultats. | `model_versions`, `restoration_jobs`, `processing_attempts`, `outbox_messages` | **Restoration Service** (`restoration-service`, port `8083`, DB `restoration_db`) |
| **Inférence Deep Learning (Débruitage)** | Domaine cœur (*Core — Calcul IA*) | Chargement sécurisé et vérifié (SHA-256) des poids PyTorch (`DnCNN`, `LightUNet`), prétraitement en niveaux de gris, exécution isolée en sous-processus CPU, post-traitement PNG et émission d'événements d'avancement. | `ModelManifest`, `Catalog`, `DnCNN`, `LightUNet`, `ResidualLightUNet` *(stateless, sans base de données)* | **Inference Service** (`inference-service`, port `8000`, stateless) |
| **Routage, Découverte, Configuration & Edge** | Infrastructure transverse | Terminaison TLS (Nginx) + UI statique, filtrage de sécurité et routage dynamique (Gateway), annuaire de services (Eureka), configuration centralisée native (Config Server). | Routes publiques `/api/**`, configuration `config-repo/*.yml`, registre Eureka | **Nginx**, **API Gateway** (`8080`), **Discovery** (`8761`), **Config Server** (`8888`) |

## 2. Décomposition en microservices indépendants (T1.4)

### 2.1 Structure modulaire vérifiée

Le dépôt suit une organisation monorepo rigoureusement découplée :
- **6 applications Java 21 indépendantes** regroupées uniquement pour la construction sous un POM parent Maven (`ma.medrestore:medrestore-parent:0.1.0-SNAPSHOT`), **sans aucun module ou JAR de domaine partagé** :
  - `services/identity-service`
  - `services/asset-service`
  - `services/restoration-service`
  - `gateway`
  - `infrastructure/discovery-server`
  - `infrastructure/config-server`
- **1 microservice Python indépendant** (`services/inference-service`), doté de son propre `Dockerfile`, de ses dépendances `requirements.txt` (PyTorch, FastAPI, Pika, HTTPX, Pillow) et de sa suite `pytest`.
- **1 frontend autonome** (`frontend/`), servi par Nginx en tant que pages HTML statiques et modules ES natifs, jouant aussi le rôle de proxy inverse TLS vers `gateway:8080`.

### 2.2 Justification de la séparation des responsabilités

1. **Isolation technologique Java / Python** : La logique métier transactionnelle (authentification, réservations SQL, machine à états, outbox) bénéficie de la robustesse de l'écosystème Java 21 / Spring Boot / Flyway, tandis que l'exécution des modèles neuronaux (`torch`) impose un runtime Python isolé dans un sous-processus (`spawn`) afin de ne pas bloquer l'I/O AMQP ni polluer les services Java avec des bibliothèques natives C++/PyTorch.
2. **Séparation stricte du binaire et du métier (*Asset* vs *Restoration*)** :
   - Les octets des images médicales ne transitent jamais par `restoration-service` ni par RabbitMQ : `asset-service` est le propriétaire exclusif de SeaweedFS S3.
   - Inversement, `asset-service` ne connaît pas les états métier des jobs : pour exposer un résultat restauré (`RESTORED`), il interroge l'autorité de `restoration-service` (`/internal/restorations/{jobId}/result-authorization`).
   - Ce découplage garantit qu'une tentative échouée ou concurrente ne puisse jamais exposer un fichier temporaire non officiel.
3. **Indépendance des bases de données (*Database-per-Service*)** : Chaque service métier Java possède son propre schéma logique PostgreSQL (`identity_db`, `asset_db`, `restoration_db`) et son propre rôle SQL à privilèges restreints (`identity_user`, `asset_user`, `restoration_user`). Aucune jointure ni clé étrangère inter-bases n'existe.
4. **Scalabilité différenciée** : Le worker Python (`inference-service`), gourmand en CPU et mémoire lors des passes PyTorch, peut être arrêté, redémarré ou redimensionné indépendamment sans interrompre l'authentification, le téléversement d'images ni l'acceptation asynchrone (`202 Accepted`) des jobs de restauration.
5. **Réduction de la surface d'attaque** : Seul Nginx (`127.0.0.1:8443`) est exposé sur l'hôte par défaut. Les réseaux Docker `service`, `database`, `messaging` et `storage` sont configurés avec `internal: true`.


**Figure 2.1 — Acteurs du système, domaines métier et frontières de responsabilité** (`S1-02` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-01/diagrams/svg/S1-02-acteurs-domaines.svg`)


---

# Chapitre 3 — Fiches Descriptives des Microservices et Infrastructure (T1.5)

---

## 1. Identity Service (`identity-service`)

| Attribut | Valeur vérifiée |
| :--- | :--- |
| **Nom** | `identity-service` (`ma.medrestore.identity.IdentityApplication`) |
| **Port / Réseaux** | `8081` · Réseaux Docker `service`, `database` |
| **Finalité** | Gérer les identités, l'authentification, l'émission/vérification des JWT `RS256`, les sessions actives et la rotation des jetons de rafraîchissement. |
| **Responsabilités métiers** | Inscription (`ROLE_USER` uniquement), connexion avec Argon2id, maintien de session 7 jours, rotation atomique du refresh token + CSRF HMAC-SHA256, révocation à la déconnexion, lecture/mise à jour du profil personnel, validation autoritaire de session pour la Gateway. *(Note : les routes `/api/admin/**` prévues par la Gateway ne sont pas encore implémentées dans ce service.)* |
| **Stack technologique** | Java 21, Spring Boot `4.1.3` (`spring-boot-starter-webmvc`, `spring-boot-starter-jdbc`, `spring-boot-starter-validation`, `spring-boot-starter-actuator`), `spring-security-crypto` (Argon2id), Flyway, PostgreSQL JDBC, Spring Cloud Config Client & Netflix Eureka Client. |
| **Persistance** | Base PostgreSQL `identity_db` (utilisateur `identity_user`). Tables : `users`, `roles`, `user_roles`, `sessions`, `refresh_tokens`. |
| **Interfaces exposées** | **Publiques (via Gateway)** : `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/refresh`, `POST /api/auth/logout`, `GET /api/users/me`, `PATCH /api/users/me`.<br>**Privées** : `POST /internal/auth/session/validate`, `GET /actuator/health/**`. |
| **Interfaces consommées** | Config Server (`8888`), Eureka (`8761`), PostgreSQL (`5432`). |
| **Événements RabbitMQ** | Aucun (publie et consomme zéro message AMQP ; service purement synchrone). |
| **Sécurité** | Clé privée RSA montée en lecture seule (`/run/secrets/jwt-private.pem`) exclusive à ce service ; clé publique monté pour `JwtVerifier` ; `CSRF_SIGNING_SECRET` pour HMAC-SHA256 ; `GATEWAY_SERVICE_TOKEN` vérifié en temps constant sur `/internal/auth/session/validate` ; validation `TRUSTED_ORIGIN` sur `refresh`/`logout`. |
| **Gestion des erreurs** | `ProblemDetailsHandler` (`@RestControllerAdvice`) produisant du `application/problem+json` (RFC 9457) avec codes `VALIDATION_ERROR`, `INVALID_CREDENTIALS`, `FORBIDDEN`, `EMAIL_ALREADY_EXISTS`. |

---

## 2. Asset Service (`asset-service`)

| Attribut | Valeur vérifiée |
| :--- | :--- |
| **Nom** | `asset-service` (`ma.medrestore.asset.AssetApplication`, `@EnableScheduling`) |
| **Port / Réseaux** | `8082` · Réseaux Docker `service`, `database`, `messaging`, `storage` |
| **Finalité** | Gérer de manière exclusive le cycle de vie, la sécurité, les métadonnées et le stockage objet privé des images originales et restaurées. |
| **Responsabilités métiers** | Téléversement multipart (PNG/JPEG ≤ 10 Mo, ≤ 4096×4096, ≤ 16 MP), validation par décodage réel `ImageIO`, transformation EXIF (orientations 1–8) et ré-encodage assaini sans métadonnées, stockage S3 privé, gestion de la rétention (`TEMPORARY` 24 h / `PERSISTENT`), réservations par job, enregistrement privé des résultats d'inférence, suppression asynchrone avec confirmation d'absence S3, publication outbox `asset.deleted` / `asset.expired`. |
| **Stack technologique** | Java 21, Spring Boot `4.1.3` (`webmvc`, `jdbc`, `flyway`, `actuator`), `io.minio:minio:8.5.17` (client S3), `com.rabbitmq:amqp-client`, `java.net.http.HttpClient`, Spring Cloud Config & Eureka Client. |
| **Persistance** | Base PostgreSQL `asset_db` (`asset_user`). Tables : `assets`, `asset_reservations`, `outbox_messages`. Stockage objet privé : bucket S3 `medrestore-assets` dans SeaweedFS (`http://seaweedfs:8333`). |
| **Interfaces exposées** | **Publiques (via Gateway)** : `POST /api/assets`, `GET /api/assets`, `GET /api/assets/{id}`, `GET /api/assets/{id}/preview`, `GET /api/assets/{id}/download`, `DELETE /api/assets/{id}`.<br>**Privées** : `GET /internal/assets/{id}`, `POST /internal/assets/{id}/reservations`, `DELETE /internal/assets/{id}/reservations/{jobId}`, `GET /internal/assets/{id}/content`, `POST /internal/assets/results`, `GET /actuator/health/**`. |
| **Interfaces consommées** | `GET /internal/restorations/{jobId}/result-authorization` sur `restoration-service:8083` (`ASSET_SERVICE_TOKEN`), SeaweedFS S3, PostgreSQL, RabbitMQ, Config Server, Eureka. |
| **Événements RabbitMQ** | **Publie** (`medrestore.exchange`) : `asset.deleted`, `asset.expired` via outbox (toutes les 5 s).<br>**Consomme** (`asset.events`) : `restoration.completed`, `restoration.failed` (toutes les 5 s) pour libérer les réservations et prolonger les expirations temporaires. |
| **Sécurité** | `GatewayTokenFilter` (`X-Service-Token` sur `/api/assets/**`), `JwtOwner` (vérification `RS256` + `ROLE_USER` + extraction `sub`), isolation SQL `owner_id`, tokens internes distincts (`RESTORATION_SERVICE_TOKEN`, `INFERENCE_SERVICE_TOKEN`), autorisation distante obligatoire avant lecture/téléchargement d'un `RESTORED` (fail-closed `503`). |
| **Gestion des erreurs** | `ResponseStatusException` (400, 401, 403, 404, 409, 413, 415, 503). Compensation S3 (`storage.delete(key)`) en cas d'échec d'insertion SQL après `PUT` ; travailleurs schedulés (`DeletionWorker` 30 s / 5 min) tolérants aux pannes S3/DB. |

---

## 3. Restoration Service (`restoration-service`)

| Attribut | Valeur vérifiée |
| :--- | :--- |
| **Nom** | `restoration-service` (`ma.medrestore.restoration.RestorationApplication`, `@EnableScheduling`) |
| **Port / Réseaux** | `8083` · Réseaux Docker `service`, `database`, `messaging` |
| **Finalité** | Orchestrer les demandes de restauration d'images, gérer le catalogue des versions de modèles, la machine à états des jobs, les tentatives et les reprises. |
| **Responsabilités métiers** | Exposition des modèles disponibles (`model_versions`), soumission de jobs (`AUTOMATIC` ou `MANUAL`), réservation préalable de la source via `AssetClient`, écriture transactionnelle (`restoration_jobs` + `processing_attempts` + `outbox_messages`), machine à états (`JobStateMachine`) avec verrouillage pessimiste `FOR UPDATE OF j`, gestion des 3 tentatives (délais 5 s / 15 s via `available_at`), surveillance des timeouts 60 s (`RecoveryWorker` toutes les 10 s), relance manuelle (`retryOfJobId`), autorisation officielle des résultats et suivi de disponibilité des actifs. |
| **Stack technologique** | Java 21, Spring Boot `4.1.3` (`webmvc`, `jdbc`, `flyway`, `actuator`), `com.rabbitmq:amqp-client`, `java.net.http.HttpClient`, Spring Cloud Config & Eureka Client. |
| **Persistance** | Base PostgreSQL `restoration_db` (`restoration_user`). Tables : `model_versions`, `restoration_jobs`, `processing_attempts`, `outbox_messages`. |
| **Interfaces exposées** | **Publiques (via Gateway)** : `POST /api/restorations`, `GET /api/restorations`, `GET /api/restorations/{jobId}`, `POST /api/restorations/{jobId}/retry`, `GET /api/models`.<br>**Privées** : `GET /internal/restorations/{jobId}/result-authorization`, `GET /actuator/health/**`. |
| **Interfaces consommées** | `GET /internal/assets/{id}`, `POST /internal/assets/{id}/reservations`, `DELETE /internal/assets/{id}/reservations/{jobId}` sur `asset-service:8082` (`RESTORATION_SERVICE_TOKEN`), PostgreSQL, RabbitMQ, Config Server, Eureka. |
| **Événements RabbitMQ** | **Publie** (`medrestore.exchange`) : `restoration.requested`, `restoration.completed`, `restoration.failed` via outbox (toutes les 1 s).<br>**Consomme** (`restoration.events`) : `inference.started`, `inference.succeeded`, `inference.failed`, `asset.deleted`, `asset.expired` (toutes les 1 s). |
| **Sécurité** | `GatewayTokenFilter` (`X-Service-Token`), `JwtOwner` (`RS256` + `ROLE_USER`), filtrage `user_id`, token `ASSET_SERVICE_TOKEN` sur l'endpoint interne d'autorisation. |
| **Gestion des erreurs** | `ResponseStatusException` (400, 401, 403, 404, 409, 503). Si la création SQL échoue après réservation, renvoie `503` contenant `jobId=` pour permettre la réconciliation sans réessayer aveuglément. |

---

## 4. Inference Service (`inference-service`)

| Attribut | Valeur vérifiée |
| :--- | :--- |
| **Nom** | `inference-service` (`services/inference-service`, worker `inference_service.app.worker` + API FastAPI `inference_service.app.main`) |
| **Port / Réseaux** | `8000` (HTTP `/health` dans Compose ; API REST FastAPI autonome optionnelle) · Réseaux Docker `service`, `messaging` |
| **Finalité** | Exécuter les modèles de débruitage PyTorch (`DnCNN`, `LightUNet`) de façon asynchrone, isolée et vérifiée par empreinte SHA-256. |
| **Responsabilités métiers** | Validation stricte du manifeste JSON et des checkpoints `.pt` (`ModelManifest` + SHA-256), consommation QoS=1 de `inference.jobs`, publication immédiate de `inference.started`, téléchargement du source réservé depuis Asset, exécution PyTorch sur CPU dans un processus fils `spawn` borné à 60 s, encodage PNG niveaux de gris, enregistrement privé du résultat auprès d'Asset, publication avec confirmation de `inference.succeeded` ou `inference.failed`. |
| **Stack technologique** | Python 3.11+ (Docker), PyTorch `>=2.0` (CPU), Pillow, NumPy, PyYAML, `pika >=1.3`, `httpx >=0.27`, FastAPI/Uvicorn (pour le mode REST autonome `/restore`, `/models`, `/health/live`, `/health/ready`). |
| **Persistance** | **Aucune base de données** (*stateless*). Monte en lecture seule `/models` (`MEDRESTORE_MODEL_ROOT`) et `/config/manifest.json` (`MEDRESTORE_MODEL_MANIFEST`). |
| **Interfaces exposées** | **Mode worker (Compose)** : `GET /health` (`200 UP` / `503 DOWN` selon `worker.ready`) sur le port `8000` via `ThreadingHTTPServer`.<br>**Mode API autonome** : `GET /health/live`, `GET /health/ready`, `GET /models`, `POST /restore`. |
| **Interfaces consommées** | `GET /internal/assets/{id}/content`, `POST /internal/assets/results` sur `asset-service:8082` (`INFERENCE_SERVICE_TOKEN`). |
| **Événements RabbitMQ** | **Consomme** (`inference.jobs`) : `restoration.requested`.<br>**Publie** (`medrestore.exchange`, `mandatory=True`, publisher confirms) : `inference.started`, `inference.succeeded`, `inference.failed`. |
| **Sécurité** | Aucune exposition publique ; réseau interne uniquement ; checksum SHA-256 + `weights_only=True` sur les poids PyTorch ; token `INFERENCE_SERVICE_TOKEN` vers Asset ; utilisateur RabbitMQ `inference_user` restreint à `inference.jobs` et aux clés `inference.*`. |
| **Gestion des erreurs** | Classification explicite via `JobFailure(code, retryable)` : transitoires (`ASSET_TIMEOUT`, `STORAGE_UNAVAILABLE`, `PROCESSING_TIMEOUT`), permanentes (`CHECKPOINT_NOT_FOUND`, `SOURCE_DELETED`, `INVALID_IMAGE`, `INVALID_MODEL_OUTPUT`). Rejet sans requeue pour payload invalide ; rejet avec requeue si la confirmation de publication de résultat échoue. |

---

## 5. Services d'infrastructure et Edge (T1.10)

| Service | Port | Rôle et détails d'implémentation vérifiés |
| :--- | :--- | :--- |
| **Frontend / Edge Nginx (`nginx`)** | `443` (hôte `127.0.0.1:8443`) | Sert les 6 pages HTML statiques (`/login`, `/register`, `/workspace`, `/profile`, `/restorations/new`, `/restorations/{uuid}`), les modules JS/CSS/SVG, applique les en-têtes CSP / `X-Frame-Options: DENY` / `nosniff`, limite le corps à `11m`, et proxifie `/api/` vers `http://gateway:8080` avec `X-Request-Id` et `Origin`. |
| **API Gateway (`api-gateway`)** | `8080` | Spring Cloud Gateway (WebFlux + Netty). `PublicRoutes` déclare 3 routes load-balancées via Eureka (`lb://identity-service`, `lb://asset-service`, `lb://restoration-service`) **en préservant le préfixe `/api`**. `GatewayAccessFilter` applique une liste blanche stricte méthode/URI (les 20 opérations publiques), bloque toute route `/internal/**` ou inconnue (`404`), vérifie le JWT `RS256` localement (`TokenVerifier`), interroge `identity-service` (`WebClient`, timeout 3 s) pour valider la session active et les rôles courants, vérifie le rôle (`ROLE_ADMIN` / `ROLE_USER`), et injecte `X-Service-Token`. |
| **Discovery Server (`discovery-server`)** | `8761` | Spring Cloud Netflix Eureka Server (`register-with-eureka: false`, `fetch-registry: false`). Annuaire central pour la résolution dynamique `lb://...` entre la Gateway et les 3 services Java. Exposé optionnellement sur `127.0.0.1:8761` via `compose.demo.yaml`. |
| **Config Server (`config-server`)** | `8888` | Spring Cloud Config Server en profil `native` (`search-locations: file:/config-repo`). Distribue au démarrage les fichiers `application.yml`, `api-gateway.yml`, `identity-service.yml`, `asset-service.yml` et `restoration-service.yml`. Les secrets réels sont injectés par variables d'environnement Compose et montages `/run/secrets/`. |


**Figure 3.1 — Architecture d'infrastructure, conteneurisation Docker Compose et isolation réseau** (`S1-03` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-01/diagrams/svg/S1-03-infrastructure-deploiement.svg`)


---

# Chapitre 4 — Technologies, Persistance et Matrices de Communication (T1.6–T1.8)

## 1. Tableau des technologies et frameworks par composant (T1.6)

| Couche / Composant | Langage / Runtime | Frameworks & Bibliothèques vérifiés | Versions exactes (dépôt) | Justification technique |
| :--- | :--- | :--- | :--- | :--- |
| **Socle Java & Build** | Java 21 (Eclipse Temurin JRE `21.0.13.1_2-jre-ubi9-minimal`) | Apache Maven Wrapper | Java `21`, Maven `3.9.14`, Compiler Plugin `3.14.1`, Surefire `3.5.4` | Version LTS moderne offrant les `record`, `switch` enrichis, `java.net.http.HttpClient` et le support natif de Spring Boot 4.x. |
| **Parent Spring** | Java 21 | Spring Boot, Spring Cloud | Boot `4.1.3`, Cloud `2025.1.5` (BOM : Gateway `5.0.5`, Config `5.0.7`, Netflix Eureka `5.0.4`) | Alignement sur les lignes stables gérées par BOM ; gestion unifiée des dépendances entre les 6 modules Java. |
| **Identity Service** | Java 21 | `spring-boot-starter-webmvc`, `jdbc`, `validation`, `actuator`, `flyway`, `spring-security-crypto` (Argon2id), PostgreSQL driver | Boot `4.1.3` (BOM) | WebMVC + `JdbcTemplate` sans surcharge JPA ; Argon2id recommandé pour le hachage résistant GPU/ASIC ; signature JWT `RS256` via JCA standard (`java.security.Signature`). |
| **Asset Service** | Java 21 | `webmvc`, `jdbc`, `flyway`, `actuator`, `io.minio:minio`, `com.rabbitmq:amqp-client`, `javax.imageio` | Boot `4.1.3`, MinIO SDK `8.5.17` | Client S3 léger (`minio` 8.5.17) compatible SeaweedFS ; `ImageIO` natif pour validation pixel/EXIF sans dépendance native externe ; client AMQP direct pour contrôle fin des confirms et `basicGet`. |
| **Restoration Service** | Java 21 | `webmvc`, `jdbc`, `flyway`, `actuator`, `com.rabbitmq:amqp-client`, `java.net.http.HttpClient` | Boot `4.1.3` (BOM) | Transactions SQL explicites (`JdbcTemplate` + `FOR UPDATE OF j`), ordonnancement Spring `@Scheduled` (outbox 1 s, recovery 10 s), zéro dépendance JPA/OpenFeign superflue. |
| **API Gateway** | Java 21 | `spring-cloud-starter-gateway-server-webflux`, `loadbalancer`, `netflix-eureka-client`, `config`, `actuator` | Cloud `2025.1.5` (BOM) | Architecture réactive Netty/WebFlux adaptée au filtrage global non bloquant (`GlobalFilter`), routage `lb://` via Eureka et validation distante asynchrone par `WebClient`. |
| **Discovery & Config** | Java 21 | `spring-cloud-starter-netflix-eureka-server`, `spring-cloud-config-server`, `actuator` | Cloud `2025.1.5` (BOM) | Annuaire de services Eureka et distribution centralisée de configuration YAML en mode `native` (`config-repo/`). |
| **Inference Service** | Python 3.11+ (Docker) / testé localement 3.14.4 | `torch >=2.0` (CPU), `fastapi >=0.115,<1`, `uvicorn >=0.30,<1`, `pika >=1.3,<2`, `httpx >=0.27,<1`, `Pillow >=10,<13`, `numpy >=1.24,<3`, `PyYAML >=6,<7` | Contraintes dans `requirements.txt` *(pas de lockfile figé dans Git)* | Écosystème standard de deep learning (PyTorch) ; `multiprocessing` (`spawn`) pour isoler les calculs CPU et respecter le budget de 60 s sans bloquer le heartbeat Pika. |
| **Frontend Web** | HTML5 / CSS3 / ES Modules natifs | Aucun bundler ni framework JS externe (`node` utilisé uniquement pour syntaxe et `node:test`) | Standard navigateur moderne | Zéro dette de build frontend ; sécurité renforcée par CSP stricte (`script-src 'self'`), stockage du JWT uniquement en mémoire vive et récupération d'images via `Blob` URL. |
| **Edge / Reverse Proxy** | Nginx | `nginx:1.30.9-alpine` (image frontend) | `1.30.9-alpine` | Terminaison TLS 1.2/1.3, en-têtes de sécurité HTTP, hébergement statique et reverse proxy `/api/` vers la Gateway. |
| **Broker de messages** | Erlang / RabbitMQ | `rabbitmq:4.3.8-management` (`sha256:232bd41fe...`) | `4.3.8-management` | Files `quorum` durables, échange `topic`, Dead-Letter Exchange (`medrestore.dlx`), `x-delivery-limit: 2`, utilisateurs isolés par vhost `medrestore`. |
| **Stockage Objet** | Go / SeaweedFS | `chrislusf/seaweedfs:4.57` (`sha256:ac75168c5...`) | `4.57` | Passerelle S3 légère (`-filer -s3`) en un seul conteneur avec `-volume.max=8`, adaptée au laboratoire local privé sans l'empreinte d'un cluster MinIO/Ceph complet. |
| **CI / CD** | GitHub Actions & Jenkins | `backend-ci.yml`, `Jenkinsfile`, `medrestore/jenkins:2.580.3` (`ci/compose.yaml`) | Jenkins `2.580.3`, `PyYAML 6.0.3`, `jsonschema 4.26.0`, `pytest 8.4.2` | Double chaîne CI : validation rapide sur PR/push GitHub + pipeline Jenkins local automatisé via JCasC. |

> [!NOTE]
> Dans `pom.xml`, `<springdoc.version>3.2.1</springdoc.version>` est déclaré comme propriété parent, mais aucun starter `springdoc` n'est actuellement importé dans les `pom.xml` des microservices. La documentation OpenAPI est maintenue de façon déclarative sous `docs/contracts/openapi/` et reconstruite ici sous `docs/academic-deliverables/contracts/openapi/`.

## 2. Choix des bases de données et stockage par microservice (T1.7)

| Microservice | SGBD / Moteur de stockage | Identifiant logique & Rôle SQL | Tables / Ressources détenues | Migrations / Initialisation | Justification architecturale |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Identity Service** | PostgreSQL `17.12` (`sha256:97fb5337...`) | Base `identity_db`, rôle exclusif `identity_user` | 5 tables : `users`, `roles`, `user_roles`, `sessions`, `refresh_tokens` | `10-create-databases.sh` + Flyway `V1__identity_mvp_schema.sql` | Données hautement relationnelles nécessitant unicité normalisée (`email`), intégrité référentielle stricte et révocation transactionnelle de sessions. |
| **Asset Service** | PostgreSQL `17.12` + SeaweedFS S3 `4.57` | Base `asset_db` (`asset_user`) + Bucket S3 privé `medrestore-assets` | 3 tables : `assets`, `asset_reservations`, `outbox_messages` + préfixes S3 `originals/{owner}/{id}` et `results/{jobId}/{attempt}/{uuid}` | `10-create-databases.sh` + Flyway `V1` à `V4` + `Initialize-SeaweedBucket.ps1` | Séparation nette entre métadonnées transactionnelles (verrous `FOR UPDATE`, réservations, outbox JSONB) dans PostgreSQL et octets binaires dans le stockage objet S3 privé. |
| **Restoration Service** | PostgreSQL `17.12` | Base `restoration_db`, rôle exclusif `restoration_user` | 4 tables : `model_versions`, `restoration_jobs`, `processing_attempts`, `outbox_messages` | `10-create-databases.sh` + Flyway `V1` & `V2` | Garantie ACID sur les transitions d'état de la machine à états, unicité des tentatives actives (`attempt_current_unique`), contraintes `CHECK` de forme d'état et outbox transactionnel (`available_at`). |
| **Inference Service** | **Aucune base de données** (*Stateless*) | N/A (système de fichiers monté en `:ro` pour poids & manifeste) | Fichiers externes `/models/**/best_model.pt` et `/config/manifest.json` | Aucune migration ; validation SHA-256 au démarrage par `ModelManifest` | L'inférence est un traitement pur (*stateless*) ; conserver l'état des jobs et des fichiers dans les services Java permet de redémarrer ou répliquer le worker sans perte d'état. |
| **Gateway / Discovery / Config** | **Aucune base de données** (*Stateless*) | N/A (`config-repo/` monté `:ro` pour Config Server) | État en mémoire (registre Eureka, routes Gateway) | Configuration YAML statique | Composants purement techniques ; les routes et le registre sont reconstruits dynamiquement au démarrage. |

### Total consolidé du schéma relationnel
- **1 conteneur PostgreSQL 17.12** hébergeant **3 bases logiques isolées** (`REVOKE ALL ON DATABASE ... FROM PUBLIC`).
- **12 tables métiers et outbox** au total : `5` (`identity_db`) + `3` (`asset_db`) + `4` (`restoration_db`), hors tables d'historique interne Flyway (`flyway_schema_history`).
- **0 clé étrangère inter-bases** : les références croisées (`owner_id`, `user_id`, `source_asset_id`, `result_asset_id`, `job_id`) sont portées par des UUID logiques validés par API ou événements.

## 1. Communications synchrones (T1.8)

Contrairement à une architecture utilisant OpenFeign ou gRPC, l'implémentation réelle de **MedRestore** s'appuie exclusivement sur **HTTP/1.1 REST** et des clients standard légers :
- **Frontend → Nginx** : `fetch` natif (same-origin HTTPS, `credentials: 'same-origin'`).
- **Nginx → API Gateway** : `proxy_pass http://gateway:8080` sur `/api/`.
- **API Gateway → Identity / Asset / Restoration** : routage Spring Cloud Gateway WebFlux (`lb://identity-service`, `lb://asset-service`, `lb://restoration-service`) via **Eureka + Spring Cloud LoadBalancer**, en **conservant le préfixe `/api`** (aucun `StripPrefix`), plus `WebClient` (timeout 3 s) pour valider la session auprès d'`identity-service`.
- **Restoration Service → Asset Service** : `java.net.http.HttpClient` (`AssetClient.java`, timeout connexion 2 s, requête 10 s) ciblant `http://asset-service:8082` par DNS Docker interne.
- **Asset Service → Restoration Service** : `java.net.http.HttpClient` (`OfficialResultAuthorization.java`, timeout connexion 2 s, requête 10 s) ciblant `http://restoration-service:8083`.
- **Inference Service → Asset Service** : `httpx.Client` (`worker_processor.AssetClient`, streaming avec budget restant borné à 30 s et `connect=2s`) ciblant `http://asset-service:8082`.
- **Asset Service → SeaweedFS** : SDK S3 `io.minio:minio:8.5.17` (`StorageClient.java`) sur `http://seaweedfs:8333`.

### 1.1 Matrice détaillée des communications synchrones

| Source | Destination | Protocole / Client | Interface / Route | Finalité | Authentification | Gestion des erreurs & Timeouts |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Navigateur** | **Nginx (Frontend)** | HTTPS (TLS 1.2/1.3), `fetch` | `/login`, `/workspace`, `/api/**` | Chargement UI statique et appels API same-origin | Cookies `medrestore_refresh`/`csrf` + JWT en mémoire | `ApiError` JS ; refus de re-soumission automatique sur 503/réseau (`restoration-new.js`) |
| **Nginx** | **API Gateway** | HTTP (`proxy_pass`) | `/api/**` (`http://gateway:8080`) | Relais inverse avec `X-Request-Id`, `X-Forwarded-For`, `Origin` | Transmission transparente des en-têtes | `client_max_body_size 11m`, `proxy_buffering off` |
| **API Gateway** | **Identity Service** | HTTP (`WebClient`) | `POST /internal/auth/session/validate` | Vérification autoritaire de session active et des rôles | `Authorization: Bearer <JWT>` + `X-Service-Token: <GATEWAY_SERVICE_TOKEN>` | Timeout `3 s` ; `401` si session invalide ; fail-closed `503 DEPENDENCY_UNAVAILABLE` si Identity indisponible |
| **API Gateway** | **Identity / Asset / Restoration** | HTTP (`lb://` Eureka) | `/api/auth/**`, `/api/users/**`, `/api/assets/**`, `/api/restorations/**`, `/api/models` | Acheminement des 20 opérations publiques autorisées (note : `/api/admin/**` autorisé par filtre mais 404 sans contrôleur) | JWT vérifié + `X-Service-Token` réécrit (`GATEWAY_SERVICE_TOKEN`) | Liste blanche stricte → `404` si route inconnue/privée ; `401`/`403` avant forwarding |
| **Restoration Service** | **Asset Service** | HTTP (`HttpClient`) | `GET /internal/assets/{id}?ownerId=...` | Vérifier existence, propriété et mode de stockage de la source | `X-Service-Token: <RESTORATION_SERVICE_TOKEN>` | Connexion `2 s`, lecture `10 s` ; `404` → `404`, autre/`IOException` → `503` |
| **Restoration Service** | **Asset Service** | HTTP (`HttpClient`) | `POST /internal/assets/{id}/reservations?ownerId=...&jobId=...` | Réserver l'image source avant de committer le job | `X-Service-Token: <RESTORATION_SERVICE_TOKEN>` | Connexion `2 s`, lecture `10 s` ; `201`/`200` idempotent, `409` → conflit, sinon `503` |
| **Restoration Service** | **Asset Service** | HTTP (`HttpClient`) | `DELETE /internal/assets/{id}/reservations/{jobId}` | Libérer une réservation (helper présent dans `AssetClient.release`) | `X-Service-Token: <RESTORATION_SERVICE_TOKEN>` | Connexion `2 s`, lecture `10 s` ; `204` attendu |
| **Asset Service** | **Restoration Service** | HTTP (`HttpClient`) | `GET /internal/restorations/{jobId}/result-authorization?ownerId=...&resultAssetId=...` | Confirmer qu'un actif `RESTORED` est le résultat officiel d'un job `COMPLETED` | `X-Service-Token: <ASSET_SERVICE_TOKEN>` | Connexion `2 s`, lecture `10 s` ; `404` → `404`, panne/incohérence → fail-closed `503` |
| **Inference Worker** | **Asset Service** | HTTP (`httpx.Client` stream) | `GET /internal/assets/{id}/content?jobId=...` | Télécharger les octets d'une source activement réservée | `X-Service-Token: <INFERENCE_SERVICE_TOKEN>` | Streaming plafonné à `10 Mo`, budget `min(30s, remaining)`, `connect=2s` ; `404/409` → `SOURCE_DELETED`, timeout → `ASSET_TIMEOUT` |
| **Inference Worker** | **Asset Service** | HTTP (`httpx.Client` multipart) | `POST /internal/assets/results` | Enregistrer le PNG restauré pour `(jobId, attemptNumber)` | `X-Service-Token: <INFERENCE_SERVICE_TOKEN>` | Budget `min(30s, remaining)` ; `404/409` → `SOURCE_DELETED`, erreur → `STORAGE_UNAVAILABLE` |
| **Asset Service** | **SeaweedFS S3** | HTTP S3 (`MinioClient`) | `putObject`, `getObject`, `removeObject`, `statObject` (`medrestore-assets`) | Stockage, lecture et confirmation d'absence des binaires | `S3_ACCESS_KEY` / `S3_SECRET_KEY` | Compensation `storage.delete` si INSERT DB échoue ; reprise `DeletionWorker` toutes les 30 s si S3 indisponible |
| **Services Java** | **Config Server / Eureka** | HTTP REST | `config-server:8888`, `discovery-server:8761/eureka/` | Récupération YAML au démarrage & heartbeat Eureka | Réseau Docker interne `service` | Démarrage bloqué/conditionné par `depends_on: service_healthy` |
| **Docker / Orchestrateur** | **Tous les services** | HTTP GET | `/actuator/health/readiness` (Java), `/health` (Python `8000`) | Sondes de disponibilité des conteneurs | Réseau interne uniquement | `200 UP` / `503 DOWN` |

---

## 2. Communications asynchrones — RabbitMQ (T1.9)

### 2.1 Topologie AMQP déclarée (`infrastructure/rabbitmq/definitions.json`)

- **Virtual Host** : `medrestore` (port AMQP `5672` sur réseau `messaging` interne uniquement ; interface de gestion `15672` désactivée par défaut et exposée en loopback uniquement avec `compose.demo.yaml`).
- **Exchanges** :
  - `medrestore.exchange` : type **`topic`**, `durable: true`, `auto_delete: false`.
  - `medrestore.dlx` : type **`direct`**, `durable: true`, `auto_delete: false` (Dead-Letter Exchange).
- **Files d'attente (Queues)** : toutes déclarées `durable: true`, **`x-queue-type: quorum`**. Les 3 files métiers portent `x-dead-letter-exchange: medrestore.dlx`, `x-dead-letter-routing-key: dead` et `x-delivery-limit: 2`.
  - `inference.jobs` ← liée à `restoration.requested`
  - `restoration.events` ← liée à `inference.started`, `inference.succeeded`, `inference.failed`, `asset.deleted`, `asset.expired`
  - `asset.events` ← liée à `restoration.completed`, `restoration.failed`
  - `medrestore.dlq` ← liée à `medrestore.dlx` avec la clé `dead` (sans rejeu automatique).

### 2.2 Matrice des 8 messages AMQP (1 commande + 7 événements)

Tous les messages partagent l'enveloppe JSON canonique : `{ eventId (UUID), schemaVersion (1), occurredAt (ISO-8601 UTC Z), correlationId (UUID), payload (objet) }` avec persistance `deliveryMode=2` et `contentType=application/json`.

| Clé de routage | Nature | Producteur | File cible | Consommateur | Champs du `payload` | Cadence / Mécanisme réel |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `restoration.requested` | Commande | **Restoration** | `inference.jobs` | **Inference** | `jobId`, `sourceAssetId`, `model`, `modelVersion`, `attemptNumber` | Outbox `restoration_db` (`available_at`), poll `1 s` (`RestorationMessaging.publish`), consumer Pika `basic_consume` `qos=1` |
| `inference.started` | Événement | **Inference** | `restoration.events` | **Restoration** | `jobId`, `attemptNumber` | Publication synchrone confirmée avant calcul dans `Worker.on_delivery` ; poll `1 s` `basicGet` (`RestorationMessaging.consume`) |
| `inference.succeeded` | Événement | **Inference** | `restoration.events` | **Restoration** | `jobId`, `attemptNumber`, `resultAssetId`, `inferenceDurationMs` | Publication confirmée sur thread I/O avant `basic_ack` ; poll `1 s` |
| `inference.failed` | Événement | **Inference** | `restoration.events` | **Restoration** | `jobId`, `attemptNumber`, `errorCode`, `retryable` | Publication confirmée sur thread I/O avant `basic_ack` ; déclenche retry 5 s/15 s ou échec terminal |
| `restoration.completed` | Événement | **Restoration** | `asset.events` | **Asset** | `jobId`, `sourceAssetId`, `resultAssetId`, `terminalAt` | Outbox `restoration_db` (poll `1 s`) ; consommateur `AssetMessaging.consumeTerminal` (`basicGet` toutes les `5 s`) |
| `restoration.failed` | Événement | **Restoration** | `asset.events` | **Asset** | `jobId`, `sourceAssetId`, `errorCode`, `terminalAt` | Outbox `restoration_db` (poll `1 s`) ; libère réservation et ajuste rétention `TEMPORARY` à `terminalAt + 24h` |
| `asset.deleted` | Événement | **Asset** | `restoration.events` | **Restoration** | `assetId`, `reason` (`USER_REQUESTED` \| `SOURCE_DELETED`), `deletedAt` | Outbox `asset_db` écrit après confirmation d'absence S3 ; poll `5 s` (`AssetMessaging.publish`) |
| `asset.expired` | Événement | **Asset** | `restoration.events` | **Restoration** | `assetId`, `reason` (`RETENTION_EXPIRED`), `deletedAt` | Outbox `asset_db` après suppression S3 d'un actif expiré ; poll `5 s` |

### 2.3 Garanties d'acheminement, acquittement et DLQ

1. **Outbox transactionnel (Asset & Restoration)** : la mutation métier SQL et l'insertion dans `outbox_messages` sont effectuées dans la même transaction locale. Les éditeurs schedulés publient avec `mandatory=true` et `channel.confirmSelect()` (`waitForConfirmsOrDie(5000)`), et ne renseignent `published_at` que si le message est confirmé et non retourné.
2. **Acquittement manuel et DLQ** :
   - Messages **malformés** ou de schéma/route inconnus : `basicReject(tag, false)` → routage vers `medrestore.dlx` / `medrestore.dlq` après dépassement éventuel ou rejet direct sans requeue.
   - Erreurs **transitoires** côté consommateur (ex. DB indisponible) : `basicReject(tag, true)` (requeue). Avec `x-delivery-limit: 2` sur les files quorum RabbitMQ, un message rejeté avec requeue de façon répétée finit en DLQ (`medrestore.dlq`). *(Note EC-07 : la limite exacte `2` vs `3` tentatives de livraison sur RabbitMQ 4.3.8 reste un point d'attention documenté.)*
3. **Droits AMQP cloisonnés (`Initialize-RabbitMq.ps1`)** : chaque service dispose d'un utilisateur dédié (`asset_user`, `restoration_user`, `inference_user`) avec `Configure: ^$`, écriture restreinte à `medrestore.exchange` et permissions par expression régulière sur ses seules clés de routage.


**Figure 4.1 — Matrice visuelle des communications synchrones HTTP/REST et JWT/X-Service-Token** (`S1-04` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-01/diagrams/svg/S1-04-communications-synchrones.svg`)


**Figure 4.2 — Topologie asynchrone RabbitMQ 4.3.8, files quorum, outbox et file morte (DLQ)** (`S1-05` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-01/diagrams/svg/S1-05-communications-asynchrones.svg`)


---

# Chapitre 5 — Sécurité, Résilience, Observabilité et Justifications (T1.9–T1.14)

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

## 1. Mécanismes de résilience réellement implémentés

L'analyse du code source montre que la résilience de MedRestore repose sur des mécanismes transactionnels et bornés **intégrés directement au code applicatif** (sans bibliothèque externe de *Circuit Breaker* telle que Resilience4j dans les `pom.xml`) :

### 1.1 Fiabilité asynchrone et tolérance aux pannes de dépendances

| Mécanisme | Implémentation vérifiée | Comportement en cas de panne |
| :--- | :--- | :--- |
| **Outbox transactionnel (Restoration & Asset)** | Tables `outbox_messages` + `RestorationMessaging.publish()` (poll `1 s`) & `AssetMessaging.publish()` (poll `5 s`) | Si RabbitMQ est arrêté ou injoignable, les jobs acceptés (`202`) ou suppressions confirmées restent persistés en base avec `published_at IS NULL` et sont publiés automatiquement dès le retour du courtier. La publication utilise `mandatory=true` et `waitForConfirmsOrDie(5000)`. |
| **Machine à états verrouillée & fence par tentative** | `JobStateMachine` (`SELECT ... FOR UPDATE OF j`) + index unique `attempt_current_unique` et `assets_result_attempt_unique` | Empêche toute corruption d'état lors d'événements dupliqués, tardifs ou hors d'ordre. Une issue qui ne correspond pas au `attempt_count` courant ou qui arrive sur un job terminal est ignorée proprement (ACK sans effet). |
| **Retries automatiques avec backoff** | `JobStateMachine.failLocked()` + `outbox_messages.available_at` | Maximum **3 tentatives métiers**. En cas d'erreur transitoire (`ASSET_TIMEOUT`, `STORAGE_UNAVAILABLE`, `PROCESSING_TIMEOUT`), la tentative suivante devient éligible après **5 s** (tentative 1 → 2) puis **15 s** (tentative 2 → 3). Les erreurs permanentes (`INVALID_IMAGE`, `CHECKPOINT_NOT_FOUND`, etc.) terminent immédiatement le job en `FAILED`. |
| **Détection de timeout serveur (60 s)** | `RecoveryWorker.recover()` (`@Scheduled(fixedDelay = 10000)`) | Scanne toutes les 10 s les tentatives en `PROCESSING` dont `started_at <= now - 60s` et les clôture en `PROCESSING_TIMEOUT` (transitoire). |
| **Isolation du calcul CPU & deadline worker (60 s)** | `worker.py` + `worker_processor.process_image()` | Le calcul PyTorch s'exécute dans un processus fils (`multiprocessing.get_context('spawn')`) surveillé par un budget monotone de **60 s**. En cas de dépassement ou de perte de connexion AMQP (`self.cancelled`), le processus fils est terminé (`terminate()` puis `kill()`), préservant la boucle I/O et le heartbeat Pika (`heartbeat=30`). |
| **Timeouts HTTP explicites** | `GatewayAccessFilter` (`WebClient` `3 s`), `AssetClient` / `OfficialResultAuthorization` (`HttpClient` connect `2 s`, read `10 s`), `httpx` worker (`connect=2s`, budget `≤ 30s`) | Évite tout blocage de threads ; les verrous SQL (`FOR UPDATE`) ne sont jamais maintenus pendant un appel réseau distant. |
| **Fail-closed sur sécurité et résultats** | `GatewayAccessFilter` (validation session Identity) & `OfficialResultAuthorization` (Asset → Restoration) | Une panne d'Identity provoque `503 DEPENDENCY_UNAVAILABLE` (sans déconnecter l'utilisateur côté frontend) ; une panne de Restoration bloque l'accès aux images `RESTORED` (`503`). |
| **Compensation & reprise S3** | `AssetController.upload`, `ResultController.result`, `DeletionWorker` (`30 s` / `5 min`) | Si l'insertion DB échoue après `PUT` S3, l'objet orphelin est supprimé immédiatement. Lors d'une suppression logique (`DELETING`), `DeletionWorker` réessaie la suppression S3 toutes les 30 s jusqu'à confirmation d'absence (`statObject` → 404). |

### 1.2 Domaines de panne partagés (Limites assumées)
- **Conteneur PostgreSQL unique** : Bien que les 3 bases (`identity_db`, `asset_db`, `restoration_db`) soient logiquement séparées avec des rôles dédiés, elles partagent le même conteneur `postgres:17.12` dans `compose.yaml`. Une panne de ce conteneur rend tous les services Java indisponibles.
- **Absence de `Resilience4j` et de réplication** : Aucun *Circuit Breaker* ni *Bulkhead* Resilience4j n'est configuré, et chaque service s'exécute en instance unique dans la topologie Docker Compose académique.

## 2. Stratégie de monitoring, logs et traçabilité

### 2.1 Capacités réellement implémentées

| Pilier | État réel dans le code | Détails vérifiés |
| :--- | :--- | :--- |
| **Sondes de santé (Health Checks)** | **Implémenté** | `config-repo/application.yml` active `management.endpoints.web.exposure.include: health` et `management.endpoint.health.probes.enabled: true` sur les 5 services Spring Boot (`/actuator/health/readiness`). Le worker Python expose `GET /health` sur le port `8000` (`{"status": "UP"|"DOWN", "workerReady": bool}`). Chaque service Compose possède un `healthcheck` et des conditions `depends_on: service_healthy`. |
| **Journalisation (Logs)** | **Implémenté (basique)** | SLF4J/Logback côté Java (`GatewayAccessFilter`, `AssetMessaging`, `RestorationMessaging`), `logging` Python (`worker.py`, `main.py`). Consultation centralisée via `docker compose logs`. Aucune donnée sensible (mots de passe, JWT, octets d'image) n'est journalisée. |
| **Corrélation & Traçabilité** | **Partiel** | Nginx génère `X-Request-Id` (`$request_id`) vers la Gateway. Tous les messages RabbitMQ transportent `eventId` et `correlationId` (UUID du job ou de l'actif). Le worker Python propage l'en-tête AMQP optionnel `traceparent` s'il est présent dans les propriétés du message entrant (`worker.py` ligne 69). |
| **Métriques & Dashboards** | **Absent** | **Aucun** endpoint `/actuator/prometheus`, **aucun** `micrometer-registry-prometheus`, et **aucun** conteneur Prometheus, Grafana ou Jaeger n'est présent dans `compose.yaml`. En revanche, `compose.demo.yaml` expose optionnellement en loopback les UI d'administration natives de Eureka (`8761`), RabbitMQ Management (`15672`) et SeaweedFS (`8888`, `9333`, `18080`). |
| **Traçabilité distribuée (OpenTelemetry)** | **Absent** | Aucun agent OpenTelemetry ni collecteur Jaeger n'est déployé ; `ProblemDetails.java` n'inclut pas le champ `traceId`. |

> [!WARNING]
> **Transparence académique (NFR-20 / NFR-21 / NFR-22)** : Les anciens documents de conception (`IMPLEMENTATION-BASELINE.md`) évoquaient un profil optionnel `observability` (Prometheus, Grafana, Jaeger). L'audit du dépôt prouve que cette pile n'a pas été implémentée dans `compose.yaml` ni dans les `pom.xml` ; l'observabilité actuelle repose sur les probes Actuator `/actuator/health`, `/health` du worker Python, les journaux Docker Compose, les tableaux de bord natifs (`compose.demo.yaml`) et la corrélation par `correlationId` / `X-Request-Id`.

## 1. Synthèse des choix structurants

L'architecture de **MedRestore** résulte d'arbitrages pragmatiques visant à concilier les exigences d'un système microservices académique robuste (séparation des responsabilités, sécurité asymétrique, tolérance aux pannes, conteneurisation) avec les contraintes d'un environnement d'exécution local reproductible sur Docker Compose.

## 2. Justification de la décomposition en microservices

1. **Quatre domaines métiers cohésifs plutôt qu'un monolithe ou un nano-découpage** :
   - **Identity** isole la sécurité critique (Argon2id, clé privée RSA, sessions/refresh).
   - **Asset** encapsule toute la complexité liée aux fichiers binaires (ImageIO, EXIF, SeaweedFS S3, rétention 24 h).
   - **Restoration** concentre l'orchestration métier (catalogue de modèles, machine à états, tentatives, retries).
   - **Inference** exécute exclusivement le calcul PyTorch en Python.
   - *Bénéfice* : chaque service possède un cycle de vie et un modèle de données autonomes, tout en évitant la multiplication artificielle de services (ex. pas de micro-service séparé d'audit ou de notification).
2. **Polyglottisme ciblé (Java 21 + Python)** :
   - Le cœur transactionnel et l'écosystème d'infrastructure (Gateway, Eureka, Config) reposent sur **Java 21 / Spring Boot 4.1.3 / Spring Cloud 2025.1.5**, répondant pleinement aux objectifs pédagogiques JEE/Spring Boot.
   - Le moteur d'inférence conserve **Python + PyTorch**, seule pile adaptée au chargement natif des architectures neuronales `DnCNN` et `LightUNet` sans réécriture ni pont JNI complexe.

## 3. Justification des choix de persistance et de stockage

1. **PostgreSQL 17.12 — Pattern *Database-per-Service* logique** :
   - Trois bases (`identity_db`, `asset_db`, `restoration_db`) avec trois rôles dédiés (`identity_user`, `asset_user`, `restoration_user`) garantissent l'étanchéité stricte des données et des schémas Flyway.
   - Mutualiser ces trois bases dans un unique conteneur PostgreSQL constitue un compromis assumé : réduction de la consommation mémoire en environnement local au prix d'un domaine de panne partagé sur le SGBD.
2. **Spring Data JDBC (`JdbcTemplate`) au lieu de JPA / Hibernate** :
   - Le code réel utilise `JdbcTemplate` et des `record` Java immuables plutôt que Hibernate/JPA.
   - *Justification* : contrôle exact des verrous pessimistes (`FOR UPDATE OF j`, `SKIP LOCKED`), des index partiels (`WHERE published_at IS NULL`), des types `JSONB` (`outbox_messages`) et des contraintes `CHECK` PostgreSQL sans génération de requêtes imprévisibles ni problèmes de *lazy loading*.
3. **SeaweedFS S3 exclusivement détenu par Asset Service** :
   - Stocker des images médicales jusqu'à 10 Mo en `BYTEA` PostgreSQL dégraderait les sauvegardes, les transactions et le cache DB.
   - SeaweedFS offre une API S3 standard (consommée via `io.minio:minio:8.5.17`) dans un conteneur léger unique, sans exposer de liens publics ni de port S3 hôte en configuration par défaut.

## 4. Justification des choix de communication et de cohérence distribuée

1. **REST synchrone léger (`WebClient` / `java.net.http.HttpClient` / `httpx`)** :
   - La Gateway utilise `WebClient` (WebFlux) pour la validation de session non bloquante et `lb://` via Eureka pour les services métiers.
   - Les appels internes service-à-service utilisent les clients standard `HttpClient` (Java 11+) et `httpx` (Python) directement sur les noms DNS Docker, éliminant la dépendance à OpenFeign ou gRPC pour seulement 7 endpoints internes.
2. **RabbitMQ 4.3.8 + Outbox transactionnel plutôt que Kafka** :
   - Le besoin principal est le **routage de commandes de travail** (`inference.jobs` avec `prefetch=1` et acquittement par message) et la diffusion ciblée d'événements de cycle de vie (`restoration.events`, `asset.events`), complétés par une `medrestore.dlq` via `medrestore.dlx`.
   - RabbitMQ avec files **quorum** répond nativement au pattern *Competing Consumers* et aux acquittements individuels sans la complexité opérationnelle de Kafka.
   - Le pattern **Outbox transactionnel** (`outbox_messages`) évite le recours à des transactions distribuées 2PC tout en garantissant une livraison *at-least-once* même si RabbitMQ redémarre.
3. **Tolérance aux réplications et idempotence sans verrou distribué (Redis)** :
   - Au lieu d'introduire Redis ou un orchestrateur de saga externe (Camunda/Temporal), l'architecture repose sur des contraintes d'unicité SQL (`assets_result_attempt_unique`), le verrouillage de ligne `FOR UPDATE`, le contrôle d'attempt courant (`JobStateMachine`) et la réconciliation officielle (`OfficialResultAuthorization`).

## 5. Justification des choix de sécurité et d'interface

1. **Sécurité personnalisée RS256 + Validation de session active plutôt que Keycloak** :
   - Évite le déploiement lourd d'un serveur OAuth2/OIDC tiers tout en démontrant la maîtrise complète de la cryptographie `RS256`, du hachage `Argon2id`, de la rotation SHA-256 des refresh tokens et de la protection CSRF double-submit HMAC-SHA256.
   - Le compromis est un couplage synchrone assumé de la Gateway vers `identity-service` (avec fail-closed `503`) afin d'obtenir une révocation immédiate à la déconnexion.
2. **Frontend HTML/CSS/ES Modules natifs derrière Nginx** :
   - Le frontend implémenté abandonne la complexité d'un pipeline Node/React/Vite au profit de 6 pages statiques et de modules ES6 natifs sans étape de compilation (*zero-build*). Cela simplifie l'image Docker, renforce la CSP (`script-src 'self'`) et évite toute fuite de JWT via `localStorage`.

## 6. Choix de déploiement et compromis connus

- **Docker Compose V2** plutôt que Kubernetes : parfaitement adapté au périmètre local/académique ; profils modulaires (`compose.yaml`, `compose.inference.yaml`, `compose.demo.yaml`).
- **Limites identifiées lors de l'audit du code** (documentées en toute transparence) : absence actuelle du contrôleur `/api/admin/**` dans Identity, absence de rate limiting `429`, absence de stack Prometheus/Grafana/Jaeger, et nécessité de monter des poids PyTorch externes (`.pt` non versionnés dans Git) pour exécuter l'inférence réelle.


**Figure 5.1 — Architecture de sécurité en profondeur (TLS, RS256, CSRF HMAC, S3 privé) et résilience** (`S1-06` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-01/diagrams/svg/S1-06-securite-resilience.svg`)


**Figure 5.2 — Diagramme d'architecture microservices globale MedRestore** (`S1-01` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-01/diagrams/svg/S1-01-architecture-globale.svg`)


---

# Chapitre 6 — Processus Métier Principaux et Modèles BPMN 2.0 (T2.1–T2.2)

## 1. Identification des processus métiers principaux (T2.1)

L'audit du code source MedRestore permet d'identifier **six processus métiers principaux réellement implémentés** impliquant des échanges inter-services synchrones et asynchrones :

| ID | Processus métier | Services participants | Déclencheur | Artefacts |
| :--- | :--- | :--- | :--- | :--- |
| **BPMN-01** | Authentification, validation de session Gateway, rotation refresh/CSRF et déconnexion | Frontend/Nginx, API Gateway, Identity Service (`identity_db`) | Soumission formulaire `/login`, `/refresh`, `/logout` ou appel protégé `/api/**` | [BPMN-01.bpmn](models/BPMN-01-authentification-session.bpmn) · [Draw.io](diagrams/drawio/BPMN-01-authentification-session.drawio) |
| **BPMN-02** | Ingestion, validation ImageIO/EXIF et stockage objet privé | Frontend/Nginx, API Gateway, Asset Service (`asset_db`), SeaweedFS S3 | `POST /api/assets` (multipart PNG/JPEG + `storageMode`) | [BPMN-02.bpmn](models/BPMN-02-ingestion-stockage-asset.bpmn) · [Draw.io](diagrams/drawio/BPMN-02-ingestion-stockage-asset.drawio) |
| **BPMN-03** | Soumission de restauration, outbox transactionnel et inférence asynchrone | Restoration Service (`restoration_db`), Asset Service, RabbitMQ, Inference Worker | `POST /api/restorations` (mode `AUTOMATIC` ou `MANUAL`) | [BPMN-03.bpmn](models/BPMN-03-soumission-inference.bpmn) · [Draw.io](diagrams/drawio/BPMN-03-soumission-inference.drawio) |
| **BPMN-04** | Suivi de progression, autorisation officielle et restitution d'image | Frontend, API Gateway, Restoration Service, Asset Service, SeaweedFS | Polling `GET /api/restorations/{jobId}` (2 s) puis `/preview` ou `/download` | [BPMN-04.bpmn](models/BPMN-04-consultation-telechargement.bpmn) · [Draw.io](diagrams/drawio/BPMN-04-consultation-telechargement.drawio) |
| **BPMN-05** | Gestion des échecs, timeout 60 s, retry automatique (5 s / 15 s) et retry manuel | Inference Worker, Restoration Service (`RecoveryWorker`), Asset Service, RabbitMQ | Échec worker, dépassement 60 s ou `POST /api/restorations/{jobId}/retry` | [BPMN-05.bpmn](models/BPMN-05-reprise-erreurs-retry.bpmn) · [Draw.io](diagrams/drawio/BPMN-05-reprise-erreurs-retry.drawio) |
| **BPMN-06** | Suppression manuelle d'actifs et expiration automatique temporaire (24 h) | Asset Service (`DeletionWorker`), SeaweedFS S3, RabbitMQ, Restoration Service | `DELETE /api/assets/{id}` ou horloge `@Scheduled(fixedDelay = 300000)` | [BPMN-06.bpmn](models/BPMN-06-suppression-expiration.bpmn) · [Draw.io](diagrams/drawio/BPMN-06-suppression-expiration.drawio) |

> [!NOTE]
> **Périmètre Administration (ex-BPMN-07 dans l'historique)** : Les routes `/api/admin/**` sont autorisées par `GatewayAccessFilter` pour `ROLE_ADMIN`, mais aucun contrôleur ni service d'administration n'étant implémenté dans `identity-service`, ce processus est classé **non implémenté** et n'est pas modélisé comme comportement exécutable.

## 2. Intervention de chaque microservice dans les processus BPMN (T2.3)

| Microservice / Composant | Rôle exact dans les pools BPMN |
| :--- | :--- |
| **Frontend & Nginx** | Initie les appels same-origin HTTPS, gère le JWT en mémoire vive, les cookies `medrestore_refresh`/`csrf`, le polling 2 s et les `Blob` URL. |
| **API Gateway** | Filtre l'allowlist des 20 routes, vérifie la signature `RS256`, appelle `POST /internal/auth/session/validate` (3 s) et injecte `X-Service-Token`. |
| **Identity Service** | Émet et vérifie les sessions (`identity_db`), hache via Argon2id, effectue la rotation atomique SHA-256 + CSRF HMAC-SHA256. |
| **Asset Service** | Valide les images (`ImageIO`, EXIF), gère les écritures/suppressions SeaweedFS S3, arbitre les réservations par `jobId`, interroge l'autorisation officielle et émet `asset.deleted`/`asset.expired`. |
| **Restoration Service** | Gère le catalogue `model_versions`, orchestre les transitions `PENDING`→`PROCESSING`→`COMPLETED`/`FAILED`, publie `restoration.*` via outbox (1 s), surveille les timeouts 60 s (10 s) et autorise les résultats officiels. |
| **Inference Service** | Consomme `inference.jobs` (QoS=1), émet `inference.started`, télécharge la source réservée, exécute PyTorch dans un processus `spawn` borné à 60 s, enregistre le PNG gris et publie `inference.succeeded`/`inference.failed`. |


**Figure 6.1 — BPMN-01 — Authentification RS256, validation de session, refresh et déconnexion** (`BPMN-01` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/bpmn/diagrams/svg/BPMN-01-authentification-session.svg`)


**Figure 6.2 — BPMN-02 — Ingestion d'image, validation EXIF 1–8 et stockage compensé SeaweedFS** (`BPMN-02` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/bpmn/diagrams/svg/BPMN-02-ingestion-stockage-asset.svg`)


**Figure 6.3 — BPMN-03 — Soumission de restauration, outbox transactionnel et inférence PyTorch** (`BPMN-03` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/bpmn/diagrams/svg/BPMN-03-soumission-inference.svg`)


**Figure 6.4 — BPMN-04 — Suivi de statut par polling, autorisation officielle et restitution binaire** (`BPMN-04` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/bpmn/diagrams/svg/BPMN-04-consultation-telechargement.svg`)


**Figure 6.5 — BPMN-05 — Gestion des pannes, délai 60 s, backoff automatique 5 s / 15 s et retry manuel** (`BPMN-05` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/bpmn/diagrams/svg/BPMN-05-reprise-erreurs-retry.svg`)


**Figure 6.6 — BPMN-06 — Suppression manuelle, expiration automatique 24 h et propagation assetGone** (`BPMN-06` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/bpmn/diagrams/svg/BPMN-06-suppression-expiration.svg`)


---

# Chapitre 7 — Cas d'Utilisation UML (Global et Microservices) (T2.3–T2.5)

Ce document décrit les cas d'utilisation principaux de **MedRestore**, alignés 1:1 avec le diagramme global `UC-00` et les quatre diagrammes par microservice (`UC-01` à `UC-04`).

---

## UC-01 : S'inscrire et s'authentifier (`Identity Service` + `Gateway`)

| Champ | Description |
| :--- | :--- |
| **Identifiant** | `UC-ID-01` / `UC-ID-02` |
| **Objectif** | Permettre à un visiteur de créer un compte actif (`ROLE_USER`) puis d'obtenir une session authentifiée (`RS256` + cookies `refresh`/`csrf`). |
| **Acteur principal** | Visiteur (Anonyme) |
| **Acteurs secondaires** | Nginx Edge, API Gateway, Identity Service (`identity_db`) |
| **Préconditions** | L'email n'est pas déjà enregistré (après normalisation `trim().toLowerCase()`) ; le mot de passe comporte 12 à 128 points de code Unicode. |
| **Déclencheur** | Soumission du formulaire `/register` (`POST /api/auth/register`) puis `/login` (`POST /api/auth/login`). |
| **Scénario nominal** | 1. Pour l'inscription, `RegistrationService` valide les champs, hache le mot de passe avec Argon2id et insère `users` + `user_roles` (`ROLE_USER`) ; retourne `201 Created`.<br>2. Pour la connexion, `LoginService` vérifie le hash Argon2id et le statut `ACTIVE`, puis `RefreshTokenService.issue()` crée une session (7 jours), stocke le SHA-256 du refresh token, signe un JWT `RS256` (900 s) et renvoie `200 OK` avec les cookies `medrestore_refresh` (`HttpOnly`, `Secure`) et `medrestore_csrf` (`Secure`). |
| **Scénarios alternatifs** | - **Refresh de session** (`POST /api/auth/refresh`) : si le JWT en mémoire expire, le frontend envoie le cookie refresh + `X-CSRF-Token` + `Origin`. Identity vérifie le HMAC CSRF, fait tourner atomiquement le hash et émet un nouveau JWT.<br>- **Déconnexion** (`POST /api/auth/logout`) : révoque `sessions.revoked_at` et supprime le `refresh_token`. |
| **Scénarios d'exception** | - `409 Conflict` si email déjà utilisé.<br>- `401 Unauthorized` si identifiants invalides ou compte `SUSPENDED`.<br>- `403 Forbidden` si `Origin` non fiable ou CSRF invalide lors du refresh/logout. |
| **Postconditions** | L'access token est détenu uniquement en mémoire JavaScript ; la session active est vérifiable par la Gateway via `/internal/auth/session/validate`. |

---

## UC-02 : Téléverser et valider une image médicale (`Asset Service`)

| Champ | Description |
| :--- | :--- |
| **Identifiant** | `UC-AS-01` |
| **Objectif** | Ingérer une image PNG ou JPEG valide, l'assainir (EXIF + ré-encodage) et la stocker de manière privée dans SeaweedFS. |
| **Acteur principal** | Utilisateur (`ROLE_USER`) |
| **Acteurs secondaires** | API Gateway, Identity Service (validation session), Asset Service (`asset_db`), SeaweedFS S3 |
| **Préconditions** | Utilisateur connecté avec session active et rôle `ROLE_USER`. |
| **Déclencheur** | Envoi de `POST /api/assets` (`multipart/form-data` avec `file` et `storageMode` ∈ `{TEMPORARY, PERSISTENT}`). |
| **Scénario nominal** | 1. La Gateway valide le JWT et la session active, puis injecte `X-Service-Token`.<br>2. `GatewayTokenFilter` et `JwtOwner` vérifient l'appelant.<br>3. `ImageProcessor.original()` vérifie taille ≤ 10 Mo, MIME (`image/png` ou `image/jpeg`), signature `ImageIO`, mono-frame, dimensions ≤ 4096×4096, pixels ≤ 16 MP, applique l'orientation EXIF 1–8 sur JPEG et ré-encode sans métadonnées.<br>4. `StorageClient.put()` stocke le binaire sous `originals/{owner}/{id}`.<br>5. `AssetRepository.create()` insère la ligne `AVAILABLE` (`expires_at = now + 24h` si `TEMPORARY`, `NULL` sinon) et retourne `201 Created`. |
| **Scénarios d'exception** | - `400 Bad Request` : fichier vide, image corrompue ou EXIF invalide.<br>- `413 Payload Too Large` : > 10 Mo, côté > 4096 ou > 16 MP.<br>- `415 Unsupported Media Type` : format non PNG/JPEG, multi-frame, MIME usurpé ou JPEG avec canal alpha.<br>- Compensation S3 (`storage.delete(key)`) si l'insertion SQL échoue. |
| **Postconditions** | L'image originale assainie est stockée en privé et prête pour des jobs de restauration. |

---

## UC-03 : Soumettre un job de restauration (`Restoration Service` + `Asset Service`)

| Champ | Description |
| :--- | :--- |
| **Identifiant** | `UC-RS-01` |
| **Objectif** | Créer durablement une demande de débruitage (`AUTOMATIC` ou `MANUAL`) sur une image source possédée et émettre la commande asynchrone. |
| **Acteur principal** | Utilisateur (`ROLE_USER`) |
| **Acteurs secondaires** | Asset Service, Restoration Service (`restoration_db`), RabbitMQ |
| **Préconditions** | Au moins une version de modèle est `available = true` dans `model_versions` ; l'image source appartient à l'utilisateur et est `AVAILABLE`. |
| **Déclencheur** | Appel `POST /api/restorations` avec `{ sourceAssetId, mode, modelVersionId? / model? }`. |
| **Scénario nominal** | 1. `RestorationController.submit()` résout la version du modèle (`defaultModel()` en `AUTOMATIC`, `modelById()` ou `model()` en `MANUAL`).<br>2. `AssetClient.source()` vérifie que la source est `ORIGINAL` et possédée.<br>3. `AssetClient.reserve()` crée une réservation `(asset_id, job_id)` dans `asset_db`.<br>4. `JobRepository.create()` insère dans une transaction locale `restoration_jobs` (`PENDING`), `processing_attempts` (`attempt 1`) et `outbox_messages` (`restoration.requested`).<br>5. Retour immédiat `202 Accepted` avec en-tête `Location: /api/restorations/{jobId}`. |
| **Scénarios d'exception** | - `400 Bad Request` : combinaison `mode`/`model`/`modelVersionId` invalide.<br>- `404 Not Found` : image absente ou appartenant à un tiers.<br>- `409 Conflict` : modèle indisponible.<br>- `503 Service Unavailable` : si le commit SQL échoue après réservation, le message inclut `jobId=` pour permettre la réconciliation sans doublon aveugle. |
| **Postconditions** | Le job est persisté et `RestorationMessaging.publish()` publiera la commande sur `medrestore.exchange` toutes les 1 s. |

---

## UC-04 : Exécuter l'inférence asynchrone (`Inference Service`)

| Champ | Description |
| :--- | :--- |
| **Identifiant** | `UC-INF-01` |
| **Objectif** | Exécuter de manière isolée le modèle PyTorch sélectionné et enregistrer l'image restaurée auprès d'Asset. |
| **Acteur principal** | RabbitMQ / Restoration Service (déclencheur système) |
| **Acteurs secondaires** | Inference Worker, Asset Service |
| **Préconditions** | Le worker a vérifié le manifeste JSON et les empreintes SHA-256 des checkpoints (`ModelManifest`). |
| **Déclencheur** | Réception d'une commande `restoration.requested` sur la file quorum `inference.jobs` (`prefetch=1`). |
| **Scénario nominal** | 1. `Worker.on_delivery()` valide l'enveloppe JSON (`schemaVersion=1`, `attemptNumber` ∈ 1..3) et publie immédiatement `inference.started` (confirmé).<br>2. Le thread d'exécution télécharge la source réservée via `GET /internal/assets/{id}/content?jobId=...`.<br>3. `process_image()` lance un processus fils `spawn` qui compose l'alpha sur noir, convertit en niveaux de gris `L`, redimensionne bilinéairement à `image_size`, normalise `[0,1]` et exécute `DnCNN` ou `LightUNet` sur CPU sous deadline de **60 s**.<br>4. Le PNG résultat est enregistré via `POST /internal/assets/results`.<br>5. Le thread I/O Pika publie `inference.succeeded` avec `resultAssetId` et `inferenceDurationMs`, puis acquitte (`basic_ack`). |
| **Scénarios d'exception** | - Payload invalide → `basic_reject(requeue=false)` (DLQ).<br>- Checkpoint absent → `inference.failed` (`CHECKPOINT_NOT_FOUND`, `retryable=False`).<br>- Dépassement 60 s → terminaison du processus fils + `PROCESSING_TIMEOUT` (`retryable=True`).<br>- Erreur HTTP/Asset → `ASSET_TIMEOUT` / `STORAGE_UNAVAILABLE` (`retryable=True`) ou `SOURCE_DELETED` (`retryable=False`). |
| **Postconditions** | L'issue est transmise à `restoration.events` avant tout `basic_ack`. |

---

## UC-05 : Gérer les retries automatiques et la relance manuelle (`Restoration Service`)

| Champ | Description |
| :--- | :--- |
| **Identifiant** | `UC-RS-02` |
| **Objectif** | Garantir jusqu'à 3 tentatives automatiques sur pannes transitoires et permettre la relance manuelle d'un job échoué éligible. |
| **Acteur principal** | Utilisateur (`ROLE_USER` pour relance manuelle) / `RecoveryWorker` & `RestorationMessaging` (automatique) |
| **Préconditions** | Tentative courante en `PENDING` ou `PROCESSING` (auto) ; job `FAILED` avec `failure_reason` transitoire, `source_available=true` et modèle toujours disponible (manuel). |
| **Scénario nominal** | - **Automatique** : Sur `inference.failed` transitoire ou détection `RecoveryWorker` (> 60 s), `JobStateMachine.failLocked()` clôture la tentative et, si `attempt < 3`, crée `attempt + 1` et insère `restoration.requested` dans `outbox_messages` avec `available_at = now + 5s` (tentative 2) ou `+ 15s` (tentative 3). Sinon le job passe `FAILED` et émet `restoration.failed`.<br>- **Manuel** : `POST /api/restorations/{jobId}/retry` crée un **nouveau job** (`retry_of_job_id = jobId`, `attemptCount = 1`) après nouvelle réservation de la source. |
| **Postconditions** | Le job parent reste immuable ; le nouveau job suit un cycle complet indépendant. |

---

## UC-06 : Consulter, comparer et télécharger les images (`Restoration` + `Asset`)

| Champ | Description |
| :--- | :--- |
| **Identifiant** | `UC-AS-02` / `UC-RS-03` |
| **Objectif** | Suivre l'avancement d'un job, comparer l'image originale et le résultat officiel côte à côte et télécharger le PNG restauré. |
| **Acteur principal** | Utilisateur (`ROLE_USER`) |
| **Scénario nominal** | 1. Le frontend interroge `GET /api/restorations/{jobId}` toutes les 2 s jusqu'à `COMPLETED` ou `FAILED`.<br>2. Une fois `COMPLETED`, il récupère l'original et le résultat via `GET /api/assets/{id}/preview` (avec `Authorization: Bearer`).<br>3. Pour un actif `RESTORED`, `AssetController` appelle `OfficialResultAuthorization.require()` vers `restoration-service` (`/internal/restorations/{jobId}/result-authorization`) avant d'ouvrir le flux SeaweedFS.<br>4. Le téléchargement (`GET /api/assets/{id}/download`) renvoie `Content-Disposition: attachment` et `Cache-Control: no-store`. |
| **Scénarios d'exception** | - `404 Not Found` si non propriétaire, supprimé ou résultat non officiel.<br>- `503 Service Unavailable` si Restoration est injoignable lors de la vérification officielle (fail-closed). |

---

## UC-07 : Supprimer une image et expirer les actifs temporaires (`Asset Service`)

| Champ | Description |
| :--- | :--- |
| **Identifiant** | `UC-AS-03` |
| **Objectif** | Permettre la suppression maîtrisée des images et purger automatiquement les fichiers `TEMPORARY` après 24 h sans casser l'historique des jobs. |
| **Acteur principal** | Utilisateur (`ROLE_USER`) / Planificateur `DeletionWorker` |
| **Scénario nominal** | 1. Sur `DELETE /api/assets/{id}`, `AssetRepository.delete()` verrouille la ligne (`FOR UPDATE`), vérifie l'absence de réservation dans `asset_reservations`, marque `DELETING` (`USER_REQUESTED`) et cascade `DELETING` (`SOURCE_DELETED`) sur les résultats dérivés si l'actif est `ORIGINAL` ; retourne `202 Accepted` (ou `204` si déjà `DELETED`).<br>2. Toutes les 5 min, `DeletionWorker.expire()` marque `DELETING` (`RETENTION_EXPIRED`) les originaux temporaires expirés sans réservation.<br>3. Toutes les 30 s, `DeletionWorker.process()` supprime l'objet S3, vérifie `storage.absent(key)`, passe la ligne à `DELETED` et écrit `asset.deleted` ou `asset.expired` dans `outbox_messages`.<br>4. `RestorationMessaging` met à jour `source_available=false` / `result_available=false` sans altérer le statut `COMPLETED`/`FAILED`. |
| **Scénarios d'exception** | `409 Conflict` si une réservation active existe sur l'image. |


**Figure 7.1 — Diagramme de cas d'utilisation UML global du système MedRestore** (`UC-00` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/global/diagrams/svg/UC-00-global.svg`)


**Figure 7.2 — Cas d'utilisation UML — Identity Service (:8081)** (`UC-01` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/identity-service/diagrams/svg/UC-01-identity.svg`)


**Figure 7.3 — Cas d'utilisation UML — Asset Service (:8082)** (`UC-02` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/asset-service/diagrams/svg/UC-02-asset.svg`)


**Figure 7.4 — Cas d'utilisation UML — Restoration Service (:8083)** (`UC-03` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/restoration-service/diagrams/svg/UC-03-restoration.svg`)


**Figure 7.5 — Cas d'utilisation UML — Inference Service Python (:8000)** (`UC-04` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/inference-service/diagrams/svg/UC-04-inference.svg`)


---

# Chapitre 8 — Conception Statique : Diagrammes de Classes UML (T2.6)

Les services Java n'utilisent ni JPA/Hibernate ni module de domaine partagé : chaque diagramme modélise les contrôleurs, services, workers `@Scheduled`, dépôts `JdbcTemplate` et `record`s Java réels vérifiés dans le code source. Le diagramme `CD-04` modélise fidèlement les classes et modules Python de `inference-service`.


**Figure 8.1 — Diagramme de classes UML — Identity Service (`ma.medrestore.identity`)** (`CD-01` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/identity-service/diagrams/svg/CD-01-identity.svg`)


**Figure 8.2 — Diagramme de classes UML — Asset Service (`ma.medrestore.asset`)** (`CD-02` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/asset-service/diagrams/svg/CD-02-asset.svg`)


**Figure 8.3 — Diagramme de classes UML — Restoration Service (`ma.medrestore.restoration`)** (`CD-03` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/restoration-service/diagrams/svg/CD-03-restoration.svg`)


**Figure 8.4 — Diagramme de classes UML — Inference Service (`inference_service` & `medrestore`)** (`CD-04` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/inference-service/diagrams/svg/CD-04-inference.svg`)


---

# Chapitre 9 — Conception Dynamique : Diagrammes de Séquence UML (T2.7)

Ce catalogue documente les six diagrammes de séquence transversaux modélisant les interactions réelles entre l'interface Nginx/JS, `GatewayAccessFilter`, les trois microservices Java, PostgreSQL, RabbitMQ, SeaweedFS S3 et le worker Python PyTorch.

| ID | Scénario | Acteurs / Lifelines | Fragments UML utilisés | Fichier |
| :--- | :--- | :--- | :--- | :--- |
| `SD-01` | Authentification RS256, validation de session, refresh HMAC-CSRF et déconnexion | Client, `GatewayAccessFilter`, `AuthController`, `RefreshTokenService`, `InternalAuthController`, `UserRepository` | `alt` (login / validation / refresh / logout), `opt` (JWT + cookies) | [SD-01-auth-session-refresh-logout.drawio](diagrams/drawio/SD-01-auth-session-refresh-logout.drawio) |
| `SD-02` | Téléversement, validation ImageIO/EXIF 1–8 et stockage compensé SeaweedFS S3 | Client, Gateway, `AssetController`, `ImageProcessor`, `StorageClient`, `AssetRepository` | `alt` (taille/signature invalide, mode TEMPORARY/PERSISTENT, échec S3 ou DB → compensation `storage.delete`) | [SD-02-upload-validation-stockage.drawio](diagrams/drawio/SD-02-upload-validation-stockage.drawio) |
| `SD-03` | Soumission de restauration, outbox transactionnel et inférence asynchrone réussie | Client, Gateway, `RestorationController`, `AssetClient`, `JobRepository`, `RestorationMessaging`, `Worker`, `ResultController`, `JobStateMachine` | `alt` (mode AUTOMATIC/MANUAL), `par` (heartbeat HTTP), `opt` (traceparent) | [SD-03-soumission-inference-succes.drawio](diagrams/drawio/SD-03-soumission-inference-succes.drawio) |
| `SD-04` | Délai d'exécution 60 s (`spawn`), reprises automatiques (5 s / 15 s) et retry manuel | `Worker`, `process_image`, `RecoveryWorker`, `JobStateMachine`, `JobRepository`, Client, `RestorationController` | `loop` (polling `RecoveryWorker` 10 s), `alt` (`attempt < 3 & retryable`, épuisement 3 tentatives, retry manuel `retryOfJobId`) | [SD-04-retry-automatique-et-manuel.drawio](diagrams/drawio/SD-04-retry-automatique-et-manuel.drawio) |
| `SD-05` | Suivi de statut, prévisualisation/téléchargement et autorisation officielle *fail-closed* | Client (`restoration-detail.js`), Gateway, `RestorationController`, `AssetController`, `OfficialResultAuthorization`, `OfficialResultController`, `StorageClient` | `loop` (polling JS 2 s), `alt` (`ORIGINAL` vs `RESTORED`, 200 vs 403/503 fail-closed) | [SD-05-consultation-previsualisation-telechargement.drawio](diagrams/drawio/SD-05-consultation-previsualisation-telechargement.drawio) |
| `SD-06` | Suppression manuelle, expiration temporaire 24 h et propagation de panne actif (`assetGone`) | Client, `AssetController`, `DeletionWorker`, `StorageClient`, `AssetMessaging`, RabbitMQ, `RestorationMessaging`, `JobStateMachine` | `alt` (réservation active → `409 Conflict`, purge `DELETING → DELETED`), `loop` (`@Scheduled` 30 s / 5 min / 1 s) | [SD-06-suppression-expiration-et-pannes.drawio](diagrams/drawio/SD-06-suppression-expiration-et-pannes.drawio) |

## Correspondance exacte avec le code source

- `SD-01` : `AuthController` vérifie explicitement l'en-tête `Origin` (`trustedOrigin`) uniquement sur `/refresh` et `/logout` ; le cookie `refresh_token` (`HttpOnly; Secure; Path=/api/auth`) n'ajoute pas d'attribut `SameSite` explicite dans le code actuel, tandis que la double soumission `XSRF-TOKEN` / `X-XSRF-TOKEN` vérifie un jeton HMAC-SHA256 lié à la session.
- `SD-02` : `ImageProcessor.original()` limite à 10 Mo, re-décode via `ImageIO`, normalise l'orientation EXIF (tags 1 à 8) et ré-encode avant `StorageClient.put()`, avec compensation S3 synchrone si `AssetRepository.create()` lève une exception.
- `SD-03` & `SD-04` : `RestorationController.submit()` préfère `modelVersionId` en mode `MANUAL` (`model` seul reste supporté à titre de repli) ; `JobStateMachine` utilise un verrou pessimiste `SELECT ... FOR UPDATE OF j` pour empêcher toute mise à jour concurrente d'une tentative obsolète (fencing).
- `SD-05` : `AssetController` appelle `OfficialResultAuthorization.require()` avant tout flux `/preview` ou `/download` d'un actif `RESTORED`, échouant en `503` si `Restoration Service` est injoignable.
- `SD-06` : `DeletionWorker` efface l'objet SeaweedFS et confirme son absence (`statObject() == 404`) avant de marquer `DELETED` en base et d'insérer `asset.deleted` ou `asset.expired` dans `outbox_messages`.


**Figure 9.1 — Séquence UML — Authentification, validation session Gateway, refresh CSRF HMAC et logout** (`SD-01` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/global/diagrams/svg/SD-01-auth-session-refresh-logout.svg`)


**Figure 9.2 — Séquence UML — Upload multipart, validation EXIF, stockage S3 et compensation DB** (`SD-02` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/global/diagrams/svg/SD-02-upload-validation-stockage.svg`)


**Figure 9.3 — Séquence UML — Soumission, réservation source, outbox et inférence réussie** (`SD-03` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/global/diagrams/svg/SD-03-soumission-inference-succes.svg`)


**Figure 9.4 — Séquence UML — Timeout 60 s (`spawn`), reprises 5 s / 15 s et retry manuel** (`SD-04` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/global/diagrams/svg/SD-04-retry-automatique-et-manuel.svg`)


**Figure 9.5 — Séquence UML — Polling statut 2 s, autorisation officielle fail-closed et preview/download** (`SD-05` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/global/diagrams/svg/SD-05-consultation-previsualisation-telechargement.svg`)


**Figure 9.6 — Séquence UML — Suppression asynchrone, purge SeaweedFS, expiration 24 h et `assetGone`** (`SD-06` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/global/diagrams/svg/SD-06-suppression-expiration-et-pannes.svg`)


---

# Chapitre 10 — Modèles de Données (ERD PostgreSQL 17) (T2.8)

## 1. Architecture de persistance vérifiée

L'application repose sur **3 bases logiques PostgreSQL 17.12** dans un unique conteneur (`postgres`), totalisant **12 tables métiers/outbox** et **82 colonnes** (hors tables techniques `flyway_schema_history`). Le service d'inférence Python (`inference-service`) est **stateless** et ne possède aucune base de données.

| Base logique | Propriétaire SQL | Service propriétaire | Tables | Migrations Flyway |
| :--- | :--- | :--- | :---: | :--- |
| `identity_db` | `identity_user` | `identity-service` | 5 | `V1__identity_mvp_schema.sql` |
| `asset_db` | `asset_user` | `asset-service` | 3 | `V1` à `V4` |
| `restoration_db` | `restoration_user` | `restoration-service` | 4 | `V1`, `V2` |
| *Aucune* | *N/A* | `inference-service` | 0 | *N/A (système de fichiers `:ro`)* |

---

## 2. Base `identity_db` (`identity-service`)

### Table `users`
| Colonne | Type SQL | Contraintes / Défaut | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PK`, `DEFAULT gen_random_uuid()` | Identifiant unique utilisateur |
| `email` | `VARCHAR(254)` | `NOT NULL`, `UNIQUE`, non-vide (`btrim`) | Adresse email normalisée en minuscules |
| `full_name` | `VARCHAR(150)` | `NOT NULL`, non-vide (`btrim`) | Nom complet affiché |
| `password_hash` | `TEXT` | `NOT NULL`, non-vide | Empreinte Argon2id |
| `status` | `VARCHAR(16)` | `NOT NULL`, `DEFAULT 'ACTIVE'`, `IN ('ACTIVE','SUSPENDED')` | Statut du compte |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | Date de création UTC |

### Table `roles`
| Colonne | Type SQL | Contraintes / Défaut | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PK`, `DEFAULT gen_random_uuid()` | Identifiant unique du rôle |
| `name` | `VARCHAR(32)` | `NOT NULL`, `UNIQUE`, `IN ('ROLE_USER','ROLE_ADMIN')` | Nom canonique du rôle (pré-peuplé en V1) |

### Table `user_roles` (association N:M)
| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `user_id` | `UUID` | `PK`, `FK → users(id)` | Référence utilisateur |
| `role_id` | `UUID` | `PK`, `FK → roles(id)` | Référence rôle |

### Table `sessions`
| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PK`, `DEFAULT gen_random_uuid()` | Identifiant de session (`sid` dans JWT) |
| `user_id` | `UUID` | `NOT NULL`, `FK → users(id)` | Propriétaire de la session |
| `expires_at` | `TIMESTAMPTZ` | `NOT NULL` | Échéance absolue (7 jours) |
| `revoked_at` | `TIMESTAMPTZ` | `NULL` | Horodatage de révocation (logout) |
- **Index** : `sessions_user_idx (user_id)`, `sessions_active_idx (user_id, revoked_at, expires_at)`.

### Table `refresh_tokens`
| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PK`, `DEFAULT gen_random_uuid()` | Identifiant interne |
| `session_id` | `UUID` | `NOT NULL`, `UNIQUE`, `FK → sessions(id)` | Session associée (relation 1:1) |
| `token_hash` | `TEXT` | `NOT NULL`, `UNIQUE`, non-vide | Empreinte SHA-256 du refresh token |
| `expires_at` | `TIMESTAMPTZ` | `NOT NULL` | Expiration du jeton |

---

## 3. Base `asset_db` (`asset-service`)

> [!NOTE]
> Dans le code réel (`V1__asset_mvp_schema.sql`), la table se nomme **`assets`** (et non `image_assets` comme dans les anciens documents de conception).

### Table `assets`
| Colonne | Type SQL | Contraintes / Défaut | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PK`, `DEFAULT gen_random_uuid()` | Identifiant unique de l'actif |
| `owner_id` | `UUID` | `NOT NULL` *(UUID externe Identity)* | Propriétaire |
| `asset_type` | `VARCHAR(16)` | `NOT NULL`, `DEFAULT 'ORIGINAL'`, `IN ('ORIGINAL','RESTORED')` | Nature de l'image |
| `storage_mode` | `VARCHAR(16)` | `NOT NULL`, `IN ('TEMPORARY','PERSISTENT')` | Mode de rétention |
| `content_type` | `VARCHAR(32)` | `NOT NULL`, `IN ('image/png','image/jpeg')` | Type MIME réel (`image/png` obligatoire si `RESTORED`) |
| `byte_size` | `BIGINT` | `NOT NULL`, `BETWEEN 1 AND 10000000` | Taille assainie en octets |
| `width` | `INTEGER` | `NOT NULL`, `BETWEEN 1 AND 4096` | Largeur en pixels (`width * height <= 16000000`) |
| `height` | `INTEGER` | `NOT NULL`, `BETWEEN 1 AND 4096` | Hauteur en pixels |
| `storage_key` | `TEXT` | `NOT NULL`, `UNIQUE` | Clé objet S3 immuable dans SeaweedFS |
| `status` | `VARCHAR(16)` | `NOT NULL`, `DEFAULT 'AVAILABLE'`, `IN ('AVAILABLE','DELETING','DELETED')` | État du cycle de vie |
| `source_asset_id` | `UUID` | `NULL`, `FK → assets(id)` | Image source si `RESTORED` (`<> id`) |
| `job_id` | `UUID` | `NULL` *(UUID externe Restoration)* | Job producteur si `RESTORED` |
| `attempt_number` | `INTEGER` | `NULL`, `BETWEEN 1 AND 3` si `RESTORED` | Numéro de tentative (ajouté en `V2`) |
| `deletion_reason` | `VARCHAR(32)` | `NULL` si `AVAILABLE`, sinon `IN ('USER_REQUESTED','SOURCE_DELETED','RETENTION_EXPIRED')` | Motif de suppression (ajouté en `V3`) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | Date de création UTC |
| `expires_at` | `TIMESTAMPTZ` | `NULL` si `PERSISTENT`, `NOT NULL` si `TEMPORARY` | Échéance d'expiration |
- **Contraintes & Index clés** : `assets_shape_check` (modifié en `V4` pour autoriser toute dimension modèle sur `RESTORED`), `assets_owner_idx (owner_id, created_at DESC, id DESC)`, `assets_expiry_idx (status, expires_at)`, `assets_result_attempt_unique (job_id, attempt_number) WHERE asset_type = 'RESTORED'`.

### Table `asset_reservations`
| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `asset_id` | `UUID` | `PK (composite)`, `FK → assets(id)` | Image originale réservée |
| `job_id` | `UUID` | `PK (composite)` *(UUID externe Restoration)* | Job détenteur du verrou logique |
| `owner_id` | `UUID` | `NOT NULL` | Propriétaire vérifié |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | Date de réservation |

### Table `outbox_messages` (`asset_db`)
| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `event_id` | `UUID` | `PK` | Identifiant d'événement |
| `routing_key` | `VARCHAR(64)` | `NOT NULL`, `IN ('asset.deleted','asset.expired')` | Clé RabbitMQ |
| `payload` | `JSONB` | `NOT NULL`, `jsonb_typeof(payload) = 'object'` | Enveloppe JSON complète |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | Horodatage d'écriture |
| `published_at` | `TIMESTAMPTZ` | `NULL`, `>= created_at` | Horodatage après confirmation broker |
- **Index** : `outbox_pending_idx (created_at, event_id) WHERE published_at IS NULL`.

---

## 4. Base `restoration_db` (`restoration-service`)

### Table `model_versions`
| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PK` | Identifiant du modèle enregistré |
| `model_name` | `VARCHAR(32)` | `NOT NULL`, `IN ('DNCNN','LIGHT_UNET')` | Famille d'architecture |
| `version` | `VARCHAR(128)` | `NOT NULL`, non-vide | Version exacte appairée au manifeste worker |
| `available` | `BOOLEAN` | `NOT NULL`, `DEFAULT FALSE` | Sélectionnable par l'API |
| `default_model` | `BOOLEAN` | `NOT NULL`, `DEFAULT FALSE` | Modèle par défaut (`AUTOMATIC`, `NOT default_model OR available`) |
- **Contrainte** : `UNIQUE (model_name, version)`, index unique partiel `model_default_unique (default_model) WHERE default_model`. *(Note `V2` : suppression de `model_available_name_unique` pour autoriser plusieurs versions disponibles par famille.)*

### Table `restoration_jobs`
| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PK` | Identifiant du job |
| `user_id` | `UUID` | `NOT NULL` *(externe Identity)* | Propriétaire |
| `source_asset_id` | `UUID` | `NOT NULL` *(externe Asset)* | Image source originale |
| `result_asset_id` | `UUID` | `NULL` *(externe Asset)* | Résultat officiel si `COMPLETED` |
| `model_version_id` | `UUID` | `NOT NULL`, `FK → model_versions(id)` | Version de modèle figée |
| `source_storage_mode` | `VARCHAR(16)` | `NOT NULL`, `IN ('TEMPORARY','PERSISTENT')` | Mode de stockage de la source |
| `mode` | `VARCHAR(16)` | `NOT NULL`, `IN ('AUTOMATIC','MANUAL')` | Mode de sélection |
| `status` | `VARCHAR(16)` | `NOT NULL`, `IN ('PENDING','PROCESSING','COMPLETED','FAILED')` | État du job |
| `attempt_count` | `INTEGER` | `NOT NULL`, `BETWEEN 1 AND 3` | Numéro de tentative active/finale |
| `source_available` | `BOOLEAN` | `NOT NULL`, `DEFAULT TRUE` | Drapeau consultatif de disponibilité source |
| `result_available` | `BOOLEAN` | `NOT NULL`, `DEFAULT FALSE` | Drapeau consultatif de disponibilité résultat |
| `inference_duration_ms` | `BIGINT` | `NULL`, `>= 0` | Durée d'inférence mesurée (ms) |
| `failure_reason` | `VARCHAR(64)` | `NULL` | Code d'erreur terminal si `FAILED` |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | Date de création |
| `completed_at` | `TIMESTAMPTZ` | `NULL`, `>= created_at` | Date terminale |
| `retry_of_job_id` | `UUID` | `NULL`, `FK → restoration_jobs(id)`, `<> id` | Référence au job parent si retry manuel |
- **Contrainte & Index** : `job_state_shape` garantit la cohérence stricte entre `status` et la nullabilité des colonnes ; `jobs_user_history_idx (user_id, created_at DESC, id DESC)`, `jobs_source_idx (source_asset_id)`.

### Table `processing_attempts`
| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PK` | Identifiant de tentative |
| `job_id` | `UUID` | `NOT NULL`, `FK → restoration_jobs(id)` | Job parent |
| `attempt_number` | `INTEGER` | `NOT NULL`, `BETWEEN 1 AND 3` | Rang (1, 2 ou 3) |
| `status` | `VARCHAR(16)` | `NOT NULL`, `IN ('PENDING','PROCESSING','SUCCEEDED','FAILED')` | État de la tentative |
| `eligible_at` | `TIMESTAMPTZ` | `NOT NULL` | Date d'éligibilité (immédiate ou +5s/+15s) |
| `started_at` | `TIMESTAMPTZ` | `NULL`, `>= eligible_at` | Début effectif du traitement |
| `finished_at` | `TIMESTAMPTZ` | `NULL`, `>= started_at` | Fin de tentative |
| `error_code` | `VARCHAR(64)` | `NULL` | Code erreur si `FAILED` |
| `retryable` | `BOOLEAN` | `NULL` | Caractère transitoire si `FAILED` |
- **Index** : `attempt_number_unique (job_id, attempt_number)`, `attempt_current_unique (job_id) WHERE status IN ('PENDING','PROCESSING')`.

### Table `outbox_messages` (`restoration_db`)
Identique à celle d'`asset_db`, avec `routing_key IN ('restoration.requested','restoration.completed','restoration.failed')`, une colonne supplémentaire `available_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP` (utilisée pour le backoff 5 s / 15 s) et l'index `restoration_outbox_pending_idx (available_at, event_id) WHERE published_at IS NULL`.

Diagramme associé : [DB-01-identity.drawio](diagrams/drawio/DB-01-identity.drawio) · [PNG](diagrams/png/DB-01-identity.png) · [SVG](diagrams/svg/DB-01-identity.svg).
Source vérifiée : `services/identity-service/src/main/resources/db/migration/V1__identity_mvp_schema.sql`.

## Tables et contraintes vérifiées

1. **`users`** :
   - `id` (`UUID`, `PK`)
   - `email` (`VARCHAR(254)`, `NOT NULL`, `UNIQUE`, `CHECK (email = lower(btrim(email)) AND btrim(email) <> '')`)
   - `full_name` (`VARCHAR(150)`, `NOT NULL`, `CHECK (btrim(full_name) <> '')`)
   - `password_hash` (`TEXT`, `NOT NULL`) — hachage Argon2id
   - `status` (`VARCHAR(16)`, `NOT NULL`, `CHECK (status IN ('ACTIVE','DISABLED'))`)
   - `created_at` (`TIMESTAMPTZ`, `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP`)
2. **`roles`** :
   - `id` (`UUID`, `PK`), `name` (`VARCHAR(32)`, `NOT NULL`, `UNIQUE`, `CHECK (name IN ('ROLE_USER','ROLE_ADMIN'))`)
   - Données initiales insérées par migration : `ROLE_USER` et `ROLE_ADMIN` (`ON CONFLICT DO NOTHING`).
3. **`user_roles`** :
   - Clé primaire composite `(user_id, role_id)` (`FK → users(id)`, `FK → roles(id)`).
4. **`sessions`** :
   - `id` (`UUID`, `PK`), `user_id` (`UUID`, `NOT NULL`, `FK → users(id)`), `expires_at` (`TIMESTAMPTZ`, `NOT NULL`), `revoked_at` (`TIMESTAMPTZ`), `created_at` (`TIMESTAMPTZ`, `NOT NULL`)
   - Contrainte d'ordre temporel et index partiel `sessions_active_user_idx (user_id, id) WHERE revoked_at IS NULL`.
5. **`refresh_tokens`** :
   - `id` (`UUID`, `PK`), `session_id` (`UUID`, `NOT NULL`, `UNIQUE`, `FK → sessions(id)`), `token_hash` (`TEXT`, `NOT NULL`, `UNIQUE`), `expires_at` (`TIMESTAMPTZ`, `NOT NULL`), `created_at` (`TIMESTAMPTZ`, `NOT NULL`).
   - Relation **1–1** avec `sessions` garantissant qu'un seul jeton de rafraîchissement actif existe par session (rotation par `DELETE`/`INSERT` ou `UPDATE` atomique).

Diagramme associé : [DB-02-asset.drawio](diagrams/drawio/DB-02-asset.drawio) · [PNG](diagrams/png/DB-02-asset.png) · [SVG](diagrams/svg/DB-02-asset.svg).
Sources vérifiées : `services/asset-service/src/main/resources/db/migration/V1` à `V4`.

## Tables et évolution des migrations

1. **`assets`** *(table nommée `assets`, et non `image_assets`)* :
   - `id` (`UUID`, `PK`), `owner_id` (`UUID`, `NOT NULL`), `asset_type` (`ORIGINAL | RESTORED`), `storage_mode` (`TEMPORARY | PERSISTENT`), `content_type` (`image/png | image/jpeg`), `byte_size` (`BIGINT`, `1..10485760`), `width` (`INTEGER > 0`), `height` (`INTEGER > 0`), `storage_key` (`TEXT`, `UNIQUE`), `status` (`AVAILABLE | DELETING | DELETED`).
   - Filiation résultat : `source_asset_id` (`UUID` auto-référençant `assets(id)`), `job_id` (`UUID`), `attempt_number` (`INTEGER 1..3`), `deletion_reason` (`USER_DELETED | EXPIRED`), `created_at`, `expires_at`.
   - Migrations vérifiées :
     - `V1__asset_mvp_schema.sql` : structure initiale (`ORIGINAL` / `RESTORED`, contrainte d'unicité partielle `(job_id, attempt_number)`).
     - `V2` / `V3` : ajustements contraintes d'intégrité et indexation des actifs temporaires.
     - `V4` : suppression de la contrainte fixe `64×64` sur les résultats `RESTORED`, autorisant toute résolution paire/valide émise par les checkpoints (`image_size` dynamique du manifeste).
2. **`asset_reservations`** :
   - Clé primaire composite `(asset_id, job_id)` (`FK → assets(id)`), `owner_id` (`UUID`, `NOT NULL`), `created_at` (`TIMESTAMPTZ`).
   - Empêche la suppression ou l'expiration d'une image `ORIGINAL` tant qu'au moins un job est actif.
3. **`outbox_messages`** :
   - `event_id` (`UUID`, `PK`), `routing_key` (`asset.deleted | asset.expired`), `payload` (`JSONB`), `created_at`, `available_at`, `published_at`.
   - Index partiel `asset_outbox_pending_idx` sur `(available_at, event_id) WHERE published_at IS NULL`.

Diagramme associé : [DB-03-restoration.drawio](diagrams/drawio/DB-03-restoration.drawio) · [PNG](diagrams/png/DB-03-restoration.png) · [SVG](diagrams/svg/DB-03-restoration.svg).
Sources vérifiées : `services/restoration-service/src/main/resources/db/migration/V1__restoration_mvp_schema.sql` et `V2__multiple_available_models.sql`.

## Tables et contraintes vérifiées

1. **`model_versions`** :
   - `id` (`UUID`, `PK`), `model_name` (`DNCNN | LIGHT_UNET`), `version` (`VARCHAR(128)`), `available` (`BOOLEAN`), `default_model` (`BOOLEAN`).
   - Contraintes : `UNIQUE (model_name, version)`, `CHECK (NOT default_model OR available)`, index unique partiel `model_default_unique` garantissant un seul modèle par défaut.
   - Évolution **`V2__multiple_available_models.sql`** : suppression de l'index `model_available_name_unique` afin d'autoriser plusieurs versions disponibles simultanément pour une même famille (`DNCNN` ou `LIGHT_UNET`).
2. **`restoration_jobs`** :
   - `id` (`UUID`, `PK`), `user_id` (`UUID`), `source_asset_id` (`UUID`), `result_asset_id` (`UUID`), `model_version_id` (`FK → model_versions(id)`), `source_storage_mode` (`TEMPORARY | PERSISTENT`), `mode` (`AUTOMATIC | MANUAL`), `status` (`PENDING | PROCESSING | COMPLETED | FAILED`), `attempt_count` (`1..3`), `source_available`, `result_available`, `inference_duration_ms`, `failure_reason`, `created_at`, `completed_at`, `retry_of_job_id` (auto-référence).
   - Contrainte structurelle `job_state_shape` imposant la cohérence exacte entre `status` et les champs optionnels (`result_asset_id`, `inference_duration_ms`, `failure_reason`, `completed_at`).
3. **`processing_attempts`** :
   - `id` (`UUID`, `PK`), `job_id` (`FK → restoration_jobs(id)`), `attempt_number` (`1..3`, `UNIQUE(job_id, attempt_number)`), `status` (`PENDING | PROCESSING | SUCCEEDED | FAILED`), `eligible_at`, `started_at`, `finished_at`, `error_code`, `retryable`.
   - Index unique partiel `attempt_current_unique (job_id) WHERE status IN ('PENDING','PROCESSING')` assurant qu'une seule tentative active existe par job.
4. **`outbox_messages`** :
   - `event_id` (`UUID`, `PK`), `routing_key` (`restoration.requested | restoration.completed | restoration.failed`), `payload` (`JSONB`), `created_at`, `available_at` (support du backoff différé +5 s / +15 s), `published_at`.

## Statut : Non applicable pour base de données relationnelle (justifié techniquement)

`inference-service` est un **composant *stateless*** sans PostgreSQL, SQLite ni moteur de persistance propre :
- Il ne figure pas dans `infrastructure/postgres/init/10-create-databases.sh` (`identity_db`, `asset_db`, `restoration_db` uniquement).
- Tout état durable de job ou d'actif réside respectivement dans `restoration_db` et `asset_db` / SeaweedFS S3.

### Artefacts de configuration statiques lus (en lecture seule)

- **`manifest.json`** (`ModelManifest`) : liste JSON vérifiée au démarrage contenant exactement `{ model, version, checkpoint, sha256 }` pour au moins `DNCNN` et `LIGHT_UNET`. Chaque fichier `.pt` est validé par empreinte SHA-256 puis chargé via `torch.load(..., map_location='cpu', weights_only=True)` en contrôlant `model_name`, `state_dict` et `image_size` (`4..4096`, multiple de `4`).
- **Volume `/models`** (monté en lecture seule dans `compose.yaml`) : contient les checkpoints PyTorch (`best_model.pt`) et optionnellement les fichiers `config.yaml` consultés par `Catalog`.


**Figure 10.1 — Modèle physique de données (ERD) — `identity_db` (5 tables)** (`DB-01` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/identity-service/diagrams/svg/DB-01-identity.svg`)


**Figure 10.2 — Modèle physique de données (ERD) — `asset_db` (3 tables, migrations V1–V4)** (`DB-02` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/asset-service/diagrams/svg/DB-02-asset.svg`)


**Figure 10.3 — Modèle physique de données (ERD) — `restoration_db` (4 tables, migrations V1–V2)** (`DB-03` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/restoration-service/diagrams/svg/DB-03-restoration.svg`)


---

# Chapitre 11 — Contrats d'Interfaces REST (OpenAPI 3.1) et Événements (AsyncAPI 3.0) (T2.9–T2.10)

Ce répertoire rassemble les spécifications formelles reconstruites **strictement depuis le code source vérifié** de MedRestore :

## OpenAPI 3.1 (Interfaces HTTP / REST)

| Microservice | Fichier | Contrôleurs couverts |
| :--- | :--- | :--- |
| Identity Service (`:8081`) | [identity-service.yaml](openapi/identity-service.yaml) | `AuthController`, `ProfileController`, `InternalAuthController` |
| Asset Service (`:8082`) | [asset-service.yaml](openapi/asset-service.yaml) | `AssetController`, `InternalAssetController`, `ResultController` |
| Restoration Service (`:8083`) | [restoration-service.yaml](openapi/restoration-service.yaml) | `ModelController`, `RestorationController`, `OfficialResultController` |
| Inference Service (`:8000`) | [inference-service.yaml](openapi/inference-service.yaml) | `worker.py` (`/health`) + `main.py` (`/health/live`, `/health/ready`, `/models`, `/restore`) |

## AsyncAPI 3.0 (Événements RabbitMQ 4.3.8)

| Domaine | Fichier | Canaux / Queues / Messages |
| :--- | :--- | :--- |
| MedRestore Async Events | [medrestore-events.yaml](asyncapi/medrestore-events.yaml) | `medrestore.exchange` (topic), `inference.jobs`, `restoration.events`, `asset.events`, `medrestore.dlq` — 8 types de messages (`restoration.*`, `inference.*`, `asset.*`) |

## Écarts documentés par rapport aux anciens contrats historiques (`docs/contracts/`)

1. **Conservation du préfixe `/api` au Gateway** : `PublicRoutes` ne retire pas `/api` (aucun `StripPrefix`).
2. **Corps vide sur suppression d'actif** : `DELETE /api/assets/{id}` retourne `202` ou `204` avec un corps vide (`Void`).
3. **Sélection explicite par `modelVersionId`** : `POST /api/restorations` accepte `modelVersionId` (privilégié en mode `MANUAL`) ou `model`.
4. **Format réel `ProblemDetails`** : `{ type, title, status, detail, instance, code, errors }` sans champ `traceId`.
5. **Routes `/api/admin/**`** : autorisées dans `GatewayAccessFilter` (`ROLE_ADMIN`), absentes de `identity-service` (non implémentées).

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

## Statut : Non applicable (justifié techniquement)

`identity-service` **ne produit ni ne consomme aucun événement asynchrone RabbitMQ** :
- Aucun client AMQP (`amqp-client`, `spring-boot-starter-amqp`) n'est déclaré dans `services/identity-service/pom.xml`.
- Aucune table `outbox_messages` ni worker planifié `@Scheduled` n'existe dans `identity_db` (`V1__identity_mvp_schema.sql`).
- Toutes ses interactions sont purement synchrones via HTTP/REST (`AuthController`, `ProfileController`, `InternalAuthController`) et JDBC vers `identity_db`.

Cette séparation garantit la simplicité de la chaîne d'authentification et isole la base `identity_db` des cycles de messagerie image/restauration.

Contrat OpenAPI machine-readable associé : [contracts/openapi/asset-service.yaml](../../contracts/openapi/asset-service.yaml).

## 1. Endpoints publics utilisateur (via API Gateway)

| Méthode | Chemin | Contrôleur | Auth / Contrôles | Codes HTTP | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/assets` | `AssetController.upload` | `GatewayTokenFilter` + `JwtOwner` | `201`, `400`, `401`, `403`, `413`, `415` | Upload multipart `file` (max 10 Mo, PNG/JPEG) + `storageMode` (`TEMPORARY` +24h ou `PERSISTENT`), nettoyage EXIF 1–8, stockage S3 + insertion DB (compensation S3 si erreur DB). |
| `GET` | `/api/assets` | `AssetController.list` | `GatewayTokenFilter` + `JwtOwner` | `200`, `400`, `401`, `403` | Liste paginée (`page >= 0`, `1 <= size <= 100`) des actifs `AVAILABLE` appartenant à l'utilisateur. |
| `GET` | `/api/assets/{id}` | `AssetController.get` | `GatewayTokenFilter` + `JwtOwner` | `200`, `401`, `403`, `404` | Métadonnées d'un actif (`Cache-Control: no-store`). Si `RESTORED`, vérifie d'abord `OfficialResultAuthorization.require()`. |
| `GET` | `/api/assets/{id}/preview` | `AssetController.preview` | `GatewayTokenFilter` + `JwtOwner` | `200`, `401`, `403`, `404`, `503` | Flux binaire `inline` (`Cache-Control: no-store`) depuis SeaweedFS. Autorisation officielle *fail-closed* exigée pour `RESTORED`. |
| `GET` | `/api/assets/{id}/download` | `AssetController.download` | `GatewayTokenFilter` + `JwtOwner` | `200`, `401`, `403`, `404`, `503` | Flux binaire `attachment; filename=asset-{id}.{png|jpg}` (`Cache-Control: no-store`). Même garde *fail-closed* pour `RESTORED`. |
| `DELETE` | `/api/assets/{id}` | `AssetController.delete` | `GatewayTokenFilter` + `JwtOwner` | `202`, `204`, `401`, `403`, `404`, `409`, `503` | **Corps de réponse vide (`ResponseEntity<Void>`)** : `204` si déjà purgé, `202` si marqué `DELETING`, `409` si réservation active, `403`/`404` sinon. |

## 2. Endpoints internes inter-services (`X-Service-Token`)

| Méthode | Chemin | Contrôleur | Jeton requis | Codes HTTP | Usage |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `GET` | `/internal/assets/{id}` | `InternalAssetController.source` | `RESTORATION_SERVICE_TOKEN` | `200`, `401`, `404` | Vérifie existence/propriété (`ownerId`) d'un actif source `AVAILABLE`. |
| `POST` | `/internal/assets/{id}/reservations` | `InternalAssetController.reserve` | `RESTORATION_SERVICE_TOKEN` | `200`, `201`, `401`, `409` | Crée ou retourne une réservation `(asset_id, job_id)` de manière idempotente. |
| `DELETE` | `/internal/assets/{id}/reservations/{jobId}` | `InternalAssetController.release` | `RESTORATION_SERVICE_TOKEN` | `204`, `401` | Libère une réservation (compensation). |
| `GET` | `/internal/assets/{id}/content` | `InternalAssetController.content` | `INFERENCE_SERVICE_TOKEN` | `200`, `401`, `404`, `409` | Stream l'image source uniquement s'il existe une réservation active `(id, jobId)`. |
| `POST` | `/internal/assets/results` | `ResultController.result` | `INFERENCE_SERVICE_TOKEN` | `200`, `201`, `400`, `401`, `409`, `413` | Valide le PNG grayscale (`ImageProcessor.result()`), vérifie réservation, écrit `results/{jobId}/{attempt}-{resultId}.png` en S3 et insère en `assets`. |

> **Note de divergence documentaire** : contrairement aux anciens documents de spécification, `DELETE /api/assets/{id}` retourne un corps HTTP **vide** (`Void`) et ne renvoie pas d'objet JSON `DeletionResponse`.

Contrat AsyncAPI associé : [contracts/asyncapi/medrestore-events.yaml](../../contracts/asyncapi/medrestore-events.yaml).

## 1. Événements publiés (`outbox_messages` → `AssetMessaging.publish()`)

Exécuté toutes les **5 s** (`@Scheduled(fixedDelay = 5000)`), publie vers l'exchange topic `medrestore.exchange` avec `mandatory = true` et confirmation éditeur (`waitForConfirmsOrDie`), puis marque `published_at`.

| Routing key | Déclencheur | Consommateur | Payload (`schemaVersion = 1`) | Effet côté consommateur |
| :--- | :--- | :--- | :--- | :--- |
| `asset.deleted` | `DeletionWorker.process()` après confirmation `storage.absent(key)` | `restoration.events` (`RestorationMessaging`) | `{ "assetId": UUID }` | `JobStateMachine.assetGone(assetId)` : passe `source_available=false` ou `result_available=false`. |
| `asset.expired` | `DeletionWorker.process()` sur actif marqué `EXPIRED` par `expireBatch()` | `restoration.events` (`RestorationMessaging`) | `{ "assetId": UUID }` | Idem : reflète l'indisponibilité dans l'historique des jobs. |

## 2. Événements consommés (`AssetMessaging.consumeTerminal()`)

Sondage RabbitMQ par `basicGet("asset.events", false)` toutes les **5 s** :

| Routing key consommée | File | Action Transactionnelle (`AssetRepository.terminal`) | Gestion d'erreurs / DLQ |
| :--- | :--- | :--- | :--- |
| `restoration.completed` | `asset.events` | Supprime la réservation `(sourceAssetId, jobId)` et recalcule `expires_at = terminalAt + 24h` sur l'actif source si `TEMPORARY` et qu'aucune autre réservation n'est active. | `basicAck` après commit JDBC ; en cas d'exception, `basicReject(..., requeue = true)` jusqu'à `x-delivery-limit: 2` puis DLX `medrestore.dlx` → `medrestore.dlq`. |
| `restoration.failed` | `asset.events` | Même libération de réservation et rafraîchissement d'expiration `+24h`. | Idem. |

Contrat OpenAPI machine-readable associé : [contracts/openapi/restoration-service.yaml](../../contracts/openapi/restoration-service.yaml).

## 1. Endpoints publics utilisateur (via API Gateway)

| Méthode | Chemin | Contrôleur | Auth | Codes HTTP | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/models` | `ModelController.list` | `GatewayTokenFilter` + `JwtOwner` | `200`, `401`, `403` | Retourne la liste des versions disponibles (`available = true`) de `model_versions` avec identifiant, famille, version et drapeau `defaultModel`. |
| `POST` | `/api/restorations` | `RestorationController.submit` | `GatewayTokenFilter` + `JwtOwner` | `202`, `400`, `401`, `404`, `409`, `503` | Accepte `{ sourceAssetId, mode, model?, modelVersionId? }`. En `MANUAL`, privilégie `modelVersionId` (ou `model` si `modelVersionId` est null) ; en `AUTOMATIC`, sélectionne `defaultModel()`. Réserve la source puis crée job + attempt 1 + outbox. En-tête `Location: /api/restorations/{jobId}`. |
| `GET` | `/api/restorations` | `RestorationController.list` | `GatewayTokenFilter` + `JwtOwner` | `200`, `400`, `401` | Liste paginée (`page >= 0`, `1 <= size <= 100`) des jobs de l'utilisateur triés par `created_at DESC`. |
| `GET` | `/api/restorations/{jobId}` | `RestorationController.get` | `GatewayTokenFilter` + `JwtOwner` | `200`, `401`, `404` | Détail complet d'un job (`status`, `attemptCount`, `sourceAvailable`, `resultAvailable`, `inferenceDurationMs`, `failureReason`, `retryOfJobId`, tentatives). `Cache-Control: no-store`. |
| `POST` | `/api/restorations/{jobId}/retry` | `RestorationController.retry` | `GatewayTokenFilter` + `JwtOwner` | `202`, `401`, `404`, `409`, `503` | Crée un nouveau job (`retryOfJobId = jobId`) si le job source est `FAILED`, disponible (`sourceAvailable`) et avec le même modèle. |

## 2. Endpoint interne inter-services (`X-Service-Token`)

| Méthode | Chemin | Contrôleur | Jeton requis | Codes HTTP | Usage |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `GET` | `/internal/restorations/{jobId}/result-authorization` | `OfficialResultController.authorize` | `ASSET_SERVICE_TOKEN` | `200`, `401`, `403`, `404` | Vérifie qu'un actif résultat (`resultId` query param) appartient bien au `jobId` et à l'`ownerId` demandés pour un job `COMPLETED` officiel. Utilisé en mode *fail-closed* par `AssetController`. |

Contrat AsyncAPI associé : [contracts/asyncapi/medrestore-events.yaml](../../contracts/asyncapi/medrestore-events.yaml).

## 1. Commandes et événements publiés (`outbox_messages` → `RestorationMessaging.publish()`)

Sondage SQL toutes les **1 s** sur `outbox_messages` avec condition **`available_at <= CURRENT_TIMESTAMP`**, permettant d'implémenter nativement le délai de backoff (+5 s pour tentative 2, +15 s pour tentative 3) sans temporisation dans RabbitMQ :

| Routing key | Destinataire (Queue) | Contenu du `payload` | Signification |
| :--- | :--- | :--- | :--- |
| `restoration.requested` | `inference.jobs` | `{ jobId, sourceAssetId, model, modelVersion, attemptNumber }` | Commande d'inférence vers le worker Python. |
| `restoration.completed` | `asset.events` | `{ jobId, sourceAssetId, resultAssetId, attemptNumber }` | Clôture réussie ; libère la réservation et déclenche TTL 24 h si source temporaire. |
| `restoration.failed` | `asset.events` | `{ jobId, sourceAssetId, attemptNumber, failureReason }` | Clôture terminale en échec ; libère la réservation. |

## 2. Événements consommés (`RestorationMessaging.consume()`)

Consommation par `basicGet("restoration.events", false)` toutes les **1 s**, acheminée vers `JobStateMachine` sous verrou pessimiste SQL (`SELECT ... FOR UPDATE OF j`) :

| Routing key | Source | Méthode `JobStateMachine` | Règle d'idempotence / fencing |
| :--- | :--- | :--- | :--- |
| `inference.started` | Worker Python | `started(jobId, attemptNumber)` | Ignoré silencieusement si `attemptNumber != current` ou statut déjà avancé (`PENDING → PROCESSING`). |
| `inference.succeeded` | Worker Python | `succeeded(jobId, attemptNumber, resultId, durationMs)` | Clôture le job (`COMPLETED`) si la tentative courante correspond ; insère `restoration.completed`. |
| `inference.failed` | Worker Python | `failed(jobId, attemptNumber, errorCode, retryable)` | Si `retryable && attempt < 3` → crée tentative `attempt + 1` (`eligible_at + 5s / +15s`). Sinon → `FAILED` + `restoration.failed`. |
| `asset.deleted` / `asset.expired` | Asset Service | `assetGone(assetId)` | Met à jour `source_available = false` ou `result_available = false` sur les jobs liés. |

Contrat OpenAPI machine-readable associé : [contracts/openapi/inference-service.yaml](../../contracts/openapi/inference-service.yaml).

`inference-service` fonctionne selon deux points d'entrée distincts :

## 1. Worker AMQP actif en production Compose (`inference_service/app/worker.py`)

| Méthode | Chemin | Port | Codes HTTP | Rôle |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/health` | `:8000` | `200`, `503`, `404` | Sonde HTTP légère (`serve_health` sur `ThreadingHTTPServer`) retournant `{"status": "UP"|"DOWN", "workerReady": bool}` utilisée par Docker `healthcheck`. |

Aucune route métier `/api/**` n'est exposée en mode worker actif : les échanges de fichiers avec `asset-service` sont initiés en **client** via `AssetClient` (`httpx.Client` avec `X-Service-Token`).

## 2. API Standalone FastAPI optionnelle (`inference_service/app/main.py`)

Non démarrée par `compose.yaml`, présente pour exécution isolée/expérimentale :

| Méthode | Chemin | Paramètres | Codes HTTP | Description |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/health/live` | — | `200` | Retourne `{"status": "ok"}`. |
| `GET` | `/health/ready` | — | `200`, `503` | Vérifie l'existence de `catalog.root` et d'au moins un `best_model.pt`. |
| `GET` | `/models` | — | `200` | Liste les checkpoints découverts (`id`, `architecture`, `dataset`, `image_size`, `seed`, `experiment`). |
| `POST` | `/restore` | `model_id` (form), `image` (file) | `200`, `404`, `413`, `422`, `500` | Inférence synchrone directe retournant une image `image/png` 8 bits niveaux de gris. |

Contrat AsyncAPI associé : [contracts/asyncapi/medrestore-events.yaml](../../contracts/asyncapi/medrestore-events.yaml).

## 1. Commande consommée (`Worker.on_delivery` sur file `inference.jobs`)

- **QoS / Concurrence** : `basic_qos(prefetch_count=1)`, `auto_ack=False`, confirmation éditeur (`confirm_delivery()`).
- **Validation stricte (`validate_command`)** :
  - Enveloppe exacte `{ eventId, schemaVersion=1, occurredAt (Z), correlationId, payload }`.
  - Payload exact `{ jobId, sourceAssetId, model IN ('DNCNN','LIGHT_UNET'), modelVersion (1..128), attemptNumber (1..3) }`.
  - En cas d'échec de validation : `basic_reject(requeue=False)` → acheminé vers `medrestore.dlx` → `medrestore.dlq`.

## 2. Événements publiés sur `medrestore.exchange`

Identifiant `eventId` généré de manière déterministe par `uuid5(UUID(command['eventId']), routing_key)` ; en-tête `traceparent` propagé ; `delivery_mode = 2` ; `mandatory = True` :

| Routing key | Condition | Payload | Conséquence / ACK |
| :--- | :--- | :--- | :--- |
| `inference.started` | Dès réception valide, avant spawn | `{ jobId, attemptNumber }` | Si échec de publication : `basic_reject(requeue=True)`. Sinon lancement thread `Worker.execute`. |
| `inference.succeeded` | Image résultat déposée avant `deadline` (60 s) | `{ jobId, attemptNumber, resultAssetId, inferenceDurationMs }` | `basic_ack(delivery_tag)` ; ré-vérifie `monotonic() < deadline` avant envoi. |
| `inference.failed` | `JobFailure(code, retryable)` ou exception inattendue | `{ jobId, attemptNumber, errorCode, retryable }` | `basic_ack(delivery_tag)` une fois publié. Codes connus : `CHECKPOINT_NOT_FOUND` (false), `INVALID_IMAGE` (false), `INVALID_MODEL_OUTPUT` (false), `SOURCE_DELETED` (false), `ASSET_TIMEOUT` (true), `STORAGE_UNAVAILABLE` (true), `PROCESSING_TIMEOUT` (true). |


---

# Chapitre 12 — Architectures Internes, Cohérence et Cas N/A (T2.11–T2.15)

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

Diagramme associé : [IA-03-restoration.drawio](diagrams/drawio/IA-03-restoration.drawio) · [PNG](diagrams/png/IA-03-restoration.png) · [SVG](diagrams/svg/IA-03-restoration.svg).

## Couches et composants vérifiés

1. **Web & Sécurité (`ma.medrestore.restoration`)** :
   - `RestorationController` (`/api/restorations`) : soumission (`POST`), consultation (`GET`), pagination et relance manuelle (`/{jobId}/retry`).
   - `ModelController` (`/api/models`) : expose les versions actives de `model_versions`.
   - `OfficialResultController` (`/internal/restorations/{jobId}/result-authorization`) : valide la propriété officielle d'un résultat pour `asset-service`.
   - `GatewayTokenFilter` & `JwtOwner` : double contrôle `X-Service-Token` + RS256.
2. **Orchestration & Workers (`AssetClient`, `JobStateMachine`, `RecoveryWorker`, `RestorationMessaging`)** :
   - `AssetClient` : appels HTTP synchrones vers `/internal/assets/{id}` (métadonnées source), `/reservations` (`POST`) et `/reservations/{jobId}` (`DELETE` compensation).
   - `JobStateMachine` : cœur transactionnel (`JdbcTemplate` + `Clock`) assurant le verrouillage ligne `FOR UPDATE OF j`, le *fencing* par numéro de tentative, le backoff `5 s` (tentative 2) / `15 s` (tentative 3) et la clôture terminale.
   - `RecoveryWorker` : `@Scheduled(fixedDelay = 10000)` détectant les tentatives bloquées depuis plus de **60 s** (`PROCESSING_TIMEOUT`) pour déclencher `JobStateMachine.failed(..., true)`.
   - `RestorationMessaging` : boucle `@Scheduled(fixedDelay = 1000)` publiant l'outbox éligible et dépiler `restoration.events`.
3. **Persistance JDBC (`JobRepository`)** :
   - Gère les quatre tables de `restoration_db` (`model_versions`, `restoration_jobs`, `processing_attempts`, `outbox_messages`) via SQL natif et records Java immuables (`Model`, `PendingEvent`, `Attempt`, `RetrySource`).

Diagramme associé : [IA-04-inference.drawio](diagrams/drawio/IA-04-inference.drawio) · [PNG](diagrams/png/IA-04-inference.png) · [SVG](diagrams/svg/IA-04-inference.svg).

L'architecture interne suit une organisation Python modulaire orientée worker asynchrone et isolation de calcul CPU/mémoire, **sans couches Spring artificielles** :

1. **Transport AMQP, Santé & Client HTTP (`inference_service/app/worker.py`, `worker_processor.py`)** :
   - `Worker` maintient la `pika.BlockingConnection` (`heartbeat=30`, reconnexion automatique), consomme `inference.jobs` avec `prefetch_count=1`, et synchronise ses acquittements via `connection.add_callback_threadsafe(complete)`.
   - `serve_health` sert `GET /health` sur le port `8000`.
   - `AssetClient` (`httpx.Client` avec `trust_env=False`, timeout max 30 s) télécharge la source (`/internal/assets/{id}/content`) et dépose le PNG résultant (`/internal/assets/results`).
   - `main.py` expose l'API FastAPI autonome optionnelle (`/health/live`, `/health/ready`, `/models`, `/restore`).
2. **Validation, Sécurité Checkpoints & Isolation Processus (`worker.py`, `worker_models.py`, `catalog.py`)** :
   - `validate_command` / `event_for` garantissent le contrat d'enveloppe v1 et la propagation `traceparent`.
   - `ModelManifest` et `Catalog` valident l'empreinte SHA-256 des poids et chargent via `torch.load(..., weights_only=True)` sous verrou `threading.Lock` + cache LRU (`maxsize=1`).
   - `process_image` lance `_compute` dans un sous-processus Python isolé (`multiprocessing.get_context('spawn')`) surveillé jusqu'à `deadline = started + 60s`, avec `terminate()` puis `kill()` en cas de dépassement ou perte broker (`cancelled.is_set()`).
3. **Moteur PyTorch & Prétraitement Médical (`medrestore/models/*.py`, `medrestore/predict.py`)** :
   - Prétraitement Pillow/NumPy : rejet des images > 16 Mpx ou multi-trames, composition RGBA sur fond noir, conversion niveaux de gris (`L`), redimensionnement bilinéaire à `(image_size, image_size)`.
   - Architectures PyTorch vérifiées : `DnCNN` (7 couches convolutives résiduelles, 64 canaux), `DoubleConv`, `LightUNet` (encodeur/décodeur `32 → 64 → 128` avec *skip connections*) et `ResidualLightUNet`.
   - Post-traitement : `restore()` sous `torch.inference_mode()`, vérification de finitude (`np.isfinite`) et encodage PNG 8 bits.

Diagramme associé : [IA-infrastructure.drawio](diagrams/drawio/IA-infrastructure.drawio) · [PNG](diagrams/png/IA-infrastructure.png) · [SVG](diagrams/svg/IA-infrastructure.svg).

L'infrastructure technique regroupe quatre composants de routage, découverte et configuration sans base de données propre :

1. **Nginx Edge & Frontend Statique (`infrastructure/nginx/nginx.conf`, `frontend/nginx.conf`, `:443`)** :
   - Termine TLS 1.2/1.3, sert les 6 pages HTML statiques et les modules ES (`/js`, `/css`) avec en-têtes `Content-Security-Policy`, `X-Frame-Options: DENY` et `X-Content-Type-Options: nosniff`.
   - Proxifie `/api/` vers `api-gateway:8080` (`client_max_body_size 11m`), en transmettant `X-Request-Id` et `X-Forwarded-*`.
2. **API Gateway WebFlux (`gateway/`, `:8080`)** :
   - `GatewayAccessFilter` (`GlobalFilter`, ordre `-100`) applique la *allowlist* stricte de 20 routes regex (`/api/auth/**`, `/api/users/me`, `/api/admin/**` prévu, `/api/assets/**`, `/api/restorations/**`, `/api/models`) et retourne `404 ProblemDetails` hors liste.
   - `TokenVerifier` valide signature RS256, `iss`, `aud` et `exp`, puis `WebClient` interroge `POST /internal/auth/session/validate` (timeout 3 s) et injecte l'en-tête interne `X-Service-Token`.
   - `PublicRoutes` (`RouteLocator`) route `lb://identity-service`, `lb://asset-service` et `lb://restoration-service` **en conservant le préfixe `/api`** (aucun `StripPrefix`).
3. **Discovery Server (`infrastructure/discovery-server/`, `:8761`)** :
   - `DiscoveryServerApplication` (`@EnableEurekaServer`) assure l'enregistrement des instances Java et la résolution `lb://`.
4. **Config Server (`infrastructure/config-server/`, `:8888`)** :
   - `ConfigServerApplication` (`@EnableConfigServer`) fonctionne avec le profil `native` pointant sur `./config-repo/*.yml`.

Ce répertoire contient l'ensemble des livrables de conception détaillée reconstruits à partir du code source vérifié de **MedRestore**.

## Organisation

| Dossier | Périmètre | Diagrammes | Documentation |
| :--- | :--- | :--- | :--- |
| [global/](global/) | Vue transversale (Cas d'utilisation globaux, séquences, dictionnaire) | `UC-00-global`, `SD-01` à `SD-06` | [use-cases-catalogue.md](global/use-cases-catalogue.md), [sequence-catalogue.md](global/sequence-catalogue.md), [data-dictionary.md](global/data-dictionary.md) |
| [bpmn/](bpmn/) | Processus métier BPMN 2.0 exécutables & schémas | `BPMN-01` à `BPMN-06` (`.bpmn` + `.drawio` + PNG/SVG) | [bpmn/README.md](bpmn/README.md) |
| [identity-service/](identity-service/) | Microservice Identité & Accès (`:8081`) | `UC-01`, `CD-01`, `DB-01`, `IA-01` | [data-model.md](identity-service/data-model.md), [rest-api-catalogue.md](identity-service/rest-api-catalogue.md), [event-catalogue.md](identity-service/event-catalogue.md), [internal-architecture.md](identity-service/internal-architecture.md) |
| [asset-service/](asset-service/) | Microservice Actifs Visuels & S3 (`:8082`) | `UC-02`, `CD-02`, `DB-02`, `IA-02` | [data-model.md](asset-service/data-model.md), [rest-api-catalogue.md](asset-service/rest-api-catalogue.md), [event-catalogue.md](asset-service/event-catalogue.md), [internal-architecture.md](asset-service/internal-architecture.md) |
| [restoration-service/](restoration-service/) | Orchestrateur de Restauration (`:8083`) | `UC-03`, `CD-03`, `DB-03`, `IA-03` | [data-model.md](restoration-service/data-model.md), [rest-api-catalogue.md](restoration-service/rest-api-catalogue.md), [event-catalogue.md](restoration-service/event-catalogue.md), [internal-architecture.md](restoration-service/internal-architecture.md) |
| [inference-service/](inference-service/) | Worker IA & API Standalone PyTorch (`:8000`) | `UC-04`, `CD-04`, `IA-04` (`DB-04` N/A) | [data-model.md](inference-service/data-model.md), [rest-api-catalogue.md](inference-service/rest-api-catalogue.md), [event-catalogue.md](inference-service/event-catalogue.md), [internal-architecture.md](inference-service/internal-architecture.md) |
| [infrastructure/](infrastructure/) | Edge Nginx, Gateway WebFlux, Eureka, Config | `IA-infrastructure` | [internal-architecture.md](infrastructure/internal-architecture.md) |
| [Rapport Sprint 2](Rapport-Sprint-02.md) | Rapport académique consolidé du Sprint 2 | — | [Rapport-Sprint-02.pdf](Rapport-Sprint-02.pdf) |

## Cas non applicables justifiés (exigence T2.15)

- **Identity Service — Catalogue d'événements AMQP** : service purement synchrone REST/JDBC (`no RabbitMQ producer/consumer`).
- **Inference Worker — Modèle de données (ERD)** : composant *stateless* sans base PostgreSQL ni SQLite ; vérifie un manifeste statique en lecture seule (`ModelManifest`).
- **API Gateway, Discovery Server, Config Server** : composants d'infrastructure technique sans logique métier propre (modélisés via [infrastructure/internal-architecture.md](infrastructure/internal-architecture.md) et `IA-infrastructure`, sans BDD ni catalogue d'événements).


**Figure 12.1 — Architecture interne en couches — Identity Service (`:8081`)** (`IA-01` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/identity-service/diagrams/svg/IA-01-identity.svg`)


**Figure 12.2 — Architecture interne en couches — Asset Service (`:8082`)** (`IA-02` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/asset-service/diagrams/svg/IA-02-asset.svg`)


**Figure 12.3 — Architecture interne en couches — Restoration Service (`:8083`)** (`IA-03` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/restoration-service/diagrams/svg/IA-03-restoration.svg`)


**Figure 12.4 — Architecture interne modulaire Python — Inference Service (`:8000`)** (`IA-04` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/inference-service/diagrams/svg/IA-04-inference.svg`)


**Figure 12.5 — Architecture interne — Infrastructure (Nginx, Gateway WebFlux, Eureka, Config Server)** (`IA-infrastructure` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/infrastructure/diagrams/svg/IA-infrastructure.svg`)


---

# Chapitre 13 — Validation Technique, Traçabilité (29/29) et Audit Critique

Ce document vérifie l'alignement strict entre l'implémentation réelle du dépôt et l'ensemble des livrables Sprint 1 et Sprint 2 générés dans `docs/academic-deliverables/`.

## 1. Cohérence Bases de Données (Flyway SQL ↔ ERD `DB-01..03`)

| Service | Base PostgreSQL | Migrations vérifiées | Tables réelles | Statut ERD |
| :--- | :--- | :--- | :--- | :--- |
| `identity-service` | `identity_db` | `V1__identity_mvp_schema.sql` | `users`, `roles`, `user_roles`, `sessions`, `refresh_tokens` (5 tables) | Conforme (`DB-01`) |
| `asset-service` | `asset_db` | `V1` à `V4` | `assets`, `asset_reservations`, `outbox_messages` (3 tables ; `V4` retire la contrainte fixe `64×64` sur `RESTORED`) | Conforme (`DB-02`) |
| `restoration-service` | `restoration_db` | `V1`, `V2__multiple_available_models.sql` | `model_versions`, `restoration_jobs`, `processing_attempts`, `outbox_messages` (4 tables) | Conforme (`DB-03`) |
| `inference-service` | *(aucune)* | — | Service *stateless* (manifeste JSON + checkpoints `/models` en lecture seule) | N/A justifié |

## 2. Cohérence Contrôleurs / Sécurité ↔ OpenAPI & Catalogues REST

- **API Gateway (`PublicRoutes`, `GatewayAccessFilter`)** :
  - Conserve `/api` en amont vers les services (documenté dans `S1-01`, `IA-infrastructure` et `contracts/README.md`).
  - Allowlist exacte de 20 routes regex, dont 3 routes d'administration (`/api/admin/users/**`) préparées au Gateway mais **non implémentées** dans `identity-service`.
- **Identity Service** : `AuthController`, `ProfileController`, `InternalAuthController`, `ProblemDetailsHandler` (`ProblemDetails` sans `traceId`, `Origin` vérifié sur `/refresh` et `/logout`, cookie `refresh_token` sans attribut `SameSite` explicite).
- **Asset Service** : `AssetController` (`DELETE /api/assets/{id}` retourne `ResponseEntity<Void>` vide), `InternalAssetController`, `ResultController`, `OfficialResultAuthorization` (*fail-closed* HTTP `503` si indisponible).
- **Restoration Service** : `RestorationController` (`RestoreRequest` supporte `modelVersionId` et `model`), `ModelController`, `OfficialResultController`.
- **Inference Service** : `worker.py` expose exclusivement `GET /health` sur `:8000` en Compose actif ; `main.py` fournit une API FastAPI autonome documentée distinctement.

## 3. Cohérence Messagerie Asynchrone ↔ AsyncAPI & `S1-05`

- Les 8 types de messages de `medrestore-events.yaml` correspondent exactement aux bindings de `infrastructure/rabbitmq/definitions.json`, aux clauses `CHECK` des tables `outbox_messages`, et aux méthodes de `RestorationMessaging`, `AssetMessaging` et `worker.py`.
- Délais vérifiés dans le code : `RestorationMessaging` (`fixedDelay=1000`), `RecoveryWorker` (`fixedDelay=10000`, timeout `60s`), `AssetMessaging` (`fixedDelay=5000`), `DeletionWorker` (`30000` purge / `300000` expiration `24h`).

## 4. Cohérence Classes UML & Architecture Interne ↔ Source Java / Python

- Aucune entité JPA fictive ni module de domaine partagé : tous les services Java reposent sur `JdbcTemplate` et `record`s Java ; les diagrammes `CD-01..03` et `IA-01..03` reprennent les noms exacts de classes, champs, constructeurs et méthodes publiques.
- `CD-04` et `IA-04` reflètent fidèlement l'architecture Python (`Worker`, `ModelManifest`, `AssetClient`, `process_image` `spawn`, `Catalog`, `main.py`, `DnCNN`, `LightUNet`, `ResidualLightUNet`) sans y transposer artificiellement des couches Spring.

- **Total vérifié** : 35 / 35 diagrammes valides (`0` erreur XML, `0` erreur PNG/SVG).
- **Outils** : Parseur XML `xml.etree.ElementTree`, Draw.io Desktop CLI `33.0.9` (`Start-Process -Wait -PassThru`), `Pillow` (vérification PNG et dimensions) et inspection visuelle directe de chaque PNG rendu.

| Fichier `.drawio` | Sommets | Arêtes | Dimensions PNG (px) | Taille PNG (octets) | Taille SVG (octets) | Statut visuel & structurel |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `S1-01-architecture-globale.drawio` | 20 | 17 | 2333 × 1538 | 833,687 | 999,061 | Validé (XML, export CLI et inspection visuelle) |
| `S1-02-acteurs-domaines.drawio` | 11 | 8 | 2593 × 1091 | 620,280 | 707,434 | Validé (XML, export CLI et inspection visuelle) |
| `S1-03-infrastructure-deploiement.drawio` | 17 | 11 | 2133 × 1231 | 582,947 | 658,411 | Validé (XML, export CLI et inspection visuelle) |
| `S1-04-communications-synchrones.drawio` | 9 | 9 | 2993 × 971 | 388,113 | 452,657 | Validé (XML, export CLI et inspection visuelle) |
| `S1-05-communications-asynchrones.drawio` | 17 | 11 | 2623 × 1028 | 471,565 | 546,442 | Validé (XML, export CLI et inspection visuelle) |
| `S1-06-securite-resilience.drawio` | 13 | 3 | 2313 × 1041 | 526,291 | 630,066 | Validé (XML, export CLI et inspection visuelle) |
| `CD-02-asset.drawio` | 24 | 10 | 2483 × 1131 | 705,224 | 877,185 | Validé (XML, export CLI et inspection visuelle) |
| `DB-02-asset.drawio` | 28 | 2 | 1411 × 1329 | 298,118 | 531,337 | Validé (XML, export CLI et inspection visuelle) |
| `IA-02-asset.drawio` | 14 | 9 | 1733 × 871 | 362,114 | 431,170 | Validé (XML, export CLI et inspection visuelle) |
| `UC-02-asset.drawio` | 15 | 10 | 1750 × 1026 | 441,021 | 377,272 | Validé (XML, export CLI et inspection visuelle) |
| `BPMN-01-authentification-session.drawio` | 17 | 12 | 2293 × 991 | 339,070 | 352,707 | Validé (XML, export CLI et inspection visuelle) |
| `BPMN-02-ingestion-stockage-asset.drawio` | 18 | 14 | 2333 × 1001 | 361,615 | 370,242 | Validé (XML, export CLI et inspection visuelle) |
| `BPMN-03-soumission-inference.drawio` | 19 | 15 | 2473 × 871 | 425,769 | 468,272 | Validé (XML, export CLI et inspection visuelle) |
| `BPMN-04-consultation-telechargement.drawio` | 16 | 14 | 2173 × 891 | 330,564 | 345,201 | Validé (XML, export CLI et inspection visuelle) |
| `BPMN-05-reprise-erreurs-retry.drawio` | 14 | 10 | 2393 × 991 | 313,802 | 347,245 | Validé (XML, export CLI et inspection visuelle) |
| `BPMN-06-suppression-expiration.drawio` | 13 | 8 | 2253 × 953 | 301,771 | 304,377 | Validé (XML, export CLI et inspection visuelle) |
| `SD-01-auth-session-refresh-logout.drawio` | 21 | 31 | 3426 × 4069 | 1,070,233 | 1,303,453 | Validé (XML, export CLI et inspection visuelle) |
| `SD-02-upload-validation-stockage.drawio` | 14 | 17 | 4404 × 2247 | 599,337 | 673,095 | Validé (XML, export CLI et inspection visuelle) |
| `SD-03-soumission-inference-succes.drawio` | 8 | 24 | 4495 × 2425 | 798,298 | 985,075 | Validé (XML, export CLI et inspection visuelle) |
| `SD-04-retry-automatique-et-manuel.drawio` | 16 | 19 | 3926 × 2973 | 816,069 | 940,396 | Validé (XML, export CLI et inspection visuelle) |
| `SD-05-consultation-previsualisation-telechargement.drawio` | 13 | 18 | 3236 × 2221 | 608,553 | 733,745 | Validé (XML, export CLI et inspection visuelle) |
| `SD-06-suppression-expiration-et-pannes.drawio` | 22 | 13 | 4509 × 2527 | 717,385 | 725,548 | Validé (XML, export CLI et inspection visuelle) |
| `UC-00-global.drawio` | 21 | 19 | 2164 × 1481 | 656,954 | 432,240 | Validé (XML, export CLI et inspection visuelle) |
| `CD-01-identity.drawio` | 35 | 10 | 2338 × 1151 | 735,101 | 1,036,399 | Validé (XML, export CLI et inspection visuelle) |
| `DB-01-identity.drawio` | 23 | 4 | 1653 × 809 | 219,290 | 395,392 | Validé (XML, export CLI et inspection visuelle) |
| `IA-01-identity.drawio` | 15 | 6 | 1573 × 871 | 342,025 | 405,112 | Validé (XML, export CLI et inspection visuelle) |
| `UC-01-identity.drawio` | 12 | 8 | 1570 × 881 | 263,080 | 207,255 | Validé (XML, export CLI et inspection visuelle) |
| `CD-04-inference.drawio` | 14 | 6 | 2252 × 897 | 491,517 | 607,978 | Validé (XML, export CLI et inspection visuelle) |
| `IA-04-inference.drawio` | 14 | 7 | 1813 × 871 | 385,345 | 452,831 | Validé (XML, export CLI et inspection visuelle) |
| `UC-04-inference.drawio` | 11 | 6 | 1830 × 901 | 370,231 | 339,746 | Validé (XML, export CLI et inspection visuelle) |
| `IA-infrastructure.drawio` | 13 | 6 | 2133 × 681 | 351,036 | 432,116 | Validé (XML, export CLI et inspection visuelle) |
| `CD-03-restoration.drawio` | 20 | 8 | 2393 × 1181 | 610,116 | 747,599 | Validé (XML, export CLI et inspection visuelle) |
| `DB-03-restoration.drawio` | 40 | 3 | 1333 × 1433 | 417,774 | 771,254 | Validé (XML, export CLI et inspection visuelle) |
| `IA-03-restoration.drawio` | 14 | 8 | 1733 × 871 | 355,368 | 414,264 | Validé (XML, export CLI et inspection visuelle) |
| `UC-03-restoration.drawio` | 13 | 9 | 1750 × 961 | 412,584 | 359,771 | Validé (XML, export CLI et inspection visuelle) |

- **Total vérifié** : 6 / 6 modèles BPMN 2.0 valides (`0` erreur).
- **Contrôles exécutés** : Espace de noms OMG BPMN 2.0 (`http://www.omg.org/spec/BPMN/20100524/MODEL`), intégrité référentielle `sourceRef`/`targetRef` de tous les `sequenceFlow` et `messageFlow`, résolution de tous les éléments `bpmndi:BPMNShape` (`dc:Bounds > 0`) et `bpmndi:BPMNEdge` (`>= 2 di:waypoint`) requis pour `bpmn.io`, et correspondance 1:1 avec `BPMN-01..06.drawio`.

| Modèle `.bpmn` | Shapes BPMNDI | Edges BPMNDI | Flux (`sequence` + `message`) | Correspondance `.drawio` / PNG / SVG | Statut |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `BPMN-01-authentification-session.bpmn` | 22 | 24 | 24 | `BPMN-01-authentification-session.drawio` / `.png` / `.svg` | Validé (sémantique + DI bpmn.io) |
| `BPMN-02-ingestion-stockage-asset.bpmn` | 19 | 17 | 17 | `BPMN-02-ingestion-stockage-asset.drawio` / `.png` / `.svg` | Validé (sémantique + DI bpmn.io) |
| `BPMN-03-soumission-inference.bpmn` | 24 | 21 | 21 | `BPMN-03-soumission-inference.drawio` / `.png` / `.svg` | Validé (sémantique + DI bpmn.io) |
| `BPMN-04-consultation-telechargement.bpmn` | 15 | 16 | 16 | `BPMN-04-consultation-telechargement.drawio` / `.png` / `.svg` | Validé (sémantique + DI bpmn.io) |
| `BPMN-05-reprise-erreurs-retry.bpmn` | 16 | 15 | 15 | `BPMN-05-reprise-erreurs-retry.drawio` / `.png` / `.svg` | Validé (sémantique + DI bpmn.io) |
| `BPMN-06-suppression-expiration.bpmn` | 13 | 9 | 9 | `BPMN-06-suppression-expiration.drawio` / `.png` / `.svg` | Validé (sémantique + DI bpmn.io) |

- **Total vérifié** : 5 / 5 spécifications YAML valides (`0` erreur de syntaxe ou de schéma racine).

| Fichier contrat | Spécification | Chemins / Canaux | Schémas / Messages | Statut |
| :--- | :--- | :---: | :---: | :--- |
| `medrestore-events.yaml` | `AsyncAPI 3.0.0` | 3 | 8 | Validé (PyYAML + alignement code source) |
| `asset-service.yaml` | `OpenAPI 3.1.0` | 9 | 3 | Validé (PyYAML + alignement code source) |
| `identity-service.yaml` | `OpenAPI 3.1.0` | 6 | 8 | Validé (PyYAML + alignement code source) |
| `inference-service.yaml` | `OpenAPI 3.1.0` | 5 | 0 | Validé (PyYAML + alignement code source) |
| `restoration-service.yaml` | `OpenAPI 3.1.0` | 5 | 5 | Validé (PyYAML + alignement code source) |

## Vérification croisée RabbitMQ (`definitions.json`)
- **Exchanges** : `medrestore.dlx`, `medrestore.exchange`
- **Queues** : `asset.events`, `inference.jobs`, `medrestore.dlq`, `restoration.events`
- **Routing keys vérifiées (8/8)** : `asset.deleted`, `asset.expired`, `inference.failed`, `inference.started`, `inference.succeeded`, `restoration.completed`, `restoration.failed`, `restoration.requested`

**Source officielle des exigences** : [Taches Projet MS.pdf](../../design/assignment/Taches%20Projet%20MS.pdf)  
**Référentiel technique vérifié** : Branche `task/rebuild-academic-deliverables` (`b1bc179b6c50b82846113148b92724841b85ae97`)

## Sprint 1 — Définition de l'architecture microservices (T1.1–T1.14)

| Task ID | Exigence originale (français) | Livrable attendu | Composants concernés | Preuves dans le code source | Fichiers générés | Méthode de validation | Preuve de validation | Statut |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| T1.1 | Identifier les besoins fonctionnels et non fonctionnels du projet. | Spécification des exigences FR/NFR et contraintes opérationnelles | Tous les services, Frontend, Infra | `AuthController`, `AssetController`, `RestorationController`, `worker.py`, `ImageProcessor`, `compose.yaml` | `sprint-01/documentation/requirements.md` | Revue croisée code source / PDF | `Rapport-Sprint-01.pdf` (`validation/pdf-validation.md`) | Validé |
| T1.2 | Identifier les acteurs du système. | Fiche et modèle des acteurs, rôles et permissions | Identity, Gateway, Frontend | `V1__identity_mvp_schema.sql`, `GatewayAccessFilter`, `JwtOwner` | `sprint-01/documentation/actors.md`, `S1-02-acteurs-domaines.*` | Revue RBAC + rendu CLI | `diagram-validation.md` (`S1-02`: 2593×1091) | Validé |
| T1.3 | Identifier les domaines métiers et les responsabilités. | Cartographie des domaines, sous-domaines et frontières | Identity, Asset, Restoration, Inference | Packages `ma.medrestore.*`, `inference_service/`, 3 DBs | `sprint-01/documentation/business-domains.md`, `S1-02.*` | Vérification `10-create-databases.sh` | `consistency-validation.md` | Validé |
| T1.4 | Décomposer le système en microservices indépendants. | Justification de la décomposition et frontières | 4 services métiers + 3 infra + Frontend | `pom.xml`, `compose.yaml`, `compose.inference.yaml` | `business-domains.md`, `S1-01-architecture-globale.*` | Absence de JAR/DB partagés + rendu CLI | `diagram-validation.md` (`S1-01`: 2333×1538) | Validé |
| T1.5 | Définir les responsabilités de chaque microservice. | Fiches descriptives détaillées des services | Tous | Contrôleurs, services, workers et `application.yml` | `sprint-01/documentation/microservices-description.md` | Revue 1:1 classes Java/Python | `consistency-validation.md`, `Rapport-Sprint-01.pdf` | Validé |
| T1.6 | Identifier les technologies et frameworks utilisés par chaque microservice. | Tableau des technologies, versions et dépendances | Parent Maven, 6 apps Java, Python, Nginx/JS | `pom.xml`, `services/*/pom.xml`, `requirements.txt`, `compose.yaml` | `sprint-01/documentation/technologies-databases.md` | Audit `pom.xml` / `requirements.txt` | `Rapport-Sprint-01.pdf` Ch. 4 | Validé |
| T1.7 | Choisir la base de données de chaque microservice. | Matrice persistance (3 PostgreSQL + SeaweedFS S3 + Inference stateless) | Identity, Asset, Restoration, Inference | `10-create-databases.sh`, `V1..V4*.sql`, `StorageClient` | `technologies-databases.md`, `S1-03-infrastructure-deploiement.*` | Audit Flyway + Compose + rendu CLI | `diagram-validation.md` (`S1-03`: 2133×1231) | Validé |
| T1.8 | Définir les communications synchrones : REST, OpenFeign, WebClient ou gRPC. | Matrice et diagramme des communications synchrones | Frontend, Nginx, Gateway, Identity, Asset, Restoration, Inference | `PublicRoutes`, `GatewayAccessFilter` (`WebClient`), `AssetClient`, `OfficialResultAuthorization`, `httpx` | `communication-matrix.md`, `S1-04-communications-synchrones.*` | Inspection code + rendu CLI | `diagram-validation.md` (`S1-04`: 2993×971) | Validé |
| T1.9 | Définir les communications asynchrones : RabbitMQ ou Kafka. | Topologie RabbitMQ, outbox, ACK, retry et DLQ | Asset, Restoration, Inference, RabbitMQ | `definitions.json`, `AssetMessaging`, `RestorationMessaging`, `worker.py` | `communication-matrix.md`, `S1-05-communications-asynchrones.*` | Audit AMQP + rendu CLI | `diagram-validation.md` (`S1-05`: 2623×1028) | Validé |
| T1.10 | Définir les services d'infrastructure : API Gateway, Service Discovery et Config Server. | Architecture d'infrastructure, routage et réseaux | Gateway, Discovery, Config, Nginx, Compose | `PublicRoutes`, `DiscoveryServerApplication`, `ConfigServerApplication`, `config-repo/*` | `microservices-description.md`, `S1-03.*`, `IA-infrastructure.*` | Audit Compose + `config-repo` | `diagram-validation.md` | Validé |
| T1.11 | Définir la stratégie de sécurité : Spring Security, JWT ou OAuth2. | Architecture de sécurité complète (implemented vs planned) | Nginx, Gateway, Identity, Asset, Restoration | `JwtSigner`, `JwtVerifier`, `JwtOwner`, `TokenVerifier`, `GatewayAccessFilter`, `RefreshTokenService` | `security.md`, `S1-06-securite-resilience.*` | Vérification crypto/CSRF + rendu CLI | `diagram-validation.md` (`S1-06`: 2313×1041) | Validé |
| T1.12 | Définir la stratégie de résilience, de monitoring et de traçabilité. | Stratégie réelle + écarts observabilité documentés | Tous, Compose, CI | `RecoveryWorker`, `JobStateMachine`, `DeletionWorker`, probes Actuator & `/health` | `resilience-monitoring.md`, `S1-06.*` | Audit `pom.xml` + Actuator + Compose | `consistency-validation.md`, `Rapport-Sprint-01.pdf` | Validé |
| T1.13 | Réaliser le diagramme d'architecture microservices détaillé. | Diagramme global natif `.drawio`, `.png`, `.svg` | Système complet | `compose*.yaml`, `config-repo/*`, services Java/Python | `sprint-01/diagrams/{drawio,png,svg}/S1-01-architecture-globale.*` | Rendu CLI + inspection visuelle | `diagram-validation.md` (`S1-01`) | Validé |
| T1.14 | Justifier les choix architecturaux et technologiques. | Rapport d'arbitrages techniques et limites | Architecture globale | Dépôt complet | `sprint-01/documentation/architecture-justification.md`, `Rapport-Sprint-01.pdf` | Validation PyMuPDF + pypdf + inspection | `validation/pdf-validation.md` | Validé |

## Sprint 2 — Conception détaillée des microservices (T2.1–T2.15)

| Task ID | Exigence originale (français) | Livrable attendu | Composants concernés | Preuves dans le code source | Fichiers générés | Méthode de validation | Preuve de validation | Statut |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| T2.1 | Identifier les processus métiers principaux. | Catalogue des 6 processus métiers + périmètre admin non implémenté | Système complet | Contrôleurs, workers, state machines, RabbitMQ | `sprint-02/bpmn/README.md` | Audit des flux réels du code | `consistency-validation.md` | Validé |
| T2.2 | Modéliser les processus métiers en BPMN 2.0. | 6 modèles BPMN 2.0 (`.bpmn` + `.drawio` + `.png` + `.svg`) | Système complet | Contrôleurs, workers, `JobStateMachine`, `worker.py` | `sprint-02/bpmn/models/BPMN-01..06.bpmn`, `sprint-02/bpmn/diagrams/*/BPMN-01..06.*` | Validation XML BPMN + Draw.io CLI | `validation/bpmn-validation.md` (6/6) | Validé |
| T2.3 | Identifier les interventions de chaque microservice dans les processus BPMN (https://bpmn.io/). | Pools, lanes, messageFlows et BPMNDI compatibles `bpmn.io` | Frontend, Gateway, Identity, Asset, Restoration, Inference, SeaweedFS, RabbitMQ | Appels REST internes + événements AMQP | `BPMN-01..06.bpmn`, `sprint-02/bpmn/README.md` | Vérification BPMNDI + `sourceRef`/`targetRef` | `validation/bpmn-validation.md` (6/6) | Validé |
| T2.4 | Réaliser le diagramme global de cas d'utilisation (UC). | Diagramme UML UC global (`.drawio`, `.png`, `.svg`) | Tous les acteurs et services | `PublicRoutes`, `GatewayAccessFilter`, workers | `sprint-02/global/diagrams/*/UC-00-global.*` | Rendu CLI + inspection visuelle | `diagram-validation.md` (`UC-00`: 2164×1481) | Validé |
| T2.5 | Réaliser un diagramme de cas d'utilisation pour chaque microservice. | 4 diagrammes UC (Identity, Asset, Restoration, Inference) | 4 services métiers | Endpoints et workers par service | `sprint-02/*/diagrams/*/UC-01..04.*` | Rendu CLI + inspection visuelle | `diagram-validation.md` (`UC-01..04`) | Validé |
| T2.6 | Décrire textuellement les principaux cas d'utilisation. | Fiches textuelles complètes (`UC-01` à `UC-07`) | 4 services métiers | Contrôleurs, validation, exceptions, frontend | `sprint-02/global/use-cases-catalogue.md` | Revue pré/postconditions vs code | `Rapport-Sprint-02.pdf` Ch. 2 | Validé |
| T2.7 | Réaliser un diagramme de classes pour chaque microservice. | 4 diagrammes de classes UML fidèles au code | Identity, Asset, Restoration, Inference | Toutes les classes, records Java et modules Python | `sprint-02/*/diagrams/*/CD-01..04.*` | Revue 1:1 signatures + rendu CLI | `diagram-validation.md` (`CD-01..04`), `consistency-validation.md` | Validé |
| T2.8 | Définir les entités, attributs, associations et cardinalités. | Dictionnaire de données + cardinalités UML et ERD | Identity, Asset, Restoration, Inference | `UserRecord`, `V1..V4` SQL, `JobRepository`, `AssetRepository`, `medrestore/models/` | `sprint-02/global/data-dictionary.md`, `CD-01..04.*`, `DB-01..03.*` | Audit colonnes/FK/cardinalités | `consistency-validation.md` | Validé |
| T2.9 | Réaliser les diagrammes de séquence des scénarios principaux. | 6 diagrammes de séquence UML (`SD-01` à `SD-06`) + catalogue | Tous | Auth, Upload, Inférence, Retry/Timeout, Consultation, Suppression | `sprint-02/global/diagrams/*/SD-01..06.*`, `sequence-catalogue.md` | Rendu CLI + inspection visuelle | `diagram-validation.md` (`SD-01..06`) | Validé |
| T2.10 | Modéliser les interactions synchrones et asynchrones entre microservices. | Séquences sync/async + matrices S1-04 / S1-05 | Gateway, Identity, Asset, Restoration, Inference, RabbitMQ | `GatewayAccessFilter`, `AssetClient`, `OfficialResultAuthorization`, Messaging | `SD-01..06.*`, `S1-04.*`, `S1-05.*` | Croisement endpoints/queues/payloads | `diagram-validation.md`, `contract-validation.md` | Validé |
| T2.11 | Concevoir le schéma de données de chaque microservice. | 3 ERD PostgreSQL (`DB-01..03`) + justification N/A Inference | Identity, Asset, Restoration, Inference | `services/*/src/main/resources/db/migration/*.sql` | `DB-01..03.*`, `sprint-02/*/data-model.md`, `data-dictionary.md` | Audit exact scripts Flyway V1–V4 | `consistency-validation.md`, `diagram-validation.md` | Validé |
| T2.12 | Définir les contrats d'API REST : endpoints, méthodes HTTP, DTO et codes de réponse. | 4 catalogues REST + 4 specs OpenAPI 3.1 alignées au code | Identity, Asset, Restoration, Inference | Contrôleurs Java + `main.py` / `worker.py` | `sprint-02/*/rest-api-catalogue.md`, `contracts/openapi/*.yaml` | Validation PyYAML OpenAPI + diff code | `validation/contract-validation.md` (4/4 OpenAPI) | Validé |
| T2.13 | Définir les événements métiers, messages, topics et queues. | Catalogues événementiels + spec AsyncAPI 3.0 | Asset, Restoration, Inference, RabbitMQ | `definitions.json`, `AssetMessaging`, `RestorationMessaging`, `worker.py` | `sprint-02/*/event-catalogue.md`, `contracts/asyncapi/medrestore-events.yaml` | Validation PyYAML AsyncAPI + `definitions.json` | `validation/contract-validation.md` (8/8 messages) | Validé |
| T2.14 | Définir l'architecture interne de chaque microservice : Controller, Service, Repository, Entity, DTO et Mapper. | 5 diagrammes d'architecture interne (`IA-01..04`, `IA-infrastructure`) + fiches | Identity, Asset, Restoration, Inference, Infrastructure | Packages réels (JDBC/records sans JPA, worker Python) | `sprint-02/*/diagrams/*/IA-*.*`, `sprint-02/*/internal-architecture.md` | Rendu CLI + inspection visuelle | `diagram-validation.md` (5/5 IA) | Validé |
| T2.15 | Vérifier la cohérence entre les différents diagrammes et l'architecture globale. | Rapports de validation croisée, 3 PDF validés et audit final | Tous les artefacts | Ensemble des diagrammes, contrats, rapports et code source | `validation/*.md`, `Rapport-Sprint-01.pdf`, `Rapport-Sprint-02.pdf`, `Rapport-Complet-MedRestore.pdf`, `FINAL-AUDIT.md` | Scripts validation + PyMuPDF + pypdf | `validation/*.md` (35/35 diag, 6/6 BPMN, 5/5 contrats, 3/3 PDF) | Validé |

## Conclusion générale

La reconstruction complète de la documentation académique de **MedRestore** confirme la solidité architecturale de la séparation en microservices métier (`identity-service`, `asset-service`, `restoration-service`, `inference-service`) autour d'un outbox transactionnel sans verrou distribué, d'un stockage S3 privé strictement isolé et d'une exécution PyTorch confinée par sous-processus. Les écarts documentaires identifiés (préfixe `/api` conservé au Gateway, corps vide sur `DELETE /api/assets/{id}`, absence de contrôleur `/api/admin/**`, de rate-limiting `429`, et de métriques Prometheus/Jaeger) sont explicitement tracés afin de préserver une fidélité totale au code vérifié.
