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

Declared effects identify where a simulator can supply clocks, network,
storage, input and randomness. A reproducible run also needs initial state,
delivery order, scheduling choices and a bound on execution. A Matrix can
host synthetic providers once the component can bind to them.

Proof and simulation never share a guarantee tier. Publishing an invariant requires proving it holds initially and survives every relevant transition of the shipping machine. Automated checks discharge known structural fragments, and an authored proof machine handles the rest. A bounded theorem stays valid because the bound appears in its statement, not because a search happened to stop there.

Simulation instead runs deterministic randomized or guided adversaries over interleavings, fault timings, revocation points, and hostile providers, emitting reproducible traces when it finds violations. A clean bounded search publishes nothing, earns no contract tier, and never counts as certification evidence. Any profile demanding an unproven property rejects the component.

Shipping a checkable guarantee hits a three-way trade-off between soundness, size, and cost, and soundness is what matters most:

- **Small inductive certificates** (an invariant, compact reachability proof, or short solver proof) win everywhere: unconditionally sound (trusting only the kernel or checker), compact, fast to re-check, and small enough to ship with a build. This is Cathedral's default, matching the Hardware Model Checking Competition, which made certificates mandatory in 2024.
- **Large exhaustion proofs** (verified SAT traces, DRAT→LRAT) are unconditionally sound and trust-free: anyone with a machine-code-verified checker (cake_lpr) can check them without trusting a server. They lose on size (you "mirror the dataset and stream-verify," rather than fetching them at install time), never on trust.
- **Cryptographic arguments** (zkVM, STARK, Nova-IVC) are compact, cheap to check, and build-shippable, but only cryptographically sound. They rely on Fiat-Shamir in the random-oracle model (hit by a demonstrated 2025 GKR attack), FRI proximity conjectures, and trusted setups, cost roughly 10⁶× in prover time, and prove "the circuit ran," not "the circuit is your spec." That makes them second-class for a security kernel demanding kernel-only trust.
- **Bare brute-force runs** without a proof trail reduce to trusting that the prover ran.

Cathedral defaults to small inductive certificates, the only option combining kernel-only trust with build-sized artifacts. It uses the budget/bound measure from Omega's totality and bounded-computation brief to turn would-be exhaustions into compact bounded certificates (tighter bounds build faster). Large verified proofs count as sound but non-shippable; bare exhaustions never ship as guarantees; cryptographic proofs remain opt-in where their soundness assumptions and prover bill fit; and randomized or guided simulation stays a local bug-finder. Some predicates provably lack succinct certificates (proof-complexity lower bounds, NP versus coNP), though structured exhaustions sometimes compress below search size (Nederlof–Williams). Omega's proof-caching brief surveys the regimes.

### What the hosted tests establish

The [host harness](../../../tools/boot-harness-rs/README.md#choosing-a-hosted-check)
can exercise the shipping app and kernel code together. The
[Colors driver](../../../source/distribution/applications/colors/process/driver/application.omg)
retains one pending command. The installed adapter services it through its
kernel gate. The test adapter can leave the command pending while another
task runs in a [kernel session](../../../tools/hosted-session/README.md).
Neither adapter must transfer its authority to the other.

One useful failure occurs after storage accepts a write. The peer closes
the reply endpoint. With the owner still connected, Colors wakes on the
storage channel and discovers the closure when it receives. With the owner
gone, Notes is already waiting to receive and observes closure directly.
Each app must read back the committed bytes before clearing its error.
Counting mutations catches duplicate writes even if the final document
looks correct.

The host observes the submitted rectangles and the peer's in-memory record.
Use the [guest checks](../../../tools/boot-harness-rs/README.md#reading-boot-times)
to test actual pixels, cold persistence, and isolation.

### Loading an independently built program

The [Windows workspace](../../../tools/native-desktop/README.md) links its
apps into one executable. Its
[inspector](../../../tools/native-desktop/README.md#inspect-a-running-workspace-or-a-local-program)
can decode an independent x86-64 program into private data, report its
regions and reload it without a restart. F2 checks the program's declared
imports against hypothetical offers using the stock Matrix resolver.
No instructions from the file execute. The [interactive guest](../../../tools/boot-harness-rs/README.md#try-an-independently-built-app)
has launched independently built Colors and Notes executables. Use
[Replace Preview](../../../tools/boot-harness-rs/README.md#replace-just-the-app)
to swap the app while keeping the kernel and distribution fixed.
The guest Matrix admits and starts the program. Each run uses a
disposable disk overlay, so check saved state by closing and reopening
the app before exiting the guest.

The next test for an isolated foreign host is to give both environments the same Colors
artifact without rebuilding the host. Launch it with equivalent services,
toggle the color, reopen the app and compare the saved value.

Keep [program image validation](../../spec/execution/executables.md#validated-program-image)
independent of how the host implements syscalls. A decoder supplies the
regions, entry point and startup requirements. The host must still isolate
the program, mediate its operations and supply its Matrix connection under
the launch policy. Repeat the test with a restricted provider and verify
that the app cannot acquire the original provider through the host.

When a Cathedral encoding is available, run both versions of Colors through
the same checks. This separates a change in how code is stored from a change
in the behavior of the virtual kernel.

### Running several scenarios in one boot

Test a service by running its clients under a parent that supplies a
controlled implementation. For example, the parent can offer a smaller
display and withdraw it mid-request. The same programs can run at boot
or inside this subtree if the parent supplies what they need. The
[native gate](../../spec/execution/components_and_matrices.md#native-gate-issuance-and-hosted-execution)
still comes through normal process startup. A matrix may virtualize
syscalls at that boundary. In the [upstream scenario](../../../source/distribution/lab/supervision/process/scenarios/matrix.omg)
the same installed program observes two different clock origins across
launches. Its timed waits use its local ticks while the supervisor's timeout
stays independent. A foreign runtime may implement the same ABI if it
enforces the same isolation and safety constraints. The application-level
test adapters exercise a smaller service protocol separately.

Keep the supervising process alive. Launch the subtree, run one scenario,
retire it and check the grants and budget before the next launch. The
[upstream test](../../../source/distribution/lab/supervision/process/scenarios/matrix.omg)
runs standard, restricted, stalled and restored environments in one boot.
It waits for a live peer to answer before testing cancellation, so a
startup failure cannot pass for a successful recovery.

The [installed app suites](../../../source/distribution/lab/omega-harnesses/README.md)
use the same approach. One boot runs Colors, Notes and Background against
controlled services. A separate boot lets the same parent launch Chooser
six times with different directory replies. The parent records launch
requests, so selecting an item needs no additional executable grant.

Choose a fresh QEMU boot for firmware, initial
hardware grants, kernel startup or recovery from disk. Check real device
behavior on the target hardware.

### When to investigate hardware acceleration

The [Colors measurements](../../../tools/boot-harness-rs/hosted-measurements.md)
separate compilation, staging and guest time. If guest execution dominates,
compare QEMU's software translator (TCG) with KVM on a Linux x86-64 host
that exposes hardware virtualization.
The [launch arguments](../../../tools/boot-harness-rs/harness/boot.omg) select
Q35, Haswell, one CPU and TCG. The [assumption encoder](../../../tools/boot-harness-rs/omega-kernel/omginst1.omg)
hashes a specific QEMU, firmware, CPU, memory and accelerator description.
Review the CPU and interrupt assumptions and generate distinct records and
cached outputs for the new profile. Confirm the selected accelerator actually
ran. Compare the same smoke and persistence checks before comparing times.
Keep TCG available on hosts without KVM and for independent comparisons.

### Ideas that need a separate design

| Direction | Decision to make before committing to it |
| --- | --- |
| Portable desktop host | Decide how to suspend blocking calls, isolate tasks and reproduce event order across host threads. Test a second host before fixing the platform interface. |
| Omega virtual machine monitor | For a matching CPU architecture, hardware can run guest instructions without a host JIT. Define ownership of guest memory, CPU exits, interrupt delivery and teardown. Start with one virtual CPU and a serial milestone before adding Windows or macOS backends. |
| Cathedral virtual board | Compare a small device manifest and shared queues with Virtio. Specify who grants memory and establishes the [boot handoff](../../../source/kernel/boot/uefi/handoff/handoff.omg). A direct boot skips UEFI qualification. |
| Cross-architecture emulation | Pick a workload that needs it, such as x86-64 Cathedral on ARM. Test a bounded instruction subset against hardware and QEMU, including faults and flags. Measure an interpreter with cached decoded data and precompiled handlers before expanding to a PC. |
| Runtime translation | Measure the gap on a cross-architecture workload. Omega's [executable installation rules](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/build/executable_installation.md) require admitted code. Hot replacement alone supplies no evidence for generated bytes. A proof-carrying code proposal would need to say whether it proves confinement or faithful translation, and how the evidence binds to the final bytes. |
| Foreign apps on Cathedral | Choose a concrete legacy workload. Decide whether an [isolated ABI adapter or a full guest](03_compatibility_and_legacy.md) can provide its behavior within the granted capabilities. Hosting Cathedral apps elsewhere exercises the opposite direction. |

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

- What does simulability cost a component? A state machine with explicit requests and completions can reuse its shipping logic. A host still has to supply peers, reproduce timing and delivery, and verify cleanup. A blocking native client also needs a way to suspend and resume with the correct task authority.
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
