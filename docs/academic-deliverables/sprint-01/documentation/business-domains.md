# T1.3 & T1.4 — Domaines métiers et décomposition en microservices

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
