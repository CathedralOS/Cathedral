# BLAKE3 cryptographic hash (Omega)

Allocation-free, pure-Omega implementation of the BLAKE3 256-bit hash
specification with streaming multi-chunk Merkle-tree hashing (`Hasher::init`,
`update_byte`, `update_slice`, `finalize`).

Used by `source/platform/libraries/storage-volume` (and future storage/layout
packages) to stay byte-for-byte compatible with the Rust reference OS's
`blake3`-authenticated envelopes and content manifests.

Storage page seals update the hash first with a domain string, then with the
4,064-byte page body. Once that prefix fills the buffered block, the hasher
compresses subsequent complete blocks directly from the input slice and
retains the last block for finalization. The volume CLI self-test checks
split-update digests at 128, 129, 1,024 and 2,065 bytes.
