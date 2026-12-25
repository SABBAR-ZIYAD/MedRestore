# Validation des Contrats OpenAPI 3.1 et AsyncAPI 3.0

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
