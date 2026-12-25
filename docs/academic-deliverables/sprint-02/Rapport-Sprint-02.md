# MedRestore — Rapport de Conception Détaillée (Sprint 2)

> **Processus BPMN 2.0, Cas d'Utilisation, Classes UML, Séquences, ERD PostgreSQL 17 et Contrats OpenAPI/AsyncAPI (T2.1–T2.15)**
> Branche Git : `task/rebuild-academic-deliverables` (`b1bc179`) — Généré le 2026-12-25 12:13 UTC


---

# Chapitre 1 — Processus Métier Principaux et Modèles BPMN 2.0 (T2.1–T2.2)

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


**Figure 1.1 — BPMN-01 — Authentification RS256, validation de session, refresh et déconnexion** (`BPMN-01` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/bpmn/diagrams/svg/BPMN-01-authentification-session.svg`)


**Figure 1.2 — BPMN-02 — Ingestion d'image, validation EXIF 1–8 et stockage compensé SeaweedFS** (`BPMN-02` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/bpmn/diagrams/svg/BPMN-02-ingestion-stockage-asset.svg`)


**Figure 1.3 — BPMN-03 — Soumission de restauration, outbox transactionnel et inférence PyTorch** (`BPMN-03` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/bpmn/diagrams/svg/BPMN-03-soumission-inference.svg`)


**Figure 1.4 — BPMN-04 — Suivi de statut par polling, autorisation officielle et restitution binaire** (`BPMN-04` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/bpmn/diagrams/svg/BPMN-04-consultation-telechargement.svg`)


**Figure 1.5 — BPMN-05 — Gestion des pannes, délai 60 s, backoff automatique 5 s / 15 s et retry manuel** (`BPMN-05` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/bpmn/diagrams/svg/BPMN-05-reprise-erreurs-retry.svg`)


**Figure 1.6 — BPMN-06 — Suppression manuelle, expiration automatique 24 h et propagation assetGone** (`BPMN-06` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/bpmn/diagrams/svg/BPMN-06-suppression-expiration.svg`)


---

# Chapitre 2 — Cas d'Utilisation UML (Global et Microservices) (T2.3–T2.5)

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


**Figure 2.1 — Diagramme de cas d'utilisation UML global du système MedRestore** (`UC-00` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/global/diagrams/svg/UC-00-global.svg`)


**Figure 2.2 — Cas d'utilisation UML — Identity Service (:8081)** (`UC-01` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/identity-service/diagrams/svg/UC-01-identity.svg`)


**Figure 2.3 — Cas d'utilisation UML — Asset Service (:8082)** (`UC-02` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/asset-service/diagrams/svg/UC-02-asset.svg`)


**Figure 2.4 — Cas d'utilisation UML — Restoration Service (:8083)** (`UC-03` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/restoration-service/diagrams/svg/UC-03-restoration.svg`)


**Figure 2.5 — Cas d'utilisation UML — Inference Service Python (:8000)** (`UC-04` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/inference-service/diagrams/svg/UC-04-inference.svg`)


---

# Chapitre 3 — Conception Statique : Diagrammes de Classes UML (T2.6)

Les services Java n'utilisent ni JPA/Hibernate ni module de domaine partagé : chaque diagramme modélise les contrôleurs, services, workers `@Scheduled`, dépôts `JdbcTemplate` et `record`s Java réels vérifiés dans le code source. Le diagramme `CD-04` modélise fidèlement les classes et modules Python de `inference-service`.


**Figure 3.1 — Diagramme de classes UML — Identity Service (`ma.medrestore.identity`)** (`CD-01` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/identity-service/diagrams/svg/CD-01-identity.svg`)


**Figure 3.2 — Diagramme de classes UML — Asset Service (`ma.medrestore.asset`)** (`CD-02` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/asset-service/diagrams/svg/CD-02-asset.svg`)


**Figure 3.3 — Diagramme de classes UML — Restoration Service (`ma.medrestore.restoration`)** (`CD-03` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/restoration-service/diagrams/svg/CD-03-restoration.svg`)


**Figure 3.4 — Diagramme de classes UML — Inference Service (`inference_service` & `medrestore`)** (`CD-04` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/inference-service/diagrams/svg/CD-04-inference.svg`)


---

# Chapitre 4 — Conception Dynamique : Diagrammes de Séquence UML (T2.7)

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


**Figure 4.1 — Séquence UML — Authentification, validation session Gateway, refresh CSRF HMAC et logout** (`SD-01` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/global/diagrams/svg/SD-01-auth-session-refresh-logout.svg`)


**Figure 4.2 — Séquence UML — Upload multipart, validation EXIF, stockage S3 et compensation DB** (`SD-02` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/global/diagrams/svg/SD-02-upload-validation-stockage.svg`)


**Figure 4.3 — Séquence UML — Soumission, réservation source, outbox et inférence réussie** (`SD-03` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/global/diagrams/svg/SD-03-soumission-inference-succes.svg`)


**Figure 4.4 — Séquence UML — Timeout 60 s (`spawn`), reprises 5 s / 15 s et retry manuel** (`SD-04` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/global/diagrams/svg/SD-04-retry-automatique-et-manuel.svg`)


**Figure 4.5 — Séquence UML — Polling statut 2 s, autorisation officielle fail-closed et preview/download** (`SD-05` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/global/diagrams/svg/SD-05-consultation-previsualisation-telechargement.svg`)


**Figure 4.6 — Séquence UML — Suppression asynchrone, purge SeaweedFS, expiration 24 h et `assetGone`** (`SD-06` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/global/diagrams/svg/SD-06-suppression-expiration-et-pannes.svg`)


---

# Chapitre 5 — Modèles de Données (ERD PostgreSQL 17) (T2.8)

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


**Figure 5.1 — Modèle physique de données (ERD) — `identity_db` (5 tables)** (`DB-01` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/identity-service/diagrams/svg/DB-01-identity.svg`)


**Figure 5.2 — Modèle physique de données (ERD) — `asset_db` (3 tables, migrations V1–V4)** (`DB-02` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/asset-service/diagrams/svg/DB-02-asset.svg`)


**Figure 5.3 — Modèle physique de données (ERD) — `restoration_db` (4 tables, migrations V1–V2)** (`DB-03` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/restoration-service/diagrams/svg/DB-03-restoration.svg`)


---

# Chapitre 6 — Contrats d'Interfaces REST (OpenAPI 3.1) et Événements (AsyncAPI 3.0) (T2.9–T2.10)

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

# Chapitre 7 — Architectures Internes, Cohérence et Cas N/A (T2.11–T2.15)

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


**Figure 7.1 — Architecture interne en couches — Identity Service (`:8081`)** (`IA-01` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/identity-service/diagrams/svg/IA-01-identity.svg`)


**Figure 7.2 — Architecture interne en couches — Asset Service (`:8082`)** (`IA-02` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/asset-service/diagrams/svg/IA-02-asset.svg`)


**Figure 7.3 — Architecture interne en couches — Restoration Service (`:8083`)** (`IA-03` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/restoration-service/diagrams/svg/IA-03-restoration.svg`)


**Figure 7.4 — Architecture interne modulaire Python — Inference Service (`:8000`)** (`IA-04` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/inference-service/diagrams/svg/IA-04-inference.svg`)


**Figure 7.5 — Architecture interne — Infrastructure (Nginx, Gateway WebFlux, Eureka, Config Server)** (`IA-infrastructure` : `C:/Users/PC/Documents/study_5/JEE/MedRestore/MedRestore/docs/academic-deliverables/sprint-02/infrastructure/diagrams/svg/IA-infrastructure.svg`)
