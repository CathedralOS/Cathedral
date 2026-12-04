# Chapter 03: Schema Lineages & State Migration

> Running types, stored formats, and compiled artifacts have separate identities. Cathedral joins them explicitly at each boundary.

## The Legacy Model

Traditional systems overload "version" with unrelated meanings: in-memory struct layout, file-format number, wire API, and the binary that implemented old behavior. Fragile version ladders and migration scripts then guess which applies on disk, over IPC, or during live updates—causing silent in-place edits, reused tags, unhandled old records, and nondeterministic migrations.

## The Cathedral Model

Cathedral builds format histories from immutable structs, sum types, codecs, decode domains, and migration machines. Live replacement is a separate protocol: admit the new artifact, bind requirements, pin active eras, reserve headroom, and transfer runtime capabilities.

### External format lineages

Each published era keeps a permanent shape. Live runtime state uses its own type and an explicit conversion:

```omega
data CounterV1 {
    #1 counter: i32;
}

data CounterV2 {
    #1 counter: i32;
    #2 timestamp_ticks: u64;
}

data CounterEnvelope {
    case #1 V1(value: CounterV1);
    case #2 V2(value: CounterV2);
    case #3 Unknown(era: EraId, bytes: Vec<u8>);
}

data Counter {
    counter: AtomicI32;
    timestamp: DateTime;
}
```

External versions stay open while any binary knows a closed set. Decoding handles anything outside that set: reject, keep raw bytes intact, or negotiate another format. Exhaustive matching covers known eras; the unknown-era policy covers future ones.

A schema identity records both normalized layout and authored nominal declarations, not just a structural hash. Separate deterministic certificates record compatibility and refinement between identities, so even compatible evolution creates a new identity.

### Migration

Migration uses ordinary traits and machines. A lineage package selects the decoder and upgrade path for each historical shape:

```omega
trait Upgradable<Old, New, Context = Nothing> {
    machine upgrade(old: Old, ctx: Context, out: &mut New)
        requires exclusive(old)
        ensures out in New::Valid;
}

machine upgrade_v1(old: CounterV1, ctx: CapturedClock, out: &mut Counter)
    satisfies Upgradable<CounterV1, Counter, CapturedClock>
{
    out.counter = AtomicI32::new(old.counter);
    out.timestamp = ctx.now;
}
```

Gather external effects first. The upgrade machine consumes owned old state and captured context, writes only its exclusive output, and calls only deterministic code—making it replayable and unit-testable. Any fallible step runs while old state stays recoverable; once upgrade consumes old state, it must finish and install.

Code written today against `CounterV1` reads an old shape; it does not prove what the historical V1 binary did. Historical behavior lives only in retained content-addressed artifacts.

### Live component replacement

Live replacement is an OS/library protocol:

1. validate and admit the candidate artifact;
2. reserve headroom for coexistence and declare how old work drains;
3. capture effectful external context;
4. run the deterministic state upgrade;
5. publish via an era-safe binding, or roll back while rollback stays valid;
6. resolve every old-era obligation (drain, retain, migrate, cancel, redirect, or hand off); and
7. reclaim each era once nothing references it.

Linear phase tokens catch skipped cleanup or double completion at compile time. Because live systems also hold runtime entities the checker cannot see, Cathedral tracks them in an era ledger with provider receipts. The runtime handles loading, requirement binding, liveness pins, era-safe routing, resource admission, and reclamation; Cathedral supplies orchestration policy.

## Safety Properties

- **Forgotten known era:** caught by exhaustive matching or lineage-conformance checks.
- **Changed published bytes under an old identity:** rejected by publish-time predecessor diffs.
- **Reused retired identity/tag:** rejected by tombstones.
- **Future data misread as current:** blocked by the unknown-era policy.
- **Forged boundary provenance:** blocked by owner-evidenced decode domains; constructing a struct never fakes decode provenance.
- **Nondeterministic migration:** blocked by capture/upgrade separation plus ownership, access, and callee-contract checks.
- **Wrong live provider after replacement:** blocked by requirement/provider/era identities, admission refinement, and liveness pins.
- **Semantic drift without a changed declared contract:** residual risk; the compiler cannot infer unstated durable meaning.

## Ergonomics

Authors still write historical shapes, durable meaning, migration logic, and unknown-era rules. Generators may emit traversal and codec glue, never decide persistence or meaning. Cathedral should build three real format packages first—save-game opaque preservation, negotiated API evolution, and phased OS-state migration—and add language syntax only if all three hit the same unexpressible concept. Boilerplate alone calls for libraries or generators.

## Open Questions

- Should each store family migrate eagerly at mount, lazily at load, or in the background with receipts?
- Which compatibility rules should Cathedral standardize for storage, IPC, and public APIs, and which stay package choices?
- Once Omega's machine parameters and monomorphization express generic replacement orchestration, should it live in Cathedral, a shared package, or Omega core?
- Can migrations be certified lossless and reversible, or must rollback always provide a checked inverse or keep the old artifact and state?

## Omega Leverage

- Ordinary `data`, sums, exhaustive matching, stable field identities, layout policies, and codecs define format lineages.
- Domains and sealed introduction separate value construction from trusted decode provenance.
- `satisfies` inherits the migration trait's contract so implementations do not repeat it.
- Ownership, linearity, effects, and admission receipts enforce replacement phases without a custom DSL.
- Typed schema identities and deterministic compatibility certificates make every boundary report the exact mismatch it hit.

## Related

- [[filesystem_as_database]] — durable records and compatibility policy.
- [[updates_and_hot_swap]] — live artifact coexistence, quiescence, and cutover.
- [[memory_and_persistence]] — runtime state vs. durable schema identity.
- [[ipc_and_service_invocation]] — format lineages at protocol boundaries.
- [[package_system]] — publication, predecessor diffs, tombstones, and admission.
