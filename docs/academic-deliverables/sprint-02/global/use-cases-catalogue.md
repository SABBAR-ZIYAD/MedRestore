# T2.4 & T2.6 — Catalogue et descriptions textuelles des cas d'utilisation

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
