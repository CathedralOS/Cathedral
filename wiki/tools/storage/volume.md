# Pure-Omega Host Volume CLI (`cathedral_volume_cli`)

[Tools](../index.md) · [Source](../../../tools/storage/volume/)

Standalone hosted CLI for Cathedral Copy-on-Write (`CATH-KV-COW-V1`) storage
volumes, built directly on:
- `source/platform/contracts/storage` (UTF-8 hierarchy metadata codec)
- `source/platform/libraries/storage-volume` (dual-copy BLAKE3 volume envelope)
- `source/platform/libraries/storage-engine/format` (dual-superblock CoW B+tree pages)
- `source/platform/libraries/content-layout` (BLAKE3 chunk/manifest codecs)
- `source/platform/libraries/database-objects/format` (root-prefixed record keys)
- Omega's bundled `system/filesystem` (portable positional `read_at`/`write_at`/`set_len`/`sync_data`/`lock`)

Zero Rust crates, zero `redb`, and zero whole-volume RAM buffers: every
operation streams 4 KiB pages directly from disk.

## Commands

```text
volume-cli --self-test
volume-cli format-cow <NEW_IMAGE> <BYTES> <ID_HEX>
volume-cli inspect <IMAGE> <OFFSET> <BYTES>
volume-cli open <IMAGE> <OFFSET> <BYTES>
volume-cli compact <IMAGE> <OFFSET> <BYTES>
volume-cli grow <IMAGE> <OFFSET> <OLD_BYTES> <NEW_BYTES>
volume-cli seed <IMAGE> <OFFSET> <BYTES> (<PARENT> <FILE>)...
volume-cli failure-fixture <IMAGE> <OFFSET> <BYTES> <TARGET> <CONTENT_FILE>
volume-cli startup-path-fixture <IMAGE> <OFFSET> <BYTES> <login|users>
volume-cli capacity-fixture <IMAGE> <OFFSET> <BYTES>
volume-cli configure-fixture <IMAGE> <OFFSET> <BYTES> <missing|renamed>
volume-cli verify-unchanged <BEFORE> <AFTER> <OFFSET> <BYTES>
volume-cli verify-guest <IMAGE> <OFFSET> <BYTES> <REVISION>
volume-cli verify-objects <IMAGE> <OFFSET> <BYTES> <REVISION>
volume-cli verify-retention <IMAGE> <OFFSET> <BYTES> <REVISION>
volume-cli verify-colors <IMAGE> <OFFSET> <BYTES> <LAST0> <LAST1>
volume-cli verify-notes <IMAGE> <OFFSET> <BYTES> <LAST0> <LAST1>
```

## Build & Test

```bash
omega run --target linux_x86_64 tools/storage/volume/build.omg -- --self-test < /dev/null
omega build --target linux_x86_64 --build-dir build/tools/volume-cli tools/storage/volume/build.omg < /dev/null
build/tools/volume-cli/omega-program --self-test
```
