# Modèle de Données — Inference Service (`:8000`)

## Statut : Non applicable pour base de données relationnelle (justifié techniquement)

`inference-service` est un **composant *stateless*** sans PostgreSQL, SQLite ni moteur de persistance propre :
- Il ne figure pas dans `infrastructure/postgres/init/10-create-databases.sh` (`identity_db`, `asset_db`, `restoration_db` uniquement).
- Tout état durable de job ou d'actif réside respectivement dans `restoration_db` et `asset_db` / SeaweedFS S3.

### Artefacts de configuration statiques lus (en lecture seule)

- **`manifest.json`** (`ModelManifest`) : liste JSON vérifiée au démarrage contenant exactement `{ model, version, checkpoint, sha256 }` pour au moins `DNCNN` et `LIGHT_UNET`. Chaque fichier `.pt` est validé par empreinte SHA-256 puis chargé via `torch.load(..., map_location='cpu', weights_only=True)` en contrôlant `model_name`, `state_dict` et `image_size` (`4..4096`, multiple de `4`).
- **Volume `/models`** (monté en lecture seule dans `compose.yaml`) : contient les checkpoints PyTorch (`best_model.pt`) et optionnellement les fichiers `config.yaml` consultés par `Catalog`.
