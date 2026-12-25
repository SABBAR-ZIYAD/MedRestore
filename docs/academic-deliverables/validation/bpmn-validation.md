# Validation des Modèles BPMN 2.0 (`.bpmn`) et Correspondance `.drawio`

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
