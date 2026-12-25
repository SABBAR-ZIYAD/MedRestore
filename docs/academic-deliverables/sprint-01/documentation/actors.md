# T1.2 — Acteurs du système, rôles et permissions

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
