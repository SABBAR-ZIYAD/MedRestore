# G00 external validation runbook

Execute in a trusted developer environment after extracting the current ZIP. Pin and record validator versions, OS, command, date, exit code, log and artifact hash. Keep original sources and historical previews; if a formal check fails, correct source, regenerate exports, rerun all affected checks and record the change. The commands below are proposed, not executed during P00.09.

## BPMN

Import each `docs/design/sprint-02/sources/bpmn/*.bpmn` into the bpmn.io modeler, confirm readable pools/lanes/edges and no import errors; save screenshots or import logs. Acquire official OMG BPMN 2.0 XSDs including referenced dependencies from a trusted source; validate each XML using `xmllint --noout --schema /path/to/BPMN20.xsd FILE.bpmn` (ensure schema imports resolve). A successful import alone is not schema proof.

## PlantUML

From the PlantUML source directory, with a pinned trusted renderer, run `plantuml -checkonly SD-*.puml`, `plantuml -tsvg SD-*.puml`, `plantuml -tpng SD-*.puml`. Inspect all twelve native renders; store exports in the matching sequence diagrams directory only after verification. Capture version and logs. Locally shipped previews are not native PlantUML renders.

## OpenAPI and AsyncAPI

With a pinned OpenAPI 3.1-capable validator installed (for example openapi-spec-validator), validate each of four YAMLs with `openapi-spec-validator FILE.yaml`. With a pinned AsyncAPI 3.0-capable CLI run `asyncapi validate docs/contracts/asyncapi/medrestore-events.yaml`; ensure relative external schema references resolve. Record exact tool versions and actual validator output; command syntax is subject to the selected tool version. Run `python docs/contracts/validate_contracts.py` and `python docs/contracts/validate_edge_cases.py` again after any correction. Local JSON Schema validation does not replace full specification validation.

## Review and conditional evidence

Use `docs/verification/G00-ACCEPTANCE.md` as the checklist. Obtain real repository and weights, verify EC-07/10/13 in source audit/foundation and later integration gates. Do not mark a requirement PASS without actual test evidence. Do not blindly update dependency pins or use guessed checkpoints. Record professor/team review or explicit exception separately from tool validation.
