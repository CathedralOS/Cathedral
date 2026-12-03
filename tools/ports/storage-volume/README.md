# Storage Volume, BLAKE3, and Content Layout Hosted Verification Suite

Exercises the pure-Omega ports of:
- `source/platform/libraries/blake3` (`cathedral_blake3`)
- `source/platform/libraries/storage-volume` (`cathedral_storage_volume`)
- `source/platform/libraries/content-layout` (`cathedral_content_layout`)

Run under both Psi interpretation and native Linux x86-64:

```bash
omega run --psi-work-budget 100000000 --target linux_x86_64 tools/ports/storage-volume/build.omg
omega --build-dir /tmp/sv_build --target linux_x86_64 tools/ports/storage-volume/build.omg
/tmp/sv_build/omega-program
```
