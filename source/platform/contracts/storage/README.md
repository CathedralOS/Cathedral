# Storage Contracts

Pure-Omega mirror of `source-rs/platform/contracts/storage.rs` and
`storage_metadata.rs`:

- `metadata.omg`: strict RFC 3629 UTF-8 validator and 64-byte `Metadata` codec.
- `entry.omg`: 80-byte `Entry` row codec for `ENTRIES` pages.
- `storage.omg`: opcodes, `Request`/`Reply` 64-byte packet codecs, scope
  stamping, subject derivation, and monotonic wrap-safe `deadline` calculation.
- `batch.omg`: explicit atomic storage batch (`BATCH`/`BATCH_STATUS`) wire
  constants, bounded descriptor codec, and structural validator.
- `deletion.omg`: policy-aware reference deletion and scoped erasure
  (`DELETE`/`DELETE_STATUS`) retention policies, guarantee scopes, and
  reconciliation states.
- `watch.omg`: object-rooted change watches, durable capture subscriptions,
  mandatory audit policy, and sealed 4 KiB delivery batch codecs
  (`WATCH_OPEN`/`WATCH_POLL`/`WATCH_ACK`/`WATCH_POLICY`/`REPARENT`).

This package describes wire boundaries only and imports no implementations.
