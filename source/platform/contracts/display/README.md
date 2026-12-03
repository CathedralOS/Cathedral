# Display Contracts

Pure-Omega port of `source-rs/platform/contracts/display/{display.rs,composition.rs,pointer.rs,interaction.rs}` and `source-rs/platform/contracts/capture.rs`.

Defines six-word display request codecs (`display.omg`), retained-scene
snapshot and image-geometry validation (`composition.omg`), packed 4-report
pointer `SourceBatch` and `Event` codecs (`pointer.omg`), focus/hosting
session constants (`interaction.omg`), and capture endpoint constants
(`capture.omg`). Imports no implementations.
