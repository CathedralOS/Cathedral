# Kernel Memory Omega Port Verification

Standalone verification harness for the pure-Omega port of Cathedral's kernel
core physical memory inventory and reclaiming frame allocator
(`source/kernel/core/memory/{inventory,allocator}.omg`), mirroring every unit
test in `source-rs/kernel/core/memory/{inventory.rs,tests.rs}`:

1. Bad geometry and reserved-overlap rejection without mutating inventory.
2. Reverse-order adjacent region acceptance up to `MAX_MEMORY_REGIONS = 256` and capacity refusal.
3. Bootstrap bump allocation skipping physical page zero and reserved regions without reuse.
4. Empty inventory exhaustion and pre-reclamation release refusal (`NotEnabled`).
5. Multi-word bitmap reclamation, permanent boot-frame pinning, invalid/reserved/null/double-free rejection, frame reuse, and allocation accounting.
