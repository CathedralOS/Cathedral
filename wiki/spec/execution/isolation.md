# Program isolation

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | Partial |
| Last reviewed | 2026-12-01 |

## Hardware-separated programs

On 2026-10-23 the owner decided that independently isolated programs run in
hardware-separated address spaces on current MMU-based targets. This applies to
applications, matrices, and platform providers alike. Shipping with the OS,
using Omega, or passing compiler checks grants no exemption. The privileged
kernel enforces these boundaries and does not need separate address spaces for
its internal modules.

Single-address-space isolation using proof-carrying code is removed from the
architecture and roadmap; the owner judged it neither ergonomic nor viable for
Cathedral. It is not an optional admission path waiting on a proof threshold,
nor an aspirational target for the Omega port.

Separate programs may still use explicitly authorized shared mappings, with
permissions and lifetimes enforced at the actual hardware page granularity.
Checked shared-memory protocols and trusted providers remain useful, but they do
not give arbitrary native writers sub-page isolation or justify merging
independent protection domains.

## Future capability hardware

Reconsidering a single address space requires CHERI hardware under the owner's
current direction. That is a future hardware-dependent option, not an accepted
CHERI port or a claim that CHERI alone provides every needed guarantee. Before
admission, any CHERI design requires its own specification and evidence for
compartments, authority, scheduling, teardown, and interoperability.

## Translation cache optimizations (PCID)

On 2026-12-01 the owner settled x86-64 PCID policy. PCID is an optional hardware
optimization: once implemented with sound PCID allocation and TLB invalidation,
the kernel enables it automatically whenever CPUID advertises support and falls
back to standard `CR3`-flushing address-space switches when the CPU or VM does
not expose PCID. Testing the PCID path on hardware and hypervisors that expose
it (such as WHPX or KVM) while software emulators exercise the non-PCID fallback
is acceptable. PCID does not alter the separate-address-space isolation
boundary.

## Evidence and limits

The [Rust machine boundary](../../../source-rs/kernel/arch/README.md) implements
x86-64 and AArch64 address spaces and execution primitives for the reference
lab, and the current task model enforces hardware isolation. This contract does
not freeze the syscall ABI or certify every implementation detail.

Separate address spaces do not settle kernel page-table layout or side-channel
policy; once implemented, PCID follows the feature-detected rule above. Those
areas must preserve this isolation contract and carry their own evidence. The
[matrix lifetime](components_and_matrices.md#matrix-failure-and-subtree-lifetime)
and [execution budget](../resources/execution_budgets.md) contracts still apply.
