# Cathedral Volume CLI (`tools/volume-cli/`)

Pure-Omega host CLI for inspecting, formatting, opening, and cold-verifying
Cathedral Copy-on-Write (`CATH-KV-COW-V1`) storage volumes directly through
`source/platform/libraries/storage-volume` and
`source/platform/libraries/storage-engine/format` (with zero Rust or `redb`
dependencies).

## Commands

```text
volume-cli --self-test
volume-cli format-cow <NEW_IMAGE> <BYTES> <ID_HEX>
volume-cli inspect <IMAGE> <OFFSET> <BYTES>
volume-cli open <IMAGE> <OFFSET> <BYTES>
volume-cli verify-unchanged <BEFORE> <AFTER> <OFFSET> <BYTES>
```

- `format-cow`: validates volume geometry, parses a nonzero 128-bit hex volume
  ID, exclusively creates `<NEW_IMAGE>` (`create_new`), sizes it to `<BYTES>`,
  writes dual BLAKE3-sealed CoW superblocks and dual BLAKE3-sealed volume
  headers (`generation=1`, `ready=true`), syncs data, and prints
  `FORMATTED CoW volume; bytes=<BYTES> id=<ID_HEX>`.
- `inspect`: validates both 4 KiB volume headers at `<OFFSET>` and prints
  `VOLUME ready=... generation=... capacity=... logical_length=... id=...`.
- `open`: runs `inspect`, requires `ready=true` and nonzero logical length,
  validates both CoW superblocks, and walks every reachable branch, leaf, and
  overflow page verifying every BLAKE3 checksum, key ordering, and exact
  `record_count`.
- `verify-unchanged`: verifies equal file sizes, byte-for-byte identical leading
  and trailing guard bytes outside `[OFFSET, OFFSET + BYTES)`, identical
  validated volume identity/state, and lockstep byte-for-byte record equality
  across both CoW B+trees.
