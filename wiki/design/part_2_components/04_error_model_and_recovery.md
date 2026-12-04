# Chapter 04: Error Model & Recovery

> Failures are typed values that carry their cause and the chain that produced them, and recovery is designed rather than improvised. This chapter owns the taxonomy of how things break and how they recover.

## The Legacy Model

Traditional OS error handling is ad hoc. A syscall returns `EIO`, hiding what failed, why, whether retrying is safe, and whether state stayed consistent. `errno` crams every cause into one flat integer, while `SIGSEGV` and `SIGKILL` deliver lossy interrupts. Each program improvises its own retries, watchdogs, and dumps with no shared causal chain.

## The Cathedral Model

Cathedral uses a typed **error taxonomy** where failures carry structured causality and recovery is designed, not improvised:

```omega
data Failure {
    cause:       FailureCause;
    component:   ComponentRef;
    causality:   CausalChain;   // what led here, not just the symptom
    recoverable: Recovery;      // retry | restart | migrate | escalate | fatal
}

data FailureCause {
    case ComponentCrash;
    case CapabilityRevoked;
    case ResourceExhausted;
    case StorageUnavailable;
    case MigrationFailed;
    case VersionMismatch;
    case ProtocolViolation;
    case DeadlineExceeded;
    case UserDeniedAuthority;
    case DeviceDisappeared;
    case NetworkPartition;
    case PowerLoss;
    case CorruptionDetected;
}
```

Every failure is:

- **Typed:** a structured cause, not an integer.
- **Recoverable:** paired with a declared recovery disposition.
- **Observable:** surfaced through introspection ([[observability_and_introspection]]).
- **Policy-controllable:** governed by supervisor policy, not hard-coded.

### The decided mechanism

Expected failures return `Result` (`Ok | Err`) — not-found, timeout, conflict-retry, `CapabilityRevoked`, `UserDeniedAuthority`, `DeadlineExceeded` — as normal control flow. Traps (panic → crash to supervisor) handle only what static proof cannot exclude: hardware faults, broken boundary/FFI contracts, `ResourceExhausted` (OOM), `CorruptionDetected`, `PowerLoss`, or an explicit `panic`. Proven invariants never trap at runtime because Omega proves them at compile time.

Dispositions are closed (`retry | restart | migrate | escalate | fatal`) while `FailureCause` is an extensible numbered schema under a selected wire codec ([[versioned_state_and_migration]]). An older app can still act correctly on a new OS cause by reading the disposition. Dispositions also distinguish outcome certainty: a timeout returns `Unknown` (reconcile via idempotency key rather than blind retry), whereas `Rejected` guarantees nothing ran ([[ipc_and_service_invocation]]).

Crash provenance cannot be spoofed because the trusted kernel emits the crash report — a dying component never narrates its own crash. Self-reported `Result` errors are diagnostic; supervisors own retry and escalation policy. Attestation stays relative to the trust boundary (a Matrix's synthetic kernel attests inside its own world, [[identity_and_principals]]).

Recovery is crash-only → reattach → replay: the supervisor spawns a clean instance ([[component_model]]), which reattaches to its last committed durable state ([[memory_and_persistence]]) and replays pending external effects from its outbox idempotently ([[transactions_and_consistency]]).

Outcomes fail closed on zero: a zeroed `Result` reads as `Err` or pending, never `Ok` — inverting C's `errno == 0` hazard. (A zeroed `Failure` descriptor itself simply represents no described failure.)

## Concerns & Design Space

- **The taxonomy itself.** Extensible `FailureCause` lets drivers and services add domain errors while keeping the recovery disposition closed ([[driver_model]]).
- **Causality, not symptoms.** Carrying causal chains (revoked capability → denied write → stalled job) makes postmortems direct reads ([[audit_compliance_provenance]]).
- **Restart as a component concept.** Following Erlang, the crashing component and supervising restarter stay separate ([[component_model]]), letting state survive code restarts ([[updates_and_hot_swap]]).
- **Recovery strategies.** Retry (idempotent), restart (stateless), migrate (off failing hardware/host), escalate, or fatal — constrained by cause and contract.
- **Partial failure & backpressure.** Downstream `DeadlineExceeded` and `ResourceExhausted` propagate upstream as typed backpressure ([[scheduler_and_resources]]).
- **Failure during upgrade.** `MigrationFailed` and `VersionMismatch` carry explicit rollback paths ([[updates_and_hot_swap]], [[versioned_state_and_migration]]).
- **Corruption & loss.** Detecting `CorruptionDetected` and `PowerLoss` relies on crash-consistent storage ([[memory_and_persistence]], [[power_management]]).
- **Authority failures as normal control flow.** `CapabilityRevoked` and `UserDeniedAuthority` are ordinary values, never exceptions ([[capability_model]], [[capability_lifecycle]]).
- **Zero value.** A zeroed `Failure` is valid-empty (shape 1): no error and an empty causal chain, never triggering a spurious failure path ([[omega_substrate]]).

## Key Questions

- Who owns recovery policy: the failing component, its supervisor, or system policy ([[configuration_and_policy]])?
- How much causal history can attach to every failure without becoming a performance tax?

## Omega Leverage

- `Failure` is ordinary `data`, so causes, causality, and dispositions are exhaustively matchable.
- Traps stay cleanly separated from `Result`, and `state`/`transition` graphs (`failed`, `restarting`, `migrating`, `escalated`) expose recovery state to supervisors ([Omega Chapter 4: States And Transitions](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_4_states_transitions.md)).
- Authority flow and reach already tell you which `CapabilityRevoked` and `ResourceExhausted` failures a component can hit.
- Causality-chain encoding and supervision trees remain Cathedral runtime layers.

## Open Questions

- How do we bound causality-chain size so carrying it is always cheap?
- Should recovery policy use a dedicated DSL or ordinary supervisor code?
- How do typed failures cross [[distributed_boundary]], and does `NetworkPartition` look identical locally and remotely?

## Related
- [[component_model]] — crash boundary, restart unit, supervision tree.
- [[versioned_state_and_migration]] — migration failure and rollback.
- [[updates_and_hot_swap]] — failure during a live upgrade.
- [[driver_model]] — device-specific failure causes and recovery.
- [[observability_and_introspection]] — failures as an observable surface.
