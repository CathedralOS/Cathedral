# Storage Service

Pure-Omega private object storage service dispatcher matching
`source-rs/platform/services/storage/{service,hierarchy,bulk,listing}.rs`,
wired directly onto `cathedral_database_objects` and `cathedral_storage_engine`.

- `service.omg`:
  - `handle_control`: `HEALTH` (`"ready"`) and `CLOSE` control messages.
  - `deadline_reached`: wrap-safe monotonic tick deadline admission.
  - `check_scope`: stamped scope ancestry authorization (preventing scoped clients from overwriting/deleting their own scope root or probing outside their subtree).
  - `status_code`: exact errno mapping from `StoreError` (`INVALID_ARGUMENT`, `TOO_LARGE`, `WOULD_BLOCK`, `NO_MEMORY`, `MISSING`, `BUSY`, plus explicit `Fatal` retirement on uncertain `Corrupt`/`Engine` failures).
  - `handle_request`: full 18-opcode client request dispatcher (`HEAD`, `READ`, `PUBLISH`, `CREATE_NAMED`, `COPY`, `COPY_TREE`, `DELETE`, `LIST`, `ENTRIES`, `BULK`, `BULK_PIN`, `METADATA`, `SET_METADATA`, `LOOKUP`, `FILTER`, `PIN`, `RELEASE`, `COLLECT`) with automatic `collect_under_pressure` (gracefully skipping `StoreError::Workspace`) before mutations.
