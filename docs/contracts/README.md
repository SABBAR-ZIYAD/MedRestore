# Machine-readable contracts — P00.08 design-reconciled candidate

Four OpenAPI 3.1 documents, one aggregate AsyncAPI 3.0 catalogue, eight payload schemas and a common envelope. Approved scope V09; EC-12 design choices selected. The [baseline](../decisions/IMPLEMENTATION-BASELINE.md), [REST catalogue](../design/sprint-02/catalogues/REST-API-CATALOGUE.md) and [event catalogue](../design/sprint-02/catalogues/EVENT-CATALOGUE.md) govern conflicts.

- [OpenAPI index](openapi/README.md)
- [AsyncAPI index](asyncapi/README.md)
- [Schema index](schemas/README.md)
- [Verification report](../verification/P00.07-REPORT.md)

Local reproduction: install PyYAML and jsonschema in a Python virtual environment, then `python docs/contracts/validate_contracts.py`. This validates references, JSON Schema constraints, examples, endpoint coverage and selected security/negative cases. It is not a complete OpenAPI/AsyncAPI conformance validator. Run `openapi-spec-validator` on each YAML and `asyncapi validate docs/contracts/asyncapi/medrestore-events.yaml` using an installed compatible AsyncAPI CLI from repository root. Record versions and output. Do not mark acceptance until both pass and runtime acceptance gates pass.

Runtime-only constraints: decoded image size/pixel product and metadata handling, role/ownership checks, rate limiting, session validation, CSRF cryptography, transaction semantics, retry and fencing, actual model versions and broker limits. No real credentials or checkpoints in examples.

P00.08: see [edge-case register](../decisions/EDGE-CASE-REGISTER.md). Dedicated conformance checks still pending.

Additional EC-12 tests: `python docs/contracts/validate_edge_cases.py`.
