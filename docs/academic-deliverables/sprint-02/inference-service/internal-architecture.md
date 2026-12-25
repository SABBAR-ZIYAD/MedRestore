# Architecture Interne — Inference Service Python (`:8000`)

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
