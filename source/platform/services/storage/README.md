# Storage Service

Pure-Omega private object storage service wired onto `cathedral_storage_volume`,
`cathedral_storage_engine` (CoW B+tree), `cathedral_database_objects`, and
`cathedral_user_runtime`.

## Packages

- `service.omg` / `build.omg`: In-memory host-testable 18-opcode dispatcher over
  `cathedral_database_objects` and `cathedral_storage_engine`.
- `process/`: Standalone userspace storage process — LBA28 ATA PIO block
  adapter (`ata.omg`), 2-copy BLAKE3 volume envelope with 32-page write-through
  cache (`volume.omg`), disk-backed CoW B+tree engine (`engine.omg`), streaming
  object store and mark/sweep retention (`store_ops.omg`, `store.omg`,
  `collection.omg`), 18-opcode dispatcher (`dispatch.omg`), multi-root server
  event loop (`server.omg`), allocation-free metrics logging (`log.omg`), and
  opt-in recovery-lab fault gate / startup probes (`gate.omg`,
  `startup_probe.omg`).
- `native/`: Production standalone ELF entry (`ProgramProvider`, probes off).
- `native-probes/`: Lab standalone ELF entry (`ProbeProgramProvider`, enabling
  the owner-controlled fault gate and startup-probe modes).
