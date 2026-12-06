# Pure-Omega Host Volume CLI (`cathedral_volume_cli`)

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
volume-cli @args-file <NEWLINE_DELIMITED_ARGS_FILE>
volume-cli format-cow <NEW_IMAGE> <BYTES> <ID_HEX>
volume-cli inspect <IMAGE> <OFFSET> <BYTES>
volume-cli open <IMAGE> <OFFSET> <BYTES>
volume-cli compact <IMAGE> <OFFSET> <BYTES>
volume-cli grow <IMAGE> <OFFSET> <OLD_BYTES> <NEW_BYTES>
volume-cli seed <IMAGE> <OFFSET> <BYTES> (<PARENT> <FILE>)...
volume-cli upgrade-hierarchy <IMAGE> <OFFSET> <BYTES> [<PATH> <SOURCE> <PREV>]...
volume-cli install <IMAGE> <OFFSET> <BYTES> <MIGRATION_OR_-> <APP_CLOSE> <COUNT> (<PARENT> <FILE>)... [<PATH> <SOURCE> <PREV>]...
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
volume-cli verify-desktop <IMAGE> <OFFSET> <BYTES> (<PARENT> <FILE>)... [<PATH> <SOURCE>]...
```

## Build & Test

```bash
omega run --target linux_x86_64 tools/volume-cli/build.omg -- --self-test < /dev/null
omega build --target linux_x86_64 --build-dir build/tools/volume-cli tools/volume-cli/build.omg < /dev/null
python3 -m unittest discover -s tools/boot-harness-rs -p "test_volume_cli.py" -v
```
