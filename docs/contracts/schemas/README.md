# Shared message schemas

Draft-07 common envelope and eight payloads; apply both for each message. See the AsyncAPI message definitions for composition.

- [asset-deleted.schema.json](asset-deleted.schema.json)
- [asset-expired.schema.json](asset-expired.schema.json)
- [error-codes.json](error-codes.json)
- [event-envelope.schema.json](event-envelope.schema.json)
- [inference-failed.schema.json](inference-failed.schema.json)
- [inference-started.schema.json](inference-started.schema.json)
- [inference-succeeded.schema.json](inference-succeeded.schema.json)
- [restoration-completed.schema.json](restoration-completed.schema.json)
- [restoration-failed.schema.json](restoration-failed.schema.json)
- [restoration-requested.schema.json](restoration-requested.schema.json)

`error-codes.json` is a registry, not a schema; HTTP and deletion codes selected by EC-12.

P00.08: see [edge-case register](../../decisions/EDGE-CASE-REGISTER.md). Dedicated conformance checks still pending.
