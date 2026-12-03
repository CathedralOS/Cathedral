# Storage Contracts

Pure-Omega port of `source-rs/platform/contracts/storage_metadata.rs` and
storage entry wire definitions from `source-rs/platform/contracts/storage.rs`.

Defines the bounded 64-byte `Metadata` codec (exact RFC 3629 UTF-8, no control
characters, no `/`, `.`, or `..` names) and the 80-byte `Entry` row codec
shared across storage clients and providers. Imports no implementations.
