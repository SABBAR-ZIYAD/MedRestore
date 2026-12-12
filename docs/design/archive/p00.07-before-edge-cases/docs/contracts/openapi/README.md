# REST contracts

- [asset-service](asset-service.yaml) — 11 operations
- [identity-service](identity-service.yaml) — 10 operations
- [inference-service](inference-service.yaml) — 1 operations
- [restoration-service](restoration-service.yaml) — 6 operations

20 public and eight private (including health). Public paths include `/api`, stripped by Gateway; internal operation servers are private Docker URLs. JSON Schema 2020-12. Multipart examples are placeholders, not executable image bytes. `Set-Cookie` examples illustrate one header line; login/refresh/logout require separate refresh and CSRF cookie lines as specified in the textual catalogue.
