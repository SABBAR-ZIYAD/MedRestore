"""
Generateur des rapports academiques MedRestore (Markdown + HTML Jinja2 + PDF Playwright + Validation PyMuPDF/pypdf).
"""
from __future__ import annotations

import html as html_lib
import json
import pathlib
import re
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone

import jinja2
import pymupdf
from pypdf import PdfReader
from playwright.sync_api import sync_playwright

BASE = pathlib.Path(__file__).resolve().parents[2]  # docs/academic-deliverables
REPO_ROOT = BASE.parents[1]
TPL_DIR = BASE / "report-generation" / "templates"
CSS_FILE = BASE / "report-generation" / "styles" / "academic-report.css"
OUT_VAL = BASE / "validation" / "pdf-validation.md"
SCRATCH_HTML = pathlib.Path(r"C:\Users\PC\.gemini\antigravity\brain\af93575b-d59d-4da7-9a0d-f00e1294bd5b\scratch\reports_html")


def git_info() -> tuple[str, str]:
    branch = subprocess.check_output(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    sha = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    return branch, sha


def find_svg(diag_id: str) -> pathlib.Path:
    matches = sorted(BASE.rglob(f"{diag_id}*.svg"))
    if not matches:
        raise FileNotFoundError(f"SVG not found for {diag_id}")
    return matches[0]


def inline_md(text: str) -> str:
    # Extract inline code spans first so *, _ inside paths like /api/admin/** never break bold/italic
    code_tokens: list[str] = []
    def _stash_code(m: re.Match) -> str:
        code_tokens.append(f"<code>{html_lib.escape(m.group(1), quote=False)}</code>")
        return f"\x00CODE{len(code_tokens) - 1}\x00"

    s = re.sub(r"`([^`]+)`", _stash_code, text)
    s = html_lib.escape(s, quote=False)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"<strong>\1</strong>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
    for idx, tok in enumerate(code_tokens):
        s = s.replace(f"\x00CODE{idx}\x00", tok)
    return s


def read_doc_body(rel_path: str, strip_h1: bool = True) -> str:
    txt = (BASE / rel_path).read_text(encoding="utf-8")
    lines = txt.splitlines()
    if strip_h1 and lines and lines[0].startswith("# "):
        lines = lines[1:]
    return "\n".join(lines).strip()


def md_to_html(md_text: str, ch_idx: int, table_counter: list[int], table_index: list[dict], ch_label: str) -> str:
    lines = md_text.splitlines()
    out: list[str] = []
    i = 0
    in_code = False
    code_buf: list[str] = []
    last_heading = ch_label

    def flush_para(buf: list[str]):
        if buf:
            out.append(f"<p>{inline_md(' '.join(buf))}</p>")
            buf.clear()

    para: list[str] = []
    while i < len(lines):
        ln = lines[i]
        stripped = ln.strip()

        if stripped.startswith("```"):
            flush_para(para)
            if not in_code:
                in_code = True
                code_buf = []
            else:
                in_code = False
                out.append(f"<pre><code>{html_lib.escape(chr(10).join(code_buf))}</code></pre>")
            i += 1
            continue
        if in_code:
            code_buf.append(ln)
            i += 1
            continue

        if not stripped:
            flush_para(para)
            i += 1
            continue

        # Headings
        if stripped.startswith("### "):
            flush_para(para)
            last_heading = stripped[4:].strip()
            out.append(f"<h3>{inline_md(last_heading)}</h3>")
            i += 1
            continue
        if stripped.startswith("## "):
            flush_para(para)
            last_heading = stripped[3:].strip()
            out.append(f"<h2>{inline_md(last_heading)}</h2>")
            i += 1
            continue
        if stripped.startswith("# "):
            flush_para(para)
            last_heading = stripped[2:].strip()
            out.append(f"<h2>{inline_md(last_heading)}</h2>")
            i += 1
            continue

        # Blockquote
        if stripped.startswith("> "):
            flush_para(para)
            q_lines = []
            while i < len(lines) and lines[i].strip().startswith("> "):
                part = re.sub(r"^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*", "", lines[i].strip()[2:])
                if part:
                    q_lines.append(part)
                i += 1
            raw_q = " ".join(q_lines)
            css = "callout-warn" if any(w in raw_q.lower() for w in ("écart", "gap", "attention", "non implémenté", "divergence")) else "callout-info"
            out.append(f'<div class="callout {css}">{inline_md(raw_q)}</div>')
            continue

        # Table
        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip()):
            flush_para(para)
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            table_counter[0] += 1
            t_num = f"{ch_idx}.{table_counter[0]}"
            clean_cap = re.sub(r"^[0-9.]+\s*", "", last_heading)
            cap_html = inline_md(clean_cap)
            table_index.append({"num": t_num, "caption": clean_cap, "caption_html": cap_html, "chapter": ch_label})
            out.append('<div class="data-table-wrap">')
            out.append(f'<div class="table-caption">Tableau {t_num} — {cap_html}</div>')
            out.append('<table class="data-table"><thead><tr>' + "".join(f"<th>{inline_md(h)}</th>" for h in headers) + "</tr></thead><tbody>")
            for r in rows:
                padded = (r + [""] * len(headers))[:len(headers)]
                out.append("<tr>" + "".join(f"<td>{inline_md(c)}</td>" for c in padded) + "</tr>")
            out.append("</tbody></table></div>")
            continue

        # Bullet / numbered lists
        if re.match(r"^([-*]|\d+\.)\s+", stripped):
            flush_para(para)
            is_ol = bool(re.match(r"^\d+\.\s+", stripped))
            tag = "ol" if is_ol else "ul"
            out.append(f"<{tag}>")
            while i < len(lines):
                s2 = lines[i].strip()
                m = re.match(r"^(?:[-*]|\d+\.)\s+(.*)$", s2)
                if m:
                    out.append(f"<li>{inline_md(m.group(1))}</li>")
                    i += 1
                elif lines[i].startswith("  ") and s2:
                    # sub-bullet or continuation
                    sub = re.sub(r"^[-*]\s+", " — ", s2)
                    out[-1] = out[-1][:-5] + f"<br>{inline_md(sub)}</li>"
                    i += 1
                else:
                    break
            out.append(f"</{tag}>")
            continue

        para.append(stripped)
        i += 1

    flush_para(para)
    return "\n".join(out)


@dataclass
class ChapterSpec:
    title: str
    md_sources: list[str] = field(default_factory=list)
    extra_md: str = ""
    inline_figures: list[tuple[str, str]] = field(default_factory=list)  # (diag_id, caption)
    landscape_figures: list[tuple[str, str, str]] = field(default_factory=list)  # (diag_id, caption, note)
    toc_part: str = ""


def build_sprint1_chapters() -> list[ChapterSpec]:
    return [
        ChapterSpec(
            title="Chapitre 1 — Introduction, Exigences Fonctionnelles et Non Fonctionnelles (T1.1)",
            toc_part="Partie I — Architecture Microservices (Sprint 1 : T1.1–T1.14)",
            md_sources=["sprint-01/documentation/requirements.md"],
        ),
        ChapterSpec(
            title="Chapitre 2 — Acteurs, Domaines Métier et Décomposition Microservices (T1.2–T1.4)",
            md_sources=["sprint-01/documentation/actors.md", "sprint-01/documentation/business-domains.md"],
            landscape_figures=[("S1-02", "Acteurs du système, domaines métier et frontières de responsabilité",
                                "L'acteur Administrateur (ROLE_ADMIN) est préparé au niveau du Gateway sans contrôleur actif dans identity-service.")],
        ),
        ChapterSpec(
            title="Chapitre 3 — Fiches Descriptives des Microservices et Infrastructure (T1.5)",
            md_sources=["sprint-01/documentation/microservices-description.md"],
            landscape_figures=[("S1-03", "Architecture d'infrastructure, conteneurisation Docker Compose et isolation réseau",
                                "Cinq réseaux Docker distincts (edge public + quatre réseaux internal) assurent la ségrégation des flux.")],
        ),
        ChapterSpec(
            title="Chapitre 4 — Technologies, Persistance et Matrices de Communication (T1.6–T1.8)",
            md_sources=["sprint-01/documentation/technologies-databases.md", "sprint-01/documentation/communication-matrix.md"],
            landscape_figures=[
                ("S1-04", "Matrice visuelle des communications synchrones HTTP/REST et JWT/X-Service-Token", ""),
                ("S1-05", "Topologie asynchrone RabbitMQ 4.3.8, files quorum, outbox et file morte (DLQ)", ""),
            ],
        ),
        ChapterSpec(
            title="Chapitre 5 — Sécurité, Résilience, Observabilité et Justifications (T1.9–T1.14)",
            md_sources=[
                "sprint-01/documentation/security.md",
                "sprint-01/documentation/resilience-monitoring.md",
                "sprint-01/documentation/architecture-justification.md",
            ],
            landscape_figures=[
                ("S1-06", "Architecture de sécurité en profondeur (TLS, RS256, CSRF HMAC, S3 privé) et résilience", ""),
                ("S1-01", "Diagramme d'architecture microservices globale MedRestore",
                 "Architecture vérifiée : Java 21 / Spring Boot 4.1.3 / Python PyTorch / PostgreSQL 17 / RabbitMQ 4.3.8 / SeaweedFS 4.57."),
            ],
        ),
    ]


def build_sprint2_chapters(part_prefix: bool = False) -> list[ChapterSpec]:
    part = "Partie II — Conception Détaillée (Sprint 2 : T2.1–T2.15)" if part_prefix else "Conception Détaillée — Livrables T2.1–T2.15"
    return [
        ChapterSpec(
            title="Chapitre 6 — Processus Métier Principaux et Modèles BPMN 2.0 (T2.1–T2.2)" if part_prefix else "Chapitre 1 — Processus Métier Principaux et Modèles BPMN 2.0 (T2.1–T2.2)",
            toc_part=part,
            md_sources=["sprint-02/bpmn/README.md"],
            landscape_figures=[
                ("BPMN-01", "BPMN-01 — Authentification RS256, validation de session, refresh et déconnexion", "Correspond au modèle XML `BPMN-01-authentification-session.bpmn`."),
                ("BPMN-02", "BPMN-02 — Ingestion d'image, validation EXIF 1–8 et stockage compensé SeaweedFS", "Inclut le chemin de compensation S3 en cas d'échec JDBC."),
                ("BPMN-03", "BPMN-03 — Soumission de restauration, outbox transactionnel et inférence PyTorch", "Montre la publication différée et l'acquittement manuel QoS=1."),
                ("BPMN-04", "BPMN-04 — Suivi de statut par polling, autorisation officielle et restitution binaire", "Contrôle fail-closed via `/internal/restorations/{jobId}/result-authorization`."),
                ("BPMN-05", "BPMN-05 — Gestion des pannes, délai 60 s, backoff automatique 5 s / 15 s et retry manuel", ""),
                ("BPMN-06", "BPMN-06 — Suppression manuelle, expiration automatique 24 h et propagation assetGone", ""),
            ],
        ),
        ChapterSpec(
            title="Chapitre 7 — Cas d'Utilisation UML (Global et Microservices) (T2.3–T2.5)" if part_prefix else "Chapitre 2 — Cas d'Utilisation UML (Global et Microservices) (T2.3–T2.5)",
            md_sources=["sprint-02/global/use-cases-catalogue.md"],
            landscape_figures=[
                ("UC-00", "Diagramme de cas d'utilisation UML global du système MedRestore", ""),
                ("UC-01", "Cas d'utilisation UML — Identity Service (:8081)", ""),
                ("UC-02", "Cas d'utilisation UML — Asset Service (:8082)", ""),
                ("UC-03", "Cas d'utilisation UML — Restoration Service (:8083)", ""),
                ("UC-04", "Cas d'utilisation UML — Inference Service Python (:8000)", ""),
            ],
        ),
        ChapterSpec(
            title="Chapitre 8 — Conception Statique : Diagrammes de Classes UML (T2.6)" if part_prefix else "Chapitre 3 — Conception Statique : Diagrammes de Classes UML (T2.6)",
            extra_md=(
                "Les services Java n'utilisent ni JPA/Hibernate ni module de domaine partagé : "
                "chaque diagramme modélise les contrôleurs, services, workers `@Scheduled`, dépôts `JdbcTemplate` "
                "et `record`s Java réels vérifiés dans le code source. Le diagramme `CD-04` modélise fidèlement "
                "les classes et modules Python de `inference-service`."
            ),
            landscape_figures=[
                ("CD-01", "Diagramme de classes UML — Identity Service (`ma.medrestore.identity`)", ""),
                ("CD-02", "Diagramme de classes UML — Asset Service (`ma.medrestore.asset`)", ""),
                ("CD-03", "Diagramme de classes UML — Restoration Service (`ma.medrestore.restoration`)", ""),
                ("CD-04", "Diagramme de classes UML — Inference Service (`inference_service` & `medrestore`)", ""),
            ],
        ),
        ChapterSpec(
            title="Chapitre 9 — Conception Dynamique : Diagrammes de Séquence UML (T2.7)" if part_prefix else "Chapitre 4 — Conception Dynamique : Diagrammes de Séquence UML (T2.7)",
            md_sources=["sprint-02/global/sequence-catalogue.md"],
            landscape_figures=[
                ("SD-01", "Séquence UML — Authentification, validation session Gateway, refresh CSRF HMAC et logout", ""),
                ("SD-02", "Séquence UML — Upload multipart, validation EXIF, stockage S3 et compensation DB", ""),
                ("SD-03", "Séquence UML — Soumission, réservation source, outbox et inférence réussie", ""),
                ("SD-04", "Séquence UML — Timeout 60 s (`spawn`), reprises 5 s / 15 s et retry manuel", ""),
                ("SD-05", "Séquence UML — Polling statut 2 s, autorisation officielle fail-closed et preview/download", ""),
                ("SD-06", "Séquence UML — Suppression asynchrone, purge SeaweedFS, expiration 24 h et `assetGone`", ""),
            ],
        ),
        ChapterSpec(
            title="Chapitre 10 — Modèles de Données (ERD PostgreSQL 17) (T2.8)" if part_prefix else "Chapitre 5 — Modèles de Données (ERD PostgreSQL 17) (T2.8)",
            md_sources=[
                "sprint-02/global/data-dictionary.md",
                "sprint-02/identity-service/data-model.md",
                "sprint-02/asset-service/data-model.md",
                "sprint-02/restoration-service/data-model.md",
                "sprint-02/inference-service/data-model.md",
            ],
            inline_figures=[
                ("DB-01", "Modèle physique de données (ERD) — `identity_db` (5 tables)"),
                ("DB-02", "Modèle physique de données (ERD) — `asset_db` (3 tables, migrations V1–V4)"),
                ("DB-03", "Modèle physique de données (ERD) — `restoration_db` (4 tables, migrations V1–V2)"),
            ],
        ),
        ChapterSpec(
            title="Chapitre 11 — Contrats d'Interfaces REST (OpenAPI 3.1) et Événements (AsyncAPI 3.0) (T2.9–T2.10)" if part_prefix else "Chapitre 6 — Contrats d'Interfaces REST (OpenAPI 3.1) et Événements (AsyncAPI 3.0) (T2.9–T2.10)",
            md_sources=[
                "contracts/README.md",
                "sprint-02/identity-service/rest-api-catalogue.md",
                "sprint-02/identity-service/event-catalogue.md",
                "sprint-02/asset-service/rest-api-catalogue.md",
                "sprint-02/asset-service/event-catalogue.md",
                "sprint-02/restoration-service/rest-api-catalogue.md",
                "sprint-02/restoration-service/event-catalogue.md",
                "sprint-02/inference-service/rest-api-catalogue.md",
                "sprint-02/inference-service/event-catalogue.md",
            ],
        ),
        ChapterSpec(
            title="Chapitre 12 — Architectures Internes, Cohérence et Cas N/A (T2.11–T2.15)" if part_prefix else "Chapitre 7 — Architectures Internes, Cohérence et Cas N/A (T2.11–T2.15)",
            md_sources=[
                "sprint-02/identity-service/internal-architecture.md",
                "sprint-02/asset-service/internal-architecture.md",
                "sprint-02/restoration-service/internal-architecture.md",
                "sprint-02/inference-service/internal-architecture.md",
                "sprint-02/infrastructure/internal-architecture.md",
                "sprint-02/README.md",
            ],
            landscape_figures=[
                ("IA-01", "Architecture interne en couches — Identity Service (`:8081`)", ""),
                ("IA-02", "Architecture interne en couches — Asset Service (`:8082`)", ""),
                ("IA-03", "Architecture interne en couches — Restoration Service (`:8083`)", ""),
                ("IA-04", "Architecture interne modulaire Python — Inference Service (`:8000`)", ""),
                ("IA-infrastructure", "Architecture interne — Infrastructure (Nginx, Gateway WebFlux, Eureka, Config Server)", ""),
            ],
        ),
    ]


def build_validation_chapters() -> list[ChapterSpec]:
    return [
        ChapterSpec(
            title="Chapitre 13 — Validation Technique, Traçabilité (29/29) et Audit Critique",
            toc_part="Partie III — Validation, Cohérence et Bilan Académique",
            md_sources=[
                "validation/consistency-validation.md",
                "validation/diagram-validation.md",
                "validation/bpmn-validation.md",
                "validation/contract-validation.md",
                "TRACEABILITY-MATRIX.md",
            ],
            extra_md=(
                "## Conclusion générale\n\n"
                "La reconstruction complète de la documentation académique de **MedRestore** confirme la solidité "
                "architecturale de la séparation en microservices métier (`identity-service`, `asset-service`, "
                "`restoration-service`, `inference-service`) autour d'un outbox transactionnel sans verrou distribué, "
                "d'un stockage S3 privé strictement isolé et d'une exécution PyTorch confinée par sous-processus. "
                "Les écarts documentaires identifiés (préfixe `/api` conservé au Gateway, corps vide sur `DELETE /api/assets/{id}`, "
                "absence de contrôleur `/api/admin/**`, de rate-limiting `429`, et de métriques Prometheus/Jaeger) sont "
                "explicitement tracés afin de préserver une fidélité totale au code vérifié."
            ),
        )
    ]


def render_report(
    report_code: str,
    title: str,
    subtitle: str,
    badge: str,
    scope_label: str,
    requirements_count: str,
    chapters: list[ChapterSpec],
    out_md: pathlib.Path,
    out_pdf: pathlib.Path,
    branch: str,
    sha: str,
    now_str: str,
):
    toc_entries: list[dict] = []
    figure_index: list[dict] = []
    table_index: list[dict] = []
    blocks: list[dict] = []
    md_parts: list[str] = [
        f"# {title}",
        "",
        f"> **{subtitle}**",
        f"> Branche Git : `{branch}` (`{sha}`) — Généré le {now_str}",
        "",
    ]

    for ch_i, ch in enumerate(chapters, start=1):
        ch_fig_counter = 0
        if ch.toc_part:
            toc_entries.append({"css_class": "toc-part", "label": ch.toc_part, "ref": ""})
        toc_entries.append({"css_class": "toc-ch", "label": ch.title, "ref": f"Ch. {ch_i}"})

        # Compose Markdown content
        combined_md = "\n\n".join(
            [read_doc_body(src) for src in ch.md_sources] + ([ch.extra_md] if ch.extra_md else [])
        )
        t_counter = [0]
        ch_html = md_to_html(combined_md, ch_i, t_counter, table_index, f"Ch. {ch_i}")

        md_parts.append(f"\n---\n\n# {ch.title}\n\n{combined_md}\n")

        # Inline portrait figures
        for diag_id, caption in ch.inline_figures:
            ch_fig_counter += 1
            fnum = f"{ch_i}.{ch_fig_counter}"
            svg_path = find_svg(diag_id)
            rel_svg = pathlib.Path(svg_path).as_posix()
            cap_html = inline_md(caption)
            ch_html += (
                f'<div class="figure-card">'
                f'<img src="{svg_path.resolve().as_uri()}" alt="Figure {fnum}">'
                f'<div class="figure-caption">Figure {fnum} — {cap_html} (<code>{diag_id}</code>)</div>'
                f"</div>"
            )
            figure_index.append({"num": fnum, "caption": caption, "caption_html": cap_html, "diag_id": diag_id})
            md_parts.append(f"\n**Figure {fnum} — {caption}** (`{diag_id}` : `{rel_svg}`)\n")

        blocks.append({"kind": "chapter", "title": ch.title, "html": ch_html, "page_break": ch_i > 1, "landscape": False})

        # Landscape figures
        for diag_id, caption, note in ch.landscape_figures:
            ch_fig_counter += 1
            fnum = f"{ch_i}.{ch_fig_counter}"
            svg_path = find_svg(diag_id)
            cap_html = inline_md(caption)
            figure_index.append({"num": fnum, "caption": caption, "caption_html": cap_html, "diag_id": diag_id})
            toc_entries.append({"css_class": "toc-sub", "label": f"Figure {fnum} — {cap_html}", "ref": diag_id})
            blocks.append({
                "kind": "landscape_figure",
                "num": fnum,
                "diag_id": diag_id,
                "caption": cap_html,
                "notes": inline_md(note) if note else "",
                "svg_uri": svg_path.resolve().as_uri(),
                "heading": "",
            })
            md_parts.append(f"\n**Figure {fnum} — {caption}** (`{diag_id}` : `{svg_path.as_posix()}`)\n")

    # Write editable Markdown report
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(md_parts), encoding="utf-8")

    # Render HTML with Jinja2
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(str(TPL_DIR)), autoescape=False)
    tpl = env.get_template("report.html.j2")
    html_out = tpl.render(
        title=title,
        subtitle=subtitle,
        badge=badge,
        scope_label=scope_label,
        requirements_count=requirements_count,
        report_code=report_code,
        git_branch=branch,
        git_sha=sha,
        generated_date=now_str,
        css_uri=CSS_FILE.resolve().as_uri(),
        toc_entries=toc_entries,
        figure_index=figure_index,
        table_index=table_index,
        blocks=blocks,
    )
    SCRATCH_HTML.mkdir(parents=True, exist_ok=True)
    html_path = SCRATCH_HTML / f"{report_code}.html"
    html_path.write_text(html_out, encoding="utf-8")

    # Export PDF via Playwright Chromium (loaded via file:// URI so vector SVGs render properly)
    header_tpl = (
        '<div style="width:100%;font-size:7.5pt;color:#64748B;font-family:Segoe UI,Arial,sans-serif;'
        'padding:0 16mm;display:flex;justify-content:space-between;border-bottom:0.5pt solid #E2E8F0;padding-bottom:2px;">'
        f'<span>MedRestore — {html_lib.escape(report_code)}</span>'
        '<span>Architecture &amp; Conception Microservices</span></div>'
    )
    footer_tpl = (
        '<div style="width:100%;font-size:7.5pt;color:#64748B;font-family:Segoe UI,Arial,sans-serif;'
        'padding:0 16mm;display:flex;justify-content:space-between;border-top:0.5pt solid #E2E8F0;padding-top:2px;">'
        f'<span>Révision {html_lib.escape(sha)}</span>'
        '<span>Page <span class="pageNumber"></span> / <span class="totalPages"></span></span></div>'
    )
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(html_path.resolve().as_uri(), wait_until="networkidle")
        page.pdf(
            path=str(out_pdf),
            prefer_css_page_size=True,
            print_background=True,
            display_header_footer=True,
            header_template=header_tpl,
            footer_template=footer_tpl,
        )
        browser.close()

    return len(figure_index), len(table_index)


def validate_pdf(pdf_path: pathlib.Path, sample_tag: str) -> dict:
    reader = PdfReader(str(pdf_path))
    doc = pymupdf.open(str(pdf_path))
    blank_pages = []
    portrait_cnt = 0
    landscape_cnt = 0
    total_chars = 0
    total_images = 0

    for idx, pg in enumerate(doc):
        rect = pg.rect
        if rect.width > rect.height:
            landscape_cnt += 1
        else:
            portrait_cnt += 1
        txt = pg.get_text("text").strip()
        imgs = pg.get_images(full=True)
        total_chars += len(txt)
        total_images += len(imgs)
        # Render cover (0), TOC (1), and first landscape/content page for visual inspection
        if len(txt) < 15 and len(imgs) == 0 and len(pg.get_drawings()) < 3:
            blank_pages.append(idx + 1)

    sample_dir = SCRATCH_HTML / "pdf_samples"
    sample_dir.mkdir(parents=True, exist_ok=True)
    # Render 3 representative pages (page 1 cover, page 2 toc, page 5 content/figure)
    rendered = []
    for pno in sorted({0, 1, min(4, len(doc) - 1), len(doc) - 1}):
        out_img = sample_dir / f"{sample_tag}_p{pno + 1}.png"
        doc[pno].get_pixmap(dpi=120).save(str(out_img))
        rendered.append(str(out_img))

    return {
        "file": pdf_path.name,
        "size_bytes": pdf_path.stat().st_size,
        "pypdf_pages": len(reader.pages),
        "pymupdf_pages": len(doc),
        "portrait_pages": portrait_cnt,
        "landscape_pages": landscape_cnt,
        "blank_pages": blank_pages,
        "total_chars": total_chars,
        "sample_pngs": rendered,
    }


def main():
    branch, sha = git_info()
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    reports = [
        (
            "Rapport-Sprint-01",
            "MedRestore — Rapport d'Architecture Microservices (Sprint 1)",
            "Exigences, Domaines Métier, Topologies Synchrones/Asynchrones, Sécurité et Justifications Architecture (T1.1–T1.14)",
            "Sprint 1 — Architecture Microservices",
            "Exigences T1.1 à T1.14 (Sprint 1)",
            "14 exigences Sprint 1",
            build_sprint1_chapters(),
            BASE / "sprint-01" / "Rapport-Sprint-01.md",
            BASE / "sprint-01" / "Rapport-Sprint-01.pdf",
        ),
        (
            "Rapport-Sprint-02",
            "MedRestore — Rapport de Conception Détaillée (Sprint 2)",
            "Processus BPMN 2.0, Cas d'Utilisation, Classes UML, Séquences, ERD PostgreSQL 17 et Contrats OpenAPI/AsyncAPI (T2.1–T2.15)",
            "Sprint 2 — Conception Détaillée",
            "Exigences T2.1 à T2.15 (Sprint 2)",
            "15 exigences Sprint 2",
            build_sprint2_chapters(part_prefix=False),
            BASE / "sprint-02" / "Rapport-Sprint-02.md",
            BASE / "sprint-02" / "Rapport-Sprint-02.pdf",
        ),
        (
            "Rapport-Complet-MedRestore",
            "MedRestore — Dossier Complet d'Architecture et Conception Microservices",
            "Consolidation Intégrale Sprints 1 & 2, Modèles BPMN/UML/ERD, Contrats Formels et Validation Code Source (T1.1–T2.15)",
            "Dossier Académique Consolidé",
            "Exigences T1.1 à T2.15 (29 tâches complètes)",
            "29 exigences (14 Sprint 1 + 15 Sprint 2)",
            build_sprint1_chapters() + build_sprint2_chapters(part_prefix=True) + build_validation_chapters(),
            BASE / "Rapport-Complet-MedRestore.md",
            BASE / "Rapport-Complet-MedRestore.pdf",
        ),
    ]

    val_rows = []
    sample_summary = {}
    for code, title, sub, badge, scope, req_cnt, chs, out_md, out_pdf in reports:
        n_fig, n_tbl = render_report(code, title, sub, badge, scope, req_cnt, chs, out_md, out_pdf, branch, sha, now_str)
        stats = validate_pdf(out_pdf, code)
        stats["figures"] = n_fig
        stats["tables"] = n_tbl
        val_rows.append(stats)
        sample_summary[code] = stats
        print(f"OK {code}: {stats['pymupdf_pages']} pages (P:{stats['portrait_pages']} L:{stats['landscape_pages']}), "
              f"{n_fig} figs, {n_tbl} tables, blanks={stats['blank_pages']}, size={stats['size_bytes']}B")

    # Write validation/pdf-validation.md
    vlines = [
        "# Validation des Rapports Académiques PDF (PyMuPDF & pypdf)",
        "",
        f"- **Date de vérification** : {now_str}",
        "- **Pipeline** : Markdown source → Jinja2 (`report.html.j2`) → CSS A4 Print (`academic-report.css`) → Playwright Chromium (`prefer_css_page_size=True`, SVG vectoriels) → Contrôle double `PyMuPDF` + `pypdf`.",
        "",
        "| Rapport PDF | Pages totales (P / L) | Figures | Tableaux | Pages blanches | Caractères extraits | Taille (octets) | Statut |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for s in val_rows:
        st = "Validé" if not s["blank_pages"] and s["pymupdf_pages"] == s["pypdf_pages"] and s["total_chars"] > 5000 else "Alerte"
        vlines.append(
            f"| `{s['file']}` | {s['pymupdf_pages']} ({s['portrait_pages']}P / {s['landscape_pages']}L) | "
            f"{s['figures']} | {s['tables']} | {len(s['blank_pages'])} | {s['total_chars']:,} | {s['size_bytes']:,} | {st} |"
        )
    OUT_VAL.write_text("\n".join(vlines) + "\n", encoding="utf-8")
    (SCRATCH_HTML / "pdf_validation.json").write_text(json.dumps(sample_summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
