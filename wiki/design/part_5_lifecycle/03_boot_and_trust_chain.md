# Chapter 03: Boot, Trust Chain & Recovery

> How the system comes up provably from a hardware root of trust, and how it survives a bad update without bricking.

## The Legacy Model

Boot is a chain of stages that neither trust nor verify one another. Firmware loads a bootloader, which loads a kernel, which loads userspace; each hop typically checks nothing, or runs a Secure Boot signature check that stops at the kernel and ignores the live component graph. Recovery is bolted on afterward: a separate partition that can go stale, a factory reset that wipes user data, and rollback logic glued into the updater rather than built into the system. The result is every operator's worst failure—a half-applied update that bricks the machine with no path back.

## The Cathedral Model

Cathedral boots along a continuous **measured** trust chain from a hardware root of trust through firmware, bootloader, kernel, and every privileged component. Each stage verifies and measures the next, producing measurements ready for remote attestation ([[audit_compliance_provenance]]). Recovery and rollback protection carry equal weight: an OS that bricks during an update is dead, so detecting a bad boot, rolling back to a known-good image, and recovering from a half-applied update are core design requirements.

### Confidential computing: distrusting the host

Confidential computing protects a workload from the machine running it. Measured boot proves to a relying party what booted and blocks unauthorized code on your hardware. Confidential computing flips that threat model: it treats the machine's owner—a cloud operator, hypervisor, administrator, or someone with a DRAM probe—as the adversary. Hardware Trusted Execution Environments (Intel TDX, AMD SEV-SNP, ARM CCA Realms) enforce this at VM granularity with encrypted, integrity-protected memory, and attestation proves the workload runs inside a genuine TEE on real silicon.

This matters to Cathedral in two ways:

- **Cathedral as the guest.** The entire OS can run inside a confidential VM so a hostile cloud host cannot inspect or tamper with it. Attestation then proves not just "this image booted" but "this image booted in a TEE the host cannot see into" ([[audit_compliance_provenance]]).
- **Cathedral as the host.** A component can receive memory the rest of the system—including privileged code—cannot read. That adds **attestation-gated** capabilities: a grant released only to a requester proving it runs inside a measured, genuine TEE. A remote service can hand over a secret based on where and how the component runs instead of a password.

Two tensions come with it:

- **It shifts trust toward the silicon vendor.** You must trust the CPU vendor's TEE design and microcode, despite a long history of TEE side-channel breaks.
- **It cuts against Cathedral's thesis.** Cathedral promises observable, introspectable behavior, while a confidential component is opaque by design—you cannot trace, debug, or audit its internals from outside ([[observability_and_introspection]], [[debugging_and_tracing]]). Policy must explicitly name which components may be confidential and what observability the operator gives up in return; it is never a default.

### The decided mechanism

The measured chain ends at the static TCB, which then reports the dynamic graph. Because the live authority graph changes constantly, boot measurement cannot cover it directly, so attestation splits in two. **Static measurement** hashes and extends each boot stage into the hardware root: firmware, a minimal loader shim, the proved-Omega core, and the **privileged component manifest**—the bounded TCB from [[kernel_architecture]], not merely "the kernel". **Dynamic attestation** lets that measured-good core report the live authority graph it already tracks ([[observability_and_introspection]]), signed with a key sealed to the good boot. Because measurement covers the reporter and the reporter tracks the runtime, attestation extends transitively to the dynamic graph. This composes with the build root: Omega's bootstrap lattice proves the image is correct, and measured boot proves which image is running. Together they attest that a correct image is running; neither can prove that alone.

Without a hardware root, the device degrades honestly and never fakes attestation. Measured boot and sealed-to-boot keys require external hardware—a TPM, secure element, or SoC fuses. Because a trust root must sit outside what it attests, a device without one cannot prove its state to anyone else. It falls back to a software signature chain (if firmware holds an immutable key) and a passphrase-derived disk key supplied by the user at boot: workable, but without anti-tamper or measured unseal. Its attestation surface must report "no hardware root, integrity is software-only." Self-reports never pose as attestations.

Confidential computing is a hardware feature Cathedral exposes, not a software layer it invents. Only silicon—a hardware TEE (TDX, SEV-SNP, CCA) or a future capability-ISA whose read barrier even ring 0 cannot cross—can hide memory from the OS owning the page tables. When silicon enforces opacity, losing internal observability is a hardware fact rather than a policy whim. Cathedral's part stays small: expose the TEE as an opt-in component property (like placement and isolation classes), and let hardware attestation quotes gate capability grants. External attribution stays automatic because a confidential component still holds capabilities through the OS—the authority graph still shows that it exists, what it holds, and whom it talks to; only its internals stay dark. Because it blocks internal tracing and adds the vendor's TEE and microcode to the TCB, it stays rare, opt-in, and fenced. On a custom capability-ISA, it collapses into an ordinary capability.

A hardware monotonic security floor reconciles rollback with anti-downgrade. You can roll back to the hardware anti-rollback counter, never below it. The floor advances only on security-critical releases, keeping normal rollbacks free while hardware blocks downgrades to known-vulnerable images. The recovery image must stay at or above that floor so it never becomes a downgrade hole.

Un-brickable recovery reuses storage A/B and mirroring rather than inventing new machinery. The recovery image lives in an immutable mirrored placement—the "recovery is the degenerate one-copy mirror" case from [[filesystem_as_database]]—updated A/B with an atomic root flip. Because updates are transactional, power loss leaves either the old or new recovery image intact, never half-written. Driven by the firmware boot-attempt counter, boot tries good, then fallback, then recovery.

The trusted boundary is clear: firmware is assumed below us, one tiny loader shim bridges firmware handoff to the proved core, and everything above is proved Omega built by checking. The measured chain covers all of it.

## Concerns & Design Space

- **Secure boot & measured boot.** Each stage verifies the next stage's signature and extends its hash into a hardware register, making the booted state both authorized and attested. Because boot, firmware, and OS-image roots are long-lived, prefer hash-based signatures (such as SLH-DSA) or cross-foundation hybrids over relying solely on structured-lattice signatures (ML-DSA), and size boot manifests and envelopes for variable-length, multi-kilobyte suites (per CIRG Statement 1 on Anthropic's November 2026 structured-lattice findings).
- **Bootloader & component verification.** Verification does not stop at the kernel; boot also measures the privileged component set ([[kernel_architecture]]).
- **Recovery partition & bricked-update recovery.** Keep a known-good fallback the updater cannot corrupt, and detect and reverse any half-applied update ([[updates_and_hot_swap]] rollback).
- **Rollback protection.** Block attackers from forcing a downgrade to an older signed, vulnerable version while still allowing legitimate rollbacks.
- **Factory reset & device enrollment.** Reset cleanly to an attested baseline and enroll the device into an org or identity on first boot ([[identity_and_principals]]).
- **Disk encryption.** Seal keys to the trust chain so they unseal only on a measured-good boot ([[secrets_and_keys]]).
- **Remote attestation & firmware trust.** Relying parties can verify what booted, including the firmware layer in the measured chain.
- **Confidential computing.** Encrypted-memory TEEs (TDX, SEV-SNP, CCA) let a workload distrust its host and enable attestation-gated capabilities, trading directly against internal observability ([[observability_and_introspection]]).

## Key Questions

- What is the hardware root of trust (TPM, secure element, SoC fuses), and what does Cathedral assume versus require? Cathedral needs a hardware root for attestation and falls back to software-only integrity without one.
- Where does the measured chain end: at the kernel, privileged components, or the full live authority graph? At the static TCB; the measured-good core reports the live graph transitively.
- How do legitimate rollback and anti-downgrade coexist? Through a hardware monotonic security floor that advances only on security-critical releases.
- What is the minimal recovery image, and how do updates avoid bricking it? A storage A/B mirror placement updated with an atomic root flip.
- Which components may be confidential (host-opaque), and what observability do we give up ([[observability_and_introspection]], [[debugging_and_tracing]])? Confidentiality is an opt-in hardware feature exposed via attestation-gated capabilities with automatic external attribution; per-component policy is not yet fixed.

## Omega Leverage

- **Capabilities as values** turn the unseal key, recovery authority, and enrollment grant into explicit held authorities instead of ambient firmware powers ([[secrets_and_keys]]).
- **Authority-flow and boundary reports** enumerate the boot-time TCB, so measured boot attests the exact privileged component manifest the build produced.
- **Normalized schema and artifact identities plus signed provenance** ([[package_system]]) give rollback protection permanent facts to compare without confusing compatibility with identity.
- **`reaches` ceilings** bound what early-boot components can do before the full capability runtime is up.
- **Checked materialization and checked assembly** govern installing admitted loader artifacts and AP trampolines; eligibility is proved before install and cannot be forged from raw bytes, separate from later component replacement.
- **External-root reports** declare boot, exception, interrupt, and AP entries as explicit analysis roots even though no ordinary Omega caller invokes them.
- Omega does not model a hardware root of trust or attestation primitives; Cathedral specifies the sealing and measurement boundary against real silicon.

## Open Questions

- How much of early boot can be proved Omega versus a tiny trusted firmware/loader boundary, and how small can that residual TCB get?
- What is the trust and recovery story for firmware itself, which sits below everything Cathedral controls?
- Is running Cathedral inside a confidential VM, or hosting confidential components, worth the protection against a hostile host given TEE side-channel history and lost observability?

## Related
- [[secrets_and_keys]] — hardware root of trust, sealed keys, disk encryption.
- [[updates_and_hot_swap]] — rollback and half-applied-update recovery.
- [[kernel_architecture]] — what the measured chain must cover.
- [[identity_and_principals]] — device identity, enrollment, attestation subject.
- [[audit_compliance_provenance]] — measured boot and attestation as evidence.
