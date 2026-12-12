# Open issues — initial register

This register tracks task and implementation clarification status; EC-01–14 analyzed; see decision register. The authoritative list of implementation clarifications is in [Implementation plan §4](IMPLEMENTATION-PLAN.md#4-explicit-edge-case-closure-register). See [EC-01–EC-14 decisions](EDGE-CASE-REGISTER.md); preserve their existing identifiers.

| Issue | Status | Next owner/task |
|---|---|---|
| Sprint 1 rationale and architecture decision annotations | Closed (documentation) | [P00.02 evidence](../verification/P00.02-REPORT.md) |
| Simplified Sprint 2 textual contract reconciliation | Closed (documentation) | [P00.03 evidence](../verification/P00.03-REPORT.md) |
| BPMN correction and editor verification | Sources/exports locally verified; bpmn.io import pending | [P00.04 report](../verification/P00.04-REPORT.md) |
| UML/ERD/interaction corrections | P00.05 complete locally; P00.06 sources and local previews prepared; native PlantUML syntax/render pending | [P00.06 report](../verification/P00.06-REPORT.md) |
| Machine-readable contracts | Local candidates checked; official conformance pending; EC-12 design selected | [P00.07 report](../verification/P00.07-REPORT.md) |
| EC-01–EC-14 implementation clarifications | 11 design decisions selected; EC-07/10/13 conditional; runtime open | [Register](EDGE-CASE-REGISTER.md) / P01–P09 |
| Requirement-level artifact links and verification status | Local design mapping complete; runtime evidence 0/66 | [Traceability](../design/sprint-02/traceability/REQUIREMENTS-TRACEABILITY.md) / [G00](../verification/G00-ACCEPTANCE.md) |
| Authorized legacy GitHub source access | Superseded: the current [backend handoff](../implementation/BACKEND-HANDOFF.md) abandoned legacy recovery; fresh private backend repository exists | No legacy recovery task |
| Exact dependency pins, source model checkpoints and compatibility | Conditional V10; Java Boot/Cloud pins resolved and six-module scaffold build passed ([version manifest](VERSION-MANIFEST.md)); live integration, infrastructure pins and teammate model evidence pending | P02.03–09 / teammate integration |

For every issue closure, record the evidence, owner, affected contracts and test target. No new scope decision is implied by this register.
