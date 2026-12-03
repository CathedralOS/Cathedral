# Database Objects

Pure-Omega port of the engine-independent record codecs, key layout, manifest
authentication, quota ledger arithmetic, relative path validation, and bounded
reachability collection windowing from `source-rs/platform/libraries/database-objects`.

- `error.omg`: `StoreError` matching all ten Rust `Error` outcomes.
- `records.omg`: root-prefixed key encoders (`h`, `e`, `t`, `m`, `c`, `k`, `p`, `d`, `y`, `q`, `n`), 56-byte `Head` and 64-byte `Pin` codecs, quota charge/refund accounting (`ROOT_QUOTA = 8 MiB`), and BLAKE3-authenticated inline/chunked manifest validation (`CHUNK_BYTES = 4032`, `INLINE_BYTES = 128`).
- `window.omg`: power-of-two bucket window subdivision and `e -> m -> k` retirement order for bounded-workspace reachability collection.
- `path.omg`: relative hierarchy path parser and segment validator matching `hierarchy.rs::lookup`.
