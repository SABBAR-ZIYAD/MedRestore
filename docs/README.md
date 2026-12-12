# MedRestore — Documentation workspace

**Status:** P00.01–P00.03 complete in this local package; P00.04 BPMN sources/exports revised and locally checked; editor import pending; P00.05 diagram reconciliation locally complete; P00.06 canonical sources and local previews prepared; native PlantUML rendering pending; P00.07–P00.08 contracts and edge-case decisions prepared and locally checked; P00.09 completes individual traceability and local audit. G00 is open pending formal/tool and conditional evidence. Design decisions V01–V12 approved, with V10 conditional on verification. No application source code, migrations or runtime tests are claimed as implemented.

## Start here

1. [Implementation baseline](decisions/IMPLEMENTATION-BASELINE.md) — consolidated approved decisions, architecture and implementation clarifications.
2. [Implementation plan](decisions/IMPLEMENTATION-PLAN.md) — phase gates, 77 tasks, acceptance criteria and traceability.
3. [Academic assignment](design/assignment/Taches%20Projet%20MS.pdf) — original 29-task brief.
4. [Design index](design/README.md) — active Sprint 1 and simplified Sprint 2, diagrams and editable sources.
5. [Progress](verification/PROGRESS.md) — working task status; the plan records original planned tasks; progress records current evidence.
6. [P00.01 verification report](verification/P00.01-REPORT.md) — integrity evidence.
7. [P00.02 verification report](verification/P00.02-REPORT.md) — Sprint 1 architecture reconciliation and task/deliverable index.

## Authority and conflict handling

- Explicit approved V01–V12 decisions, then the implementation baseline, take precedence over older technical annotations.
- Use the active simplified Sprint 2 catalogues for details not superseded, while preserving Sprint 1 requirements and business rules. Sprint 1 architecture reconciled in P00.02; simplified Sprint 2 textual contracts reconciled in P00.03; BPMN updated in P00.04 (editor import pending); UML/ERD and component/communication diagrams reconciled in P00.05; P00.06 formal sequence sources prepared (native verification pending); schema contract candidates prepared P00.07; edge-case design decisions selected P00.08; individual traceability finalized P00.09.
- The advanced Sprint 2 design is archived and non-authoritative. Do not implement its extra mechanisms by default.
- Record unresolved conflicts in [OPEN-ISSUES.md](decisions/OPEN-ISSUES.md). No guessed model paths, versions or test results.

## Folder guide

| Path | Purpose | Status |
|---|---|---|
| `design/assignment/` | Original assignment PDF | Preserved |
| `design/sprint-01/` | Validated architecture v1.1 and editable/rendered diagrams | Updated P00.02 |
| `design/sprint-02/` | Active simplified design inputs, catalogues, traceability, diagrams | Revision 1.1 text; BPMN revision 1.2 locally checked; P00.05 diagrams locally reconciled; sequence sources/previews prepared; native rendering pending; traceability finalized |
| `design/archive/` | Advanced reference, original archive files and original index | Preserved; not authoritative |
| `decisions/` | Approved baseline, implementation plan, issue register and ADR area | Baseline and plan preserved |
| `contracts/` | OpenAPI, AsyncAPI and JSON Schema contracts | Local candidates; official validators pending |
| `verification/` | Evidence, inventories and progress | P00.01–P00.09 local evidence present |
| `runbooks/` | Future setup, recovery and demo instructions | Reserved |

Open the extracted `docs/` folder in VS Code and use Markdown Preview (`Ctrl+Shift+V`). Diagrams and source directories retain their original internal relative layout. To integrate with Git, inspect the existing repository first and merge this `docs/` directory without overwriting unrelated work. No Git operation is included here.

[P00.03 verification report](verification/P00.03-REPORT.md) — active Sprint 2 textual reconciliation.

[P00.04 verification report](verification/P00.04-REPORT.md) — BPMN source and export reconciliation, local checks, editor-import limitation.

[P00.05 verification report](verification/P00.05-REPORT.md) — 17 diagrams and communication matrix.

[P00.06 verification report](verification/P00.06-REPORT.md) — 12 canonical PlantUML sources and preview checks; native render pending.

[P00.07 verification report](verification/P00.07-REPORT.md) — contract coverage and local schema checks.

[P00.08 edge-case register](decisions/EDGE-CASE-REGISTER.md) — selected rules supplement the baseline; conditional verification gates remain. [P00.08 report](verification/P00.08-REPORT.md).

[P00.09 report](verification/P00.09-REPORT.md) · [G00 acceptance](verification/G00-ACCEPTANCE.md) · [Academic task coverage](verification/ACADEMIC-TASK-COVERAGE.md) · [66-requirement matrix](design/sprint-02/traceability/REQUIREMENTS-TRACEABILITY.md).
