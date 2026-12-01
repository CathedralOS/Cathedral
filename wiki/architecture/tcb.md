# The Trusted Computing Base: Cathedral's audit surface

> **Status: DRAFT (2026-07-02).** The single answer to "what must I trust for
> the system's invariants to hold?" It is derived from the design chapters.
> This document owns the enumeration, so a component's trust status is
> determined here and mirrored in its manifest, not inferred from its position in the
> [source tree](repository_layout.md).
>
> The goal is not zero trust, which is impossible, but a small, enumerable,
> stated trusted set. Everything not on this list is
> **contained-not-trusted**: it may be fully adversarial and still cannot break
> the system's invariants, because the capability system, the IOMMU, and the
> checker confine it.

---

## What "trusted" means here

A component is in the TCB if a defect or compromise in it can violate a
system-wide invariant: memory safety, authority confinement, or the integrity
of the capability graph. Trust is a property of what a component can do to the
whole system, not of how important it is. A file browser is critical to daily
use and holds broad capabilities, yet is not trusted. It can only misuse what
it was granted, and revocation contains it. The compositor is trusted, not
because it is important, but because it mints seats and surfaces: a bug in it
can hand authority nobody granted.

Every execution scope carries a selected-provider executable manifest. Its
known entries retain exact identity and evidence, while a separate
`Complete(scope, evidence)` or attributed `Incomplete` result states whether
the list is exhaustive. Containment is reported as independent guarantees:
memory isolation outside shared authority, forcible termination, fault
containment, and bounded resource use. A mechanism receives only the
guarantees its admitted enforcement establishes.

An uncontained opaque in-process binary is necessarily in that address space's
TCB and makes its executable inventory incomplete: it may introduce or generate
code outside Cathedral's admission path. A checked adapter does not change that
fact. Cathedral safety profiles require acceptable completeness, evidence,
known identities, and containment before installation.

The trusted set is the union of six regions. Read top to bottom: it descends
from what sits below us, through the anchor, into the proved core, and out to
the distributed minters.

---

## 1. Below Cathedral: trusted, not authored by us

- **Platform firmware + the hardware root of trust.** On commodity x86 the
  firmware, ME/PSP, and DRAM-init blobs sit below the OS. Cathedral is the
  firmware's child and honors that sandbox. Measured boot anchors the chain in
  hardware. On an owned-firmware reference platform this region shrinks to code
  we authored (see the Omega boot brief's firmware seam), but the hardware root
  is irreducible.
- **The silicon.** Constant-time guarantees, capability tags (CHERI where
  available), and the IOMMU are hardware facts we depend on. `{hardware}` is a
  permanent member of the trust base.

*Source: `part_5_lifecycle/03_boot_and_trust_chain`,
`part_2_components/05_power_management` (below-SoC boundary).*

## 2. The anchor: the checker and its inputs

The deepest trust bottoms out in `{seed, checker, specs, hardware}`:

- **The proof checker.** Omega's own first-party lattice checker, the single
  component that re-checks every code-certificate and proof-certificate before
  admission. Auditing your own checker is the irreducible core. As AI-authored
  proofs scale (demonstrated by Anthropic's November 2026 Lean 4 lattice
  formalizations), separating the specification surface from proof bodies and
  replaying proofs in an independent minimal kernel (as `Comparator` + `nanoda`
  do for Lean) becomes the standard way to harden this leg of the anchor.
- **The bootstrap seed.** A hand-audited compiler seed, so no trusting-trust
  binary sits in the lineage.
- **The specifications.** The soft, load-bearing entry. A proof shows
  code-meets-spec, never spec-meets-intent; that gap is unformalizable. The
  specifications are kept small, legible, and tested, and "proven" is never
  sold as "correct."

*Source: `part_5_lifecycle/04_kernel_architecture` (the trust-base sharpening).*

## 3. `source/kernel/core/`: the proved kernel, trusted in full

`source/kernel/core/` owns privileged enforcement. The accepted
[ownership boundary](../spec/execution/updates.md#enforcement-and-orchestration)
separates these mechanisms from platform orchestration; proofs belong beside the
mechanisms they cover. This inventory is not an implementation-completeness claim.
Members:

- Capability grant arena, the live authority graph.
- Scheduler.
- Memory & address-space manager.
- IPC region & lease manager.
- Tickless timer subsystem.
- Trusted-time keeper.
- Executable admission, authorized mappings and task creation.
- Execution/entry and mapping-lifetime enforcement used by component replacement.
- Atomic authority transitions required by declared kernel operations, not a
  general storage/application transaction coordinator.
- Authoritative kernel observations and protected measurement mechanisms, not
  the entire attestation reporting workflow.
- Hardware-access broker (IOMMU / MMIO gatekeeper).
- Generic interrupt stub.
- Boundary-provider registry (only registered providers may mint host/hardware
  boundaries; it is the anti-escape-hatch).

*Source: `part_5_lifecycle/04_kernel_architecture`,
`part_1_authority/01_capability_lifecycle`, `part_2_components/*`.*

## 4. `source/contracts/`: the frozen ABI, trusted by definition

`source/contracts/` holds the capability vocabulary, syscall surface, wire
schemas, boot handoff, and manifest format. These are not executing code, but
they are the agreed definitions everything targets. A change here redefines
the platform, so the contract layer is trusted the way a constitution is: it
governs by being the reference, and evolves only by the versioned-interface
discipline.

## 5. `source/platform/services/`: the distributed minters

The trusted core is distributed across resource owners: a small set of
userspace services mint authority against the metal. Each lives in `platform/services/`
for navigability but is TCB, and each is meant to stay "small enough to be
TCB-worthy". The minimal-broker pattern (route tickets, never hold authority)
shrinks several of these.

| Service | Why trusted: what it mints |
|---|---|
| Compositor (root) | Mints seats and surfaces; the boundary provider for display/input hardware and the trusted path. |
| Network broker / demux | Mints flow capabilities; owns the single NIC path. The QUIC classifier loads into its router domain, so `RegisterClassifier` is privileged. |
| Storage / realm service | Mints realm roots and runs the `unseal` primitive; the origin of storage authority. |
| Warden (root) | Holds the secure-element device capability; the root key-manager. Non-root Wardens are contained. |
| Admission gate | The install-time re-check (manifest-vs-policy, re-verified proof certificates); held by the machine owner. |
| Authorized updater / launch-reference owner | Can select code for the scope it is authorized to update; installation power does not imply control of every running instance. |
| Attestation reporting service | Assembles authoritative observations under protected reporting/key authority; its claims remain part of the relying party's trust boundary. |

Component lifecycle owners coordinate replacement; storage services coordinate
transactions and recovery; loader services prepare candidates. Their trust scope
depends on actual authority and accepted claims. Moving this work outside the
kernel does not erase trust, and a service's assertion cannot replace kernel
enforcement. No universal update-convergence controller is part of this inventory.

*Source: `part_1_authority/07_sessions_and_login` (the distributed origin of
authority), `part_3_communication/01_networking`,
`part_6_human_surface/00_windowing_and_compositor`,
`part_1_authority/08_wallet_and_credentials`,
`part_7_governance/03_store_and_economic_control`.*

## 6. `source/kernel/boot/`: measured, pre-capability

The UEFI loader shim is tiny and measured. It is trusted because a compromised
loader compromises the measured chain, but it hands off to the proved core the
moment the capability world is constructed. Its authored surface is small by
design.

---

## Not trusted (contained-not-trusted)

Everything else is confined by construction:

- **All drivers.** IOMMU-confined; a compromised driver kills its device, not
  the machine.
- **All applications.** Capability-confined; they hold only granted, revocable
  authority (file browser, shell, task manager, browser, legibility agent).
- **All checked Omega libraries.** Ordinary linked code with no ambient
  authority. Opaque native libraries are rejected or isolated; an admitted
  uncontained one joins the containing scope's TCB and marks its manifest
  incomplete.
- **The inference model / AI agents.** The model is a tool holding no
  authority. The agent is the principal, and injection is contained by
  minimizing its standing authority (never eliminated, but bounded).
- **Telemetry collectors, foreign/legacy code, the compatibility box.** Walled;
  foreign binaries run behind the hardware wall with no proof guarantee.

The line is not intra-vs-cross-app; it is proven-connected-graph vs unproven
boundary. Proof, and therefore trust that can be earned rather than assumed,
stops at the first unproven or foreign node.

---

## Keeping this list accurate

- This document is the one place the trusted set is enumerated, and every
  entry cites the chapter that puts it there. When a chapter adds or removes a
  minter, update this map in the same change.
- Each trusted service also declares its status in its own manifest. A service
  in `platform/services/` whose manifest claims minting authority but is not listed here
  is a discrepancy to resolve, not a silent grant.
- The standing pressure is to shrink this list. Every minter that can be
  reduced to a ticket-router holding no authority itself should be, and moved
  to the contained set.
