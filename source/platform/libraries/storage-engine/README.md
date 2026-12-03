# Pure-Omega Copy-on-Write key-value engine

`cathedral_storage_engine` is Cathedral's allocation-free, crash-safe,
dual-superblock Copy-on-Write (CoW) B+tree key-value engine in pure Omega,
replacing the experimental Rust `redb` adapter in
`source-rs/platform/libraries/storage-volume/engine/`.

## On-disk layout (4096-byte pages)

Every page is 4096 bytes and carries a domain-separated 32-byte BLAKE3 digest
in `[4064..4096]`.

- **Pages 0 and 1 (`superblock.omg`)**: alternating dual superblocks containing
  the volume identity (`[u8; 16]`), strictly monotonic `generation`, `page_count`,
  `root_page`, `record_count`, and a 2048-byte (16,384-page / 64 MiB) allocation
  bitmap. Recovery validates both copies, rejects identity or same-generation
  conflicts, and selects the highest intact generation.
- **Leaf pages (`leaf.omg`)**: packed lexicographically sorted `(key, value)`
  entries (`key <= 64 B`). Values up to `256 B` live inline so structural
  object-store records pack densely; larger values reference an overflow chain.
- **Branch pages (`branch.omg`)**: fixed 80-byte separator slots (`<= 48` keys,
  fanout up to 49) supporting trees up to depth 4 (> 15M keys).
- **Overflow pages (`overflow.omg`)**: linked 4040-byte payload pages so every
  4032-byte `database-objects` content chunk occupies exactly one page and
  chunked manifests up to `32 KiB` chain cleanly.

## Crash-safe Copy-on-Write transactions (`engine.omg`)

`begin_write` stages a copy of the committed superblock. Every `put` and
`remove` allocates only pages that are free in *both* the committed and staged
bitmaps, writes checksummed replacement pages along the root-to-leaf path, and
never overwrites any page reachable from the committed root. `abort` or power
loss before superblock flush discards uncommitted state with zero log replay.
`commit` bumps `generation`, seals the staged superblock, and writes it to slot
`generation & 1`.
