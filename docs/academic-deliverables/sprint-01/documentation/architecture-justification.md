# T1.14 — Rapport de justification des choix architecturaux et technologiques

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
