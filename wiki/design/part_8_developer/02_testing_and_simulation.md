# Chapter 02: Testing, Proof & Simulation

> Cathedral is built to be simulated. Before certification, every component runs inside a deterministic, hostile simulator, the OS's strongest verification advantage.

## The Legacy Model

Testing system code on Unix means fighting nondeterminism. The scheduler, clock, network, disk, and their failures are all global and unrepeatable. "Tests" shrink to pure-logic unit tests plus blind faith that integration works. Hard failures (a partition mid-transaction, a crash mid-write, a capability revoked mid-call, or a deadlocking upgrade) are nearly impossible to trigger reliably, so they go untested. Separate handwritten verification models drift from the code that ships.

## The Cathedral Model

Omega targets proofs over shipping machines, and Cathedral complements that by making every component deterministically simulable: time and IO enter as injectable effects rather than ambient globals. Proof and simulation do different jobs. A proof establishes a published property across every state its theorem covers. A hostile simulator drives the scheduler, clock, network, storage, and faults to find bugs and reproduce failures. No number of passing runs ever becomes a contract guarantee.

```omega
simulate PaymentService under Adversary {
    schedule:   adversarial(seed)              // deterministic, reproducible test
    clock:      virtual                       // see [[time_and_clocks]]
    network:    partition_at(t)               // distributed boundary
    storage:    crash_after(write)            // torn-write injection
    authority:  revoke(Capability<Charge>) at_step(n)
}
// A REAL state invariant the machine maintains — NOT a wished business property.
// "No double charge" is *engineered* (a one-shot Charge capability + a charged
// state the machine cannot re-enter) and proven over the shipping machine;
// the simulator only bug-hunts the residue. Assertions here are tests, not
// published guarantees.
```

### The decided mechanism: prove guarantees, simulate failures

Omega never proves a business slogan just because you wrote it down; there is no magic `ensure no_double_charge`. You work with `requires`/`ensures`, machine state invariants, domain predicates, and state-machine call gating. Engineering "no double charge" means making the bad state unreachable: a one-shot `Charge` capability consumed on use, a transaction machine that cannot re-enter `charged`, and an idempotency-key set enforcing an at-most-once invariant. The verifier checks the invariants you build; it never guesses safety from a slogan.

Simulability comes free. Because Cathedral forbids ambient nondeterminism, every native component gets its clock, network, storage, input, and randomness through declared effects and providers. Given those effects, the component is deterministic and simulable. The simulator is a Matrix serving synthetic providers, and a hostile simulator serves adversarial ones.

Proof and simulation never share a guarantee tier. Publishing an invariant requires proving it holds initially and survives every relevant transition of the shipping machine. Automated checks discharge known structural fragments, and an authored proof machine handles the rest. A bounded theorem stays valid because the bound appears in its statement, not because a search happened to stop there.

Simulation instead runs deterministic randomized or guided adversaries over interleavings, fault timings, revocation points, and hostile providers, emitting reproducible traces when it finds violations. A clean bounded search publishes nothing, earns no contract tier, and never counts as certification evidence. Any profile demanding an unproven property rejects the component.

Shipping a checkable guarantee hits a three-way trade-off between soundness, size, and cost, and soundness is what matters most:

- **Small inductive certificates** (an invariant, compact reachability proof, or short solver proof) win everywhere: unconditionally sound (trusting only the kernel or checker), compact, fast to re-check, and small enough to ship with a build. This is Cathedral's default, matching the Hardware Model Checking Competition, which made certificates mandatory in 2024.
- **Large exhaustion proofs** (verified SAT traces, DRAT→LRAT) are unconditionally sound and trust-free: anyone with a machine-code-verified checker (cake_lpr) can check them without trusting a server. They lose on size (you "mirror the dataset and stream-verify," rather than fetching them at install time), never on trust.
- **Cryptographic arguments** (zkVM, STARK, Nova-IVC) are compact, cheap to check, and build-shippable, but only cryptographically sound. They rely on Fiat-Shamir in the random-oracle model (hit by a demonstrated 2025 GKR attack), FRI proximity conjectures, and trusted setups, cost roughly 10⁶× in prover time, and prove "the circuit ran," not "the circuit is your spec." That makes them second-class for a security kernel demanding kernel-only trust.
- **Bare brute-force runs** without a proof trail reduce to trusting that the prover ran.

Cathedral defaults to small inductive certificates, the only option combining kernel-only trust with build-sized artifacts. It uses the budget/bound measure from Omega's totality and bounded-computation brief to turn would-be exhaustions into compact bounded certificates (tighter bounds build faster). Large verified proofs count as sound but non-shippable; bare exhaustions never ship as guarantees; cryptographic proofs remain opt-in where their soundness assumptions and prover bill fit; and randomized or guided simulation stays a local bug-finder. Some predicates provably lack succinct certificates (proof-complexity lower bounds, NP versus coNP), though structured exhaustions sometimes compress below search size (Nederlof–Williams). Omega's proof-caching brief surveys the regimes.

## Concerns & Design Space

- **Deterministic schedulers.** Pluggable schedulers replay a single interleaving or sweep many, grounding both reproducibility and replay debugging ([[debugging_and_tracing]]).
- **Virtual time / virtual IO.** The simulator drives clocks and IO as effects, making timeouts, leases, and races repeatable ([[time_and_clocks]]).
- **Fault injection.** Inject error-model failures on demand: dropped messages, partitions, torn writes ([[error_model_and_recovery]]).
- **Network-partition & storage-crash simulation.** Split clusters, crash stores mid-write, and verify recovery and consistency.
- **Upgrade simulation.** Run version migrations in simulation to verify quiescence and preserved invariants ([[updates_and_hot_swap]]).
- **Capability-revocation tests.** Revoke an authority mid-operation and check that the component fails closed ([[capability_model]]).
- **Driver mock devices.** Model hardware behind the driver boundary so drivers test without physical devices.
- **Deadlock and exhaustion testing.** Drive adversarial schedules and resource ceilings to uncover hangs and exhaustion; a trace proves a bug, while silence proves nothing.
- **Migration property tests.** Generate prior-version states and check that migrations stay total and preserve invariants ([[versioned_state_and_migration]]).
- **Simulation is the recursive-provider pattern.** Substituting synthetic schedulers, clocks, networks, storage, and devices uses the exact same mechanism as a nested compositor or VM ([[capability_model]]). Simulability and virtualization are the same capability pointed at testing.
- **Zero value.** A zero `Adversary` config runs the benign baseline ([[omega_substrate]]): non-adversarial scheduling, plain virtual time, whole network, and no faults. Hostility is added one field at a time.

## Key Questions

- What does simulability cost a component? Nothing. "Deterministic given injected time, IO, and faults" is just the no-ambient-effects rule the capability model already enforces, so every native component is simulable automatically (foreign and walled code are the only exception).
- How exhaustive is "hostile"? Simulation is never a guarantee tier. It runs reproducible guided or randomized adversaries and reports what it exercised; published properties require a checked proof.
- Where does simulation end and proof begin? At the artifact boundary. Simulation emits test results and counterexample traces; proof emits a checked property over the shipping machine. There is no model-checked-to-depth contract tier.

## Omega Leverage

- Deterministic state graphs make whole-component behavior reproducible.
- Virtual time and injectable effects ([Omega Chapter 19: Capabilities, Reach, And Boundaries](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)) let the simulator control clocks, networks, and faults.
- Boundary effect injection swaps mock providers for real ones.
- Proof obligations ([Omega Chapter 9: Proof Obligations](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_9_proof_obligations.md)) supply the invariants shared by the simulator and the type checker.
- Ordinary provider selection wires up synthetic schedulers, clocks, storage, networks, devices, and faults; simulation needs no separate language mode.

## Related
- [[time_and_clocks]] — virtual time the simulator drives.
- [[debugging_and_tracing]] — deterministic replay shares this machinery.
- [[store_and_economic_control]] — simulation as a certification gate.
- [[updates_and_hot_swap]] — upgrade simulation.
- [[error_model_and_recovery]] — the faults that get injected.
