# Validation des Rapports Académiques PDF (PyMuPDF & pypdf)

- **Date de vérification** : 2026-12-25 12:13 UTC
- **Pipeline** : Markdown source → Jinja2 (`report.html.j2`) → CSS A4 Print (`academic-report.css`) → Playwright Chromium (`prefer_css_page_size=True`, SVG vectoriels) → Contrôle double `PyMuPDF` + `pypdf`.

| Rapport PDF | Pages totales (P / L) | Figures | Tableaux | Pages blanches | Caractères extraits | Taille (octets) | Statut |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `Rapport-Sprint-01.pdf` | 22 (16P / 6L) | 6 | 21 | 0 | 85,560 | 932,384 | Validé |
| `Rapport-Sprint-02.pdf` | 48 (22P / 26L) | 29 | 38 | 0 | 107,431 | 1,561,302 | Validé |
| `Rapport-Complet-MedRestore.pdf` | 73 (41P / 32L) | 35 | 65 | 0 | 215,089 | 2,462,031 | Validé |
