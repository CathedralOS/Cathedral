# Block device boundary (Omega)

Pure-Omega port of `source-rs/platform/libraries/block-device`. Defines the
512-byte sector boundary (`SECTOR`, `OUT_OF_RANGE`, `BlockOutcome`,
`validate_range`, and `Device` trait) with overflow-checked contiguous range
validation and zero implementation imports.
