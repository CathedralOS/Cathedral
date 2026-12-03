# Storage volume envelope and byte-region translation (Omega)

Pure-Omega port of `source-rs/platform/libraries/storage-volume`.

- `error.omg`: `VolumeError` and `InvalidReason` categories.
- `header.omg`: 4096-byte dual-copy BLAKE3-checksummed volume envelope codec
  (`encode`, `seal`, `decode`, `select`, `geometry`), byte-for-byte compatible
  with `source-rs/platform/libraries/storage-volume/header.rs`.
- `region.omg`: bounded arbitrary-byte-to-sector range validation, aligned
  batch vs read-modify-write step planning, and sticky post-failure retirement.
