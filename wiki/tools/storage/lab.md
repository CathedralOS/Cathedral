# Cathedral Storage Host CLI (`tools/storage/lab`)

[Tools](../index.md) · [Source](../../../tools/storage/lab/)

Pure-Omega native host CLI that formats, inspects, compacts, grows, installs,
prepares fixtures for, and cold-verifies Cathedral CoW B+tree storage volumes.

It shares Cathedral's pure-Omega format and codec libraries directly from
`source/platform/libraries/` (`blake3`, `storage-volume`,
`storage-engine/format`, `content-layout`, `database-objects/format`) and
`source/platform/contracts/storage`, and uses Omega's portable `system` host
modules (`arguments`, `console`, `stderr`, `filesystem`, `process_exit`) so the
same source compiles natively for Windows, Linux, and macOS with zero Rust or
`redb` dependency.

## Modules

- `build.omg`: Application manifest binding all six hosted targets.
- `io.omg`: Portable CLI argument parsing (including `@<argfile>` response-file
  expansion for long argument lists), stdout/stderr formatting, hex/integer
  helpers, and domain-checked random-access host file I/O.
- `host_volume.omg`: Dual-copy BLAKE3 volume envelope I/O and 16-page 2-way
  write-back page cache.
- `host_engine.omg`: Host file-backed CoW B+tree engine mirroring the guest
  on-disk engine in `source/platform/libraries/storage-engine/disk/`.
- `host_store.omg`: Tree scan/copy/compare utilities, streaming chunked object
  publication, metadata/path/subtree copy, reachability collection, and
  `Matrix` configuration codec (`CTHMAT01`/`CTHMAT02`).
- [Install commands](../../../tools/storage/lab/install/commands.omg) coordinate
  scratch copies, upgrades and hierarchy inspection. Follow the data through
  [seeding](../../../tools/storage/lab/install/seed.omg),
  [labels](../../../tools/storage/lab/install/labels.omg),
  [hierarchy](../../../tools/storage/lab/install/hierarchy.omg) and
  [realm programs](../../../tools/storage/lab/install/realms.omg).
  [Compaction](../../../tools/storage/lab/install/compact.omg) handles backup,
  resizing, publication and cold verification.
- `ops_fixtures.omg`: `capacity-fixture`, `failure-fixture`,
  `startup-path-fixture`, and `configure-fixture`.
- `ops_verify.omg`: `verify-guest`, `verify-objects`, `verify-retention`,
  `verify-colors`, `verify-notes`, `verify-stored-notes`, `verify-desktop`, and `verify-unchanged`.
- `main.omg`: Entrypoint and subcommand dispatcher accepting both
  `engines volume <subcommand> ...` and `<subcommand> ...`.

For a store-backed Notes fixture, run
`engines volume verify-stored-notes <seed-image> <guest-image> <offset> <bytes>`.
The seed is a separate copy taken after installing the two programs and before
boot. The verifier replays both notes' expected revisions in a private scratch
copy and compares every resulting record, including object history, parent
edges, allocator state and quota.
