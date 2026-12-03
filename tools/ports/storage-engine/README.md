# Pure-Omega Copy-on-Write storage engine tests

Hosted Omega verification suite exercising `source/platform/libraries/storage-engine/`
(`cathedral_storage_engine`) end-to-end across format/open, volume-ID enforcement,
CRUD + read-your-own-writes, CoW abort and crash-before-commit recovery, torn
superblock failover, BLAKE3 bit-flip detection on leaves and overflow chains,
4032-byte chunks and 9000-byte multi-page values with space reclamation,
multi-leaf B+tree splitting and cross-leaf `engine_next_gte` range scans over
`cathedral_database_objects` record keys, full deletion with branch collapse,
and pre-commit capacity refusal rollback.
