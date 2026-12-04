# The Trusted Computing Base: Cathedral's audit surface

> **Status: DRAFT (2026-07-02).** The single answer to "what must I trust for
> the system's invariants to hold?" Derived from the design chapters, this
> document owns the list: a component's trust status is set here and mirrored
> in its manifest, never guessed from its folder in the
> [source tree](repository_layout.md).
>
> Zero trust is impossible; the goal is a small, explicit trusted set.
> Everything outside this list is **contained-not-trusted**: even if fully
> hostile, it cannot break system invariants because capabilities, the IOMMU,
> and the proof checker confine it.

---

## What "trusted" means here

A component belongs in the TCB if a bug or compromise in it can break a
system-wide invariant: memory safety, authority confinement, or the integrity
of the capability graph. Trust depends on blast radius, not importance. A file
browser is essential and holds broad capabilities, yet it is not trusted — it
can only abuse what it was granted, and revocation stops it. The compositor is
trusted because it mints seats and surfaces: a bug there can invent authority
nobody granted.

Each execution scope carries a manifest listing the binaries it runs. Known
entries keep their exact identity and evidence, while a separate
`Complete(scope, evidence)` or attributed `Incomplete` status says whether the
list is exhaustive. Containment is reported as four separate guarantees: memory
isolation outside shared capabilities, forcible kill, fault containment, and
bounded resources. A mechanism gets credit only for the guarantees it actually
enforces.

Any uncontained opaque binary inside an address space joins that address
space's TCB and makes its inventory incomplete, because it can load or generate
code outside Cathedral's admission checks. Wrapping it in a checked adapter
does not fix that. Safety profiles require acceptable completeness, evidence,
known identities, and containment before installation.

The trusted set spans six regions, ordered from the hardware below us, through
the checker anchor and kernel core, out to the distributed minters.

---

## 1. Below Cathedral: trusted, not authored by us

- **Platform firmware + the hardware root of trust.** On commodity x86,
  firmware, ME/PSP, and DRAM-init blobs sit beneath the OS. Cathedral runs as
  firmware's child and respects that boundary. Measured boot anchors the chain
  in hardware. On an owned-firmware reference board, this shrinks to our own
  code (see the Omega boot brief's firmware seam), though the hardware root
  cannot be removed.
- **The silicon.** Constant-time behavior, hardware capability tags (CHERI
  where present), and the IOMMU are hardware assumptions. `{hardware}` is always
  part of the trust base.

*Source: `part_5_lifecycle/03_boot_and_trust_chain`,
`part_2_components/05_power_management` (below-SoC boundary).*

## 2. The anchor: the checker and its inputs

Trust bottoms out in `{seed, checker, specs, hardware}`:

- **The proof checker.** Omega's first-party lattice checker re-checks every
  code certificate and proof certificate before admission. Auditing the checker
  is the irreducible core. As AI-written proofs scale (as seen in Anthropic's
  November 2026 Lean 4 lattice formalizations), separating specs from proof
  bodies and replaying proofs in a tiny independent kernel (like `Comparator` +
  `nanoda` for Lean) is the standard way to harden this leg.
- **The bootstrap seed.** A hand-audited compiler seed so no trusting-trust
  binary hides in the build lineage.
- **The specifications.** The soft, load-bearing piece. A proof checks
  code-meets-spec, never spec-meets-intent — that gap cannot be formalized. We
  keep specs small, readable, and tested, and never sell "proven" as "correct."

*Source: `part_5_lifecycle/04_kernel_architecture` (the trust-base sharpening).*

## 3. `source/kernel/core/`: the proved kernel, trusted in full

`source/kernel/core/` owns privileged enforcement. The
[ownership boundary](../spec/execution/updates.md#enforcement-and-orchestration)
splits these mechanisms from platform orchestration, and proofs sit beside the
mechanisms they verify. Listing a mechanism here does not mean it is finished:

- Capability grant arena (the live authority graph).
- Scheduler.
- Memory and address-space manager.
- IPC region and lease manager.
- Tickless timer subsystem.
- Trusted-time keeper.
- Executable admission, authorized mappings, and task creation.
- Entry and mapping-lifetime enforcement used during component replacement.
- Atomic authority switches needed by kernel calls (not a general storage or
  app transaction manager).
- Authoritative kernel observations and protected measurement (not the full
  attestation reporting flow).
- Hardware-access broker (IOMMU / MMIO gatekeeper).
- Generic interrupt stub.
- Boundary-provider registry (only registered providers may mint host or
  hardware boundaries; this blocks escape hatches).

*Source: `part_5_lifecycle/04_kernel_architecture`,
`part_1_authority/01_capability_lifecycle`, `part_2_components/*`.*

## 4. `source/contracts/`: the frozen ABI, trusted by definition

`source/contracts/` defines the capability vocabulary, syscalls, wire schemas,
boot handoff, and manifest format. It contains no running code, but everything
builds against it. Changing it changes the platform, so it is trusted like a
constitution and evolves only through versioned changes.

## 5. `source/platform/services/`: the distributed minters

A small set of userspace services mint authority against real resources. They
live in `platform/services/` for layout clarity, belong to the TCB, and must stay
"small enough to be TCB-worthy". Routing tickets instead of holding authority
shrinks several of them.

| Service | Why trusted: what it mints |
|---|---|
| Compositor (root) | Mints seats and surfaces; owns display/input hardware and the trusted path. |
| Network broker / demux | Mints flow capabilities; owns the single NIC path. The QUIC classifier loads into its router domain, so `RegisterClassifier` is privileged. |
| Storage / realm service | Mints realm roots and runs `unseal`; originates storage authority. |
| Warden (root) | Holds the secure-element device capability; root key manager. Non-root Wardens are contained. |
| Admission gate | Runs install-time checks (manifest vs. policy, re-verified proof certificates); held by the machine owner. |
| Authorized updater / launch-reference owner | Picks code for scopes it may update; install rights do not control every running instance. |
| Attestation reporting service | Packages kernel observations under protected reporting keys; relying parties must trust its claims. |

Lifecycle owners coordinate replacement, storage services run transactions and
recovery, and loaders stage candidates. Their trust scope follows the actual
authority they hold. Moving work out of the kernel does not remove it from the
TCB, and a service's word never replaces kernel enforcement. No global
update-convergence controller sits on this list.

*Source: `part_1_authority/07_sessions_and_login` (the distributed origin of
authority), `part_3_communication/01_networking`,
`part_6_human_surface/00_windowing_and_compositor`,
`part_1_authority/08_wallet_and_credentials`,
`part_7_governance/03_store_and_economic_control`.*

## 6. `source/kernel/boot/`: measured, pre-capability

The UEFI loader shim is small and measured. A compromised loader breaks the
measured boot chain, so it is trusted, but it hands off to the proved core as
soon as the capability world starts. Its codebase stays tiny by design.

---

## Not trusted (contained-not-trusted)

Everything else is confined by construction:

- **All drivers.** IOMMU-confined; a compromised driver breaks its own device,
  not the machine.
- **All applications.** Capability-confined; they hold only granted, revocable
  rights (file browser, shell, task manager, browser, legibility agent).
- **All checked Omega libraries.** Ordinary linked code with no ambient
  authority. Opaque native libraries are rejected or isolated; an uncontained
  one joins its scope's TCB and marks the manifest incomplete.
- **The inference model / AI agents.** The model is a tool with no authority.
  The agent is the principal, and prompt injection is bounded by keeping its
  standing authority small.
- **Telemetry collectors, foreign/legacy code, the compatibility box.** Walled
  behind hardware isolation with no proof guarantees.

The boundary is not intra-app vs. cross-app; it is proven graph vs. unproven
edge. Earned trust stops at the first unproven or foreign component.

---

## Keeping this list accurate

- This file is the single list of trusted components, and each entry cites the
  chapter that adds it. When a chapter adds or removes a minter, update this
  file in the same change.
- Every trusted service declares its TCB status in its manifest. A service in
  `platform/services/` claiming minting rights without appearing here is a bug
  to fix, not a silent grant.
- Keep pushing to shrink this list. Whenever a minter can become a ticket
  router that holds no authority itself, convert it and move it to the
  contained set.
