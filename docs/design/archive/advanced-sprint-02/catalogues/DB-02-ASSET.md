# DB-02 — Asset relational schema
Proposed for validation. PostgreSQL 17; UUID application-generated keys; TIMESTAMPTZ UTC. References CD-02, BP-06, SD-08–11, SD-14. All columns NOT NULL unless marked ?. No binaries or cross-database FKs.

## image_assets
| Column | Type | Constraint |
|---|---|---|
| id | UUID | PK |
| owner_id | UUID | external identity |
| source_asset_id | UUID ? | self FK RESTRICT |
| type | VARCHAR(16) | ORIGINAL / RESTORED |
| storage_mode | VARCHAR(16) | TEMPORARY / PERSISTENT |
| object_key | TEXT | UNIQUE, immutable |
| content_type | VARCHAR(64) | image/png or image/jpeg; restored PNG only |
| size | BIGINT | positive |
| width, height | INTEGER | positive; restored 64 each |
| status | VARCHAR(16) | AVAILABLE / DELETING / DELETED |
| created_at | TIMESTAMPTZ | creation |
| expires_at | TIMESTAMPTZ ? | persistent null; provisional result null until terminal event |
| job_id | UUID ? | external job |
| attempt_number | INTEGER ? | 1–3 |
| execution_id | UUID ? | authorized execution reference |
| deletion_reason | VARCHAR(32) ? | MANUAL / EXPIRED / OBSOLETE |

Originals have null source/job/attempt/execution; restored rows require all four. UNIQUE(job_id, attempt_number). Source cannot equal id. AVAILABLE has null deletion_reason; other states require reason. Original owner and mode inherited by result, source must be ORIGINAL: enforce transactionally under original lock. No SQL cascading deletion. Original temporary deadline required; provisional temporary result may have null deadline. AVAILABLE is physical lifecycle, not public visibility: authoritative Restoration check for every restored asset access. Validate execution with Restoration before registration, outside locks; recheck reservation under original lock; stale writes can still race and remain private. Same tuple and execution returns existing result, different execution conflicts; never overwrite object keys.

## asset_reservations
id UUID PK; asset_id UUID FK image_assets RESTRICT; job_id UUID UNIQUE external; created_at TIMESTAMPTZ; released_at TIMESTAMPTZ ?; terminal_at TIMESTAMPTZ ?. Active iff released_at null. terminal_at requires released_at; terminal_at <= released_at (assuming synchronized clocks; validate clock policy). Compensation leaves terminal_at null. Retain released rows as tombstones; never reopen same job reservation. Multiple active jobs per original allowed. Late acquisition after abort must be reconciled against durable ABORTED intent; do not accept job after abort. Lock original for acquisition/release/registration/deletion.

## outbox_messages
 event_id UUID PK; aggregate_id UUID logical asset reference; routing_key VARCHAR(64) CHECK asset.deleted or asset.expired; payload JSONB; created_at TIMESTAMPTZ; published_at TIMESTAMPTZ ?. One lifecycle event per final deletion transition, atomic with DELETED. OBSOLETE cleanup emits AssetDeleted (reason OBSOLETE), ignored for nonofficial results by Restoration. No new message type. Confirm routable publication before mark published.

## Indexes
- image_assets(owner_id, created_at DESC, id) partial WHERE type='ORIGINAL' AND storage_mode='PERSISTENT' AND status='AVAILABLE'.
- image_assets(source_asset_id); unique(job_id,attempt_number); unique(object_key).
- image_assets(expires_at,id) partial WHERE storage_mode='TEMPORARY' AND status='AVAILABLE' AND expires_at IS NOT NULL.
- image_assets(id) partial WHERE status='DELETING'.
- image_assets(id) partial WHERE type='RESTORED' AND status='AVAILABLE' for bounded reconciliation scans.
- asset_reservations(asset_id); asset_reservations(asset_id) partial WHERE released_at IS NULL; unique(job_id).
- outbox_messages(created_at,event_id) partial WHERE published_at IS NULL.

## Transactions and retention
Upload object then metadata; compensate confirmed rollback, resolve uncertain commit first. Reservation and deletion eligibility serialize on original row. Result registration uses unique immutable object keys and rechecks active reservation under original lock. Terminal event releases reservation and sets official temporary result deadline, original deadline max actual terminal timestamps +24h (unused original created_at+24h). Duplicate events do not extend deadlines. Provisional results with null expiry are reconciled every 5 minutes against irreversible authoritative outcome; no remote call under DB lock. Recheck local state before transition. Deletion marks original and descendants DELETING atomically; remove objects outside transaction; confirm absence then DELETED + outbox atomically. Expiration uses same protocol; persistent assets do not expire. Metadata retained. Public access checks deadline and reservation protection, not just status. Index scans bounded and paginated; no automatic purge.

## Open details
Exact internal REST credentials and validation DTOs, clock skew tolerance, bounded reconciliation batch size and race-safe orphan object cleanup to finalize T2.12/T2.15. No DDL executed or concurrency tests performed. New proposals: execution_id, OBSOLETE reason, nullable provisional expiry, physical types and indexes.
