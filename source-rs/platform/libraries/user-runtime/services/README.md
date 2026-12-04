# Service acquisition runtime

Start at [services.rs](services.rs): it loads startup bindings, requests interaction or
offered storage, producer, or capture connections, caches results, and records transport
failures. [offer.rs](offer.rs) is the provider side: it picks an endpoint from the
approved limit, transfers it once, and keeps failed transfers for cleanup. The
[platform contract](../../../contracts/services/README.md) defines the wire format and
limits.

[Shared admission](../matrix/admission/admission.rs) allocates channels and builds the
offer. The stock [launch coordinator](../../../../distribution/matrix/service/children/admission.rs)
checks the sealed import declaration before selecting broker startup; its
[dispatcher](../../../../distribution/matrix/service/children/services.rs) verifies the
client instance. The independent matrix uses the same code without stock imports.

Apps enter via `entry_with_services!`. Notes requests interaction and optional storage;
Colors requires both. Each acquires once before its main loop. The runtime never does
global discovery, requests extra rights, chooses realm scopes, or recovers services.
Handles are lifetime-bound local names; copies are not independent grants or automatic
reconnections.
