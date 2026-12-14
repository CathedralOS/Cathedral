# Database Objects

Pure-Omega private object store over `cathedral_storage_engine`, matching
`source-rs/platform/libraries/database-objects` with zero `redb` or heap
allocation. Each root owns numbered immutable-content objects arranged as a
tree with shared per-root chunk/manifest deduplication, exact quota accounting,
named hierarchy indices, revision pins, and bounded-workspace reachability
collection.

The host installer and both object stores use the same
[`COPY_LIMIT`](format/records.omg) of 96 objects per subtree copy, including
the source root. The stock desktop template uses 87 with a Preview installed.
This limit bounds temporary traversal and mapping arrays. Existing quotas,
record formats and ancestry checks still apply.

- `error.omg`: `StoreError` matching all ten Rust `Error` outcomes.
- `records.omg`: root-prefixed key encoders (`h`, `e`, `t`, `m`, `c`, `k`, `p`, `d`, `y`, `q`, `n`), 56-byte `Head` and 64-byte `Pin` codecs, quota charge/refund accounting (`ROOT_QUOTA = 8 MiB`), and BLAKE3-authenticated inline/chunked manifest validation (`CHUNK_BYTES = 4032`, `INLINE_BYTES = 128`).
- `window.omg`: power-of-two bucket window subdivision and `e -> m -> k` retirement order for bounded-workspace reachability collection.
- `path.omg`: relative hierarchy path parser and segment validator matching `hierarchy.rs::lookup`.
- `store_ops.omg`: shared transactional KV helpers, exact quota tracking, monotonic ID allocation, ancestry verification, child enumeration, and hierarchy entry metadata index maintenance over `cathedral_storage_engine`.
- `store.omg`: public object store operations (`store_head`, `store_within`, `store_list`, `store_entries`, `store_metadata`, `store_set_metadata`, `store_lookup`, `store_filter`, `store_publish`, `store_create_named`, `store_read`, `store_read_pinned`, `store_copy`, `store_copy_named`, `store_copy_tree`, `store_copy_tree_named`, `store_delete`).
- `collection.omg`: persistent root-owned revision pins (`store_pin`, `store_release`) and bounded-workspace windowed reachability collection (`collect_records_within`, `store_collect_within`, `store_collect`, `store_collect_under_pressure`).
