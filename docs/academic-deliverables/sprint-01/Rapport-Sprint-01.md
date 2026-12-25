# MedRestore — Rapport d'Architecture Microservices (Sprint 1)

> **Exigences, Domaines Métier, Topologies Synchrones/Asynchrones, Sécurité et Justifications Architecture (T1.1–T1.14)**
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
