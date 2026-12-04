# Chapter 03: Time, Clocks & Timers

> Reading a clock is a granted authority, and which clock a component holds matters. This chapter owns clocks, timers, and the rule that access to each kind of clock is a capability.

## The Legacy Model

Traditional OSes give every process ambient time via `gettimeofday`, `clock_gettime`, `sleep`, and timers. Wall clocks jump under NTP or user edits while apps guess which clock is safe. Certificate validity, token expiry, and replay windows quietly depend on that ambient clock — and ambient time makes deterministic testing and virtual-time replay impossible without intercepting the runtime.

## The Cathedral Model

Cathedral separates clock kinds and gates each behind a capability:

```omega
Capability<Clock::Monotonic>          // duration, never jumps
Capability<Clock::Wall>               // calendar time, may jump
Capability<Clock::Trusted>            // attested, for cert/replay decisions
Capability<Clock::Virtual(timeline)>  // simulation / test time
Capability<Clock::Wake>               // arm a wakeup on a clock; a power event
```

Deterministic components hold no wall clock; test harnesses drive a **virtual clock**; security protocols require a **trusted clock** rather than an attacker-influenced one ([[secrets_and_keys]]). Reading time reaches the `Clock` boundary service, making every time dependency visible in authority and effect reports.

### The decided mechanism

Clock capabilities add zero per-read cost. The grant maps a time page once, and reads use the cheap userspace counter (`rdtsc` on x86, `CNTVCT` on ARM) scaled by constants in that page — as fast as vDSO for `Monotonic` and `Wall`. Only `Clock::Trusted` pays extra to verify attestation for security expiry checks.

Virtual-clock dilation comes in two tiers because software scaling is bypassable: mapping a page with adjusted `scale`/`offset` avoids per-read traps, but adversarial code can measure `Δtime / Δcounter` against the raw counter regardless of obfuscation.

- **Cooperative (default, fast).** Software `scale`/`offset` handles tests, replay, and offsets. Adversarial code can spot real time, which does not matter when it is confined and "am I in a Matrix?" is meaningless because everything runs in one.
- **Non-bypassable (rare).** Gate the raw counter (`CR4.TSD` on x86, `CNTKCTL` on ARM) so every read traps to the host. Slow, reserved for adversarial replay or anti-fingerprinting sandboxes.

Native Matrices skip VT-x: hardware offsetting (VT-x TSC-offset, ARM `CNTVOFF`) drags in virtualization that Cathedral reserves for legacy foreign OS boxes ([[kernel_architecture]], [[compatibility_and_legacy]]). Counter gating is a plain CPU control like MMU permissions, keeping Matrices lightweight.

`Clock::Trusted` defends against rollback (turning clocks back to revive expired certs or leases) from four pieces: a persisted **anti-rollback monotonic counter** (secure element, TPM, or TrustZone) as the anchor, Roughtime-style signed multi-server time for calendar accuracy, the free-running counter between syncs, and measured-boot kernel code ([[boot_and_trust_chain]]). The RTC is only a cold-start fallback.

ARM maps 1:1 to x86: `rdtsc` ↔ `CNTVCT`/`CNTPCT`, `CR4.TSD` ↔ `CNTKCTL`, and VT-x TSC-offset ↔ `CNTVOFF`.

A component's clock capability defines its Matrix-scoped time frame. Time stays consistent inside one frame; crossing out is the distributed case with no global now ([[distributed_boundary]]). Local cross-frame mixing happens only when a granter explicitly hands a virtual-clock child a real service. Hand a component virtual clocks and virtual dependencies and tests stay deterministic.

A custom capability-native ISA (CHERI lineage) removes these commodity trade-offs by baking per-domain offset and scale behind an unreadable register right into the counter instruction — making time reads fast and non-bypassable everywhere native code runs.

## Concerns & Design Space

- **Clock taxonomy.** Wall, monotonic, trusted, and virtual each carry distinct guarantees and failure modes.
- **Time as authority for security.** Certs, leases ([[capability_lifecycle]]), and replay checks bind to trusted clocks, never ambient ones ([[secrets_and_keys]]).
- **A timer is a clock-conditioned wakeup.** No separate timer object: parking a task on a clock condition ([[scheduler_and_resources]]) handles sleep, timeouts, deadlines, and periodic work. Waking a sleeping device also requires wakefulness authority under [[power_management]].
- **Scheduling deadlines.** Scheduler deadlines ([[scheduler_and_resources]]) and component timers share one substrate.
- **Virtual time & deterministic simulation.** Virtual clocks give tests full timeline control for deterministic replay and adversarial scheduling ([[testing_and_simulation]]).
- **Nested clocks.** Virtual clocks are recursive providers ([[capability_model]]) applied to time — parents pause, scale, or synthesize child clocks.
- **Distributed causality.** Across [[distributed_boundary]], logical or hybrid causality matters more than wall time, and partition lease expiry is hard.
- **Clock drift, jumps & corrections.** Components declare whether they tolerate wall-clock jumps instead of silently receiving jumpy time.
- **Zero value.** A zero clock is inert (shape 2, time-independent default), and a zero `Duration` is 0 (shape 1) so a zeroed timer fires immediately ([[omega_substrate]]).

## Key Questions

- Does an ordinary component get any clock by default without asking?
- How should leases expire when the only clock is unreliable or partitioned?

## Omega Leverage

- Clock access is a capability plus `Clock` boundary reach, visible in authority graphs with no new language feature ([Omega Chapter 19: Capabilities, Reach, And Boundaries](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)).
- Holding no clock statically proves time-independence, and swapping the `BoundaryProvider` behind `Clock::Read` enables transparent virtual time ([[testing_and_simulation]]).
- Cathedral adds the clock taxonomy, trusted-time attestation, and distributed causality on top.

## Open Questions

- Should monotonic time be the default and wall time the privileged exception?
- Where should the boundary sit between this chapter and [[distributed_boundary]] for distributed time?

## Related
- [[capability_model]] — clocks are capabilities in the authority graph.
- [[secrets_and_keys]] — trusted time underpins cert/replay decisions.
- [[distributed_boundary]] — causality and lease expiry without a global now.
- [[testing_and_simulation]] — virtual time as the basis of deterministic tests.
