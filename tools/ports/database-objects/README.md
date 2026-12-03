# Database Objects & Storage Contracts Hosted Verification Suite

Exercises:
- `source/platform/contracts/storage` (`cathedral_storage_contracts`): strict RFC 3629 UTF-8 validation (valid 1/2/3/4-byte sequences, overlong rejection, surrogate rejection, `> U+10FFFF` rejection), control-character rejection, `Metadata` codec (legacy empty slice, canonical 64-byte encoding, non-zero trailing padding rejection, `/`/`.`/`..` refusal), and 80-byte `Entry` row codec.
- `source/platform/libraries/database-objects` (`cathedral_database_objects`): root-prefixed big-endian key ordering, 56-byte `Head` and 64-byte `Pin` codecs (zero-revision and oversized-length rejection), quota charge/refund limits (`ROOT_QUOTA = 8 MiB`), BLAKE3-authenticated inline and chunked manifest validation (tampered byte, wrong chunk size, mismatched inline/chunk count rejection), bounded collection window subdivision (`window_of`, `bucket`, `window_covers`, `RETIREMENT_ORDER`), and relative hierarchy path parsing (`parse_lookup_path`).

```bash
omega run --psi-work-budget 100000000 --target linux_x86_64 tools/ports/database-objects/build.omg
omega --build-dir /tmp/db_build --target linux_x86_64 tools/ports/database-objects/build.omg
/tmp/db_build/omega-program
```
