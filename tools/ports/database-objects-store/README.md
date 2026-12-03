# Database Objects Store Verification Suite

Hosted pure-Omega end-to-end test suite exercising `cathedral_database_objects`
over `cathedral_storage_engine` (inline and multi-chunk publication, content
deduplication, exact per-root quota accounting, root isolation, named hierarchy
creation/lookup/filter/entries/set_metadata, single and subtree copy with
self-copy refusal, `NotEmpty` delete refusal, persistent revision pins across
overwrite and deletion, bounded-workspace windowed reachability collection with
window subdivision and `Error::Workspace` refusal, cold reopen, and physical
capacity refusal rollback).
