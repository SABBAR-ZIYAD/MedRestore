# Validation des Diagrammes Draw.io, PNG et SVG

- **Total vérifié** : 35 / 35 diagrammes valides (`0` erreur XML, `0` erreur PNG/SVG).
- **Outils** : Parseur XML `xml.etree.ElementTree`, Draw.io Desktop CLI `33.0.9` (`Start-Process -Wait -PassThru`), `Pillow` (vérification PNG et dimensions) et inspection visuelle directe de chaque PNG rendu.

| Fichier `.drawio` | Sommets | Arêtes | Dimensions PNG (px) | Taille PNG (octets) | Taille SVG (octets) | Statut visuel & structurel |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `S1-01-architecture-globale.drawio` | 20 | 17 | 2333 × 1538 | 833,687 | 999,061 | Validé (XML, export CLI et inspection visuelle) |
| `S1-02-acteurs-domaines.drawio` | 11 | 8 | 2593 × 1091 | 620,280 | 707,434 | Validé (XML, export CLI et inspection visuelle) |
| `S1-03-infrastructure-deploiement.drawio` | 17 | 11 | 2133 × 1231 | 582,947 | 658,411 | Validé (XML, export CLI et inspection visuelle) |
| `S1-04-communications-synchrones.drawio` | 9 | 9 | 2993 × 971 | 388,113 | 452,657 | Validé (XML, export CLI et inspection visuelle) |
| `S1-05-communications-asynchrones.drawio` | 17 | 11 | 2623 × 1028 | 471,565 | 546,442 | Validé (XML, export CLI et inspection visuelle) |
| `S1-06-securite-resilience.drawio` | 13 | 3 | 2313 × 1041 | 526,291 | 630,066 | Validé (XML, export CLI et inspection visuelle) |
| `CD-02-asset.drawio` | 24 | 10 | 2483 × 1131 | 705,224 | 877,185 | Validé (XML, export CLI et inspection visuelle) |
| `DB-02-asset.drawio` | 28 | 2 | 1411 × 1329 | 298,118 | 531,337 | Validé (XML, export CLI et inspection visuelle) |
| `IA-02-asset.drawio` | 14 | 9 | 1733 × 871 | 362,114 | 431,170 | Validé (XML, export CLI et inspection visuelle) |
| `UC-02-asset.drawio` | 15 | 10 | 1750 × 1026 | 441,021 | 377,272 | Validé (XML, export CLI et inspection visuelle) |
| `BPMN-01-authentification-session.drawio` | 17 | 12 | 2293 × 991 | 339,070 | 352,707 | Validé (XML, export CLI et inspection visuelle) |
| `BPMN-02-ingestion-stockage-asset.drawio` | 18 | 14 | 2333 × 1001 | 361,615 | 370,242 | Validé (XML, export CLI et inspection visuelle) |
| `BPMN-03-soumission-inference.drawio` | 19 | 15 | 2473 × 871 | 425,769 | 468,272 | Validé (XML, export CLI et inspection visuelle) |
| `BPMN-04-consultation-telechargement.drawio` | 16 | 14 | 2173 × 891 | 330,564 | 345,201 | Validé (XML, export CLI et inspection visuelle) |
| `BPMN-05-reprise-erreurs-retry.drawio` | 14 | 10 | 2393 × 991 | 313,802 | 347,245 | Validé (XML, export CLI et inspection visuelle) |
| `BPMN-06-suppression-expiration.drawio` | 13 | 8 | 2253 × 953 | 301,771 | 304,377 | Validé (XML, export CLI et inspection visuelle) |
| `SD-01-auth-session-refresh-logout.drawio` | 21 | 31 | 3426 × 4069 | 1,070,233 | 1,303,453 | Validé (XML, export CLI et inspection visuelle) |
| `SD-02-upload-validation-stockage.drawio` | 14 | 17 | 4404 × 2247 | 599,337 | 673,095 | Validé (XML, export CLI et inspection visuelle) |
| `SD-03-soumission-inference-succes.drawio` | 8 | 24 | 4495 × 2425 | 798,298 | 985,075 | Validé (XML, export CLI et inspection visuelle) |
| `SD-04-retry-automatique-et-manuel.drawio` | 16 | 19 | 3926 × 2973 | 816,069 | 940,396 | Validé (XML, export CLI et inspection visuelle) |
| `SD-05-consultation-previsualisation-telechargement.drawio` | 13 | 18 | 3236 × 2221 | 608,553 | 733,745 | Validé (XML, export CLI et inspection visuelle) |
| `SD-06-suppression-expiration-et-pannes.drawio` | 22 | 13 | 4509 × 2527 | 717,385 | 725,548 | Validé (XML, export CLI et inspection visuelle) |
| `UC-00-global.drawio` | 21 | 19 | 2164 × 1481 | 656,954 | 432,240 | Validé (XML, export CLI et inspection visuelle) |
| `CD-01-identity.drawio` | 35 | 10 | 2338 × 1151 | 735,101 | 1,036,399 | Validé (XML, export CLI et inspection visuelle) |
| `DB-01-identity.drawio` | 23 | 4 | 1653 × 809 | 219,290 | 395,392 | Validé (XML, export CLI et inspection visuelle) |
| `IA-01-identity.drawio` | 15 | 6 | 1573 × 871 | 342,025 | 405,112 | Validé (XML, export CLI et inspection visuelle) |
| `UC-01-identity.drawio` | 12 | 8 | 1570 × 881 | 263,080 | 207,255 | Validé (XML, export CLI et inspection visuelle) |
| `CD-04-inference.drawio` | 14 | 6 | 2252 × 897 | 491,517 | 607,978 | Validé (XML, export CLI et inspection visuelle) |
| `IA-04-inference.drawio` | 14 | 7 | 1813 × 871 | 385,345 | 452,831 | Validé (XML, export CLI et inspection visuelle) |
| `UC-04-inference.drawio` | 11 | 6 | 1830 × 901 | 370,231 | 339,746 | Validé (XML, export CLI et inspection visuelle) |
| `IA-infrastructure.drawio` | 13 | 6 | 2133 × 681 | 351,036 | 432,116 | Validé (XML, export CLI et inspection visuelle) |
| `CD-03-restoration.drawio` | 20 | 8 | 2393 × 1181 | 610,116 | 747,599 | Validé (XML, export CLI et inspection visuelle) |
| `DB-03-restoration.drawio` | 40 | 3 | 1333 × 1433 | 417,774 | 771,254 | Validé (XML, export CLI et inspection visuelle) |
| `IA-03-restoration.drawio` | 14 | 8 | 1733 × 871 | 355,368 | 414,264 | Validé (XML, export CLI et inspection visuelle) |
| `UC-03-restoration.drawio` | 13 | 9 | 1750 × 961 | 412,584 | 359,771 | Validé (XML, export CLI et inspection visuelle) |
