# Storage Service Wire-Protocol Verification Suite

Hosted pure-Omega end-to-end verification suite driving
`cathedral_storage_service` over `cathedral_database_objects` and
`cathedral_storage_engine` strictly through 64-byte wire requests and replies:

- Control channel (`HEALTH`, `CLOSE`, malformed control refusal).
- Wrap-safe monotonic deadline enforcement (`TIMED_OUT`).
- All 18 client wire opcodes (`HEAD`, `READ`, `PUBLISH`, `CREATE_NAMED`, `COPY`,
  `COPY_TREE`, `DELETE`, `LIST`, `ENTRIES`, `BULK`, `BULK_PIN`, `METADATA`,
  `SET_METADATA`, `LOOKUP`, `FILTER`, `PIN`, `RELEASE`, `COLLECT`).
- Stamped scope authorization (scope-root mutation denial, anti-probing `DENIED`
  for both out-of-scope and missing objects, cross-scope copy denial, and
  double-stamped nested scope attenuation).
