# BLAKE3 cryptographic hash (Omega)

Allocation-free, pure-Omega implementation of the BLAKE3 256-bit hash
specification with streaming multi-chunk Merkle-tree hashing (`Hasher::init`,
`update_byte`, `update_slice`, `finalize`).

Used by `source/platform/libraries/storage-volume` (and future storage/layout
packages) to stay byte-for-byte compatible with the Rust reference OS's
`blake3`-authenticated envelopes and content manifests.
