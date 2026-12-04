# Program isolation

## Hardware-separated programs

Independently isolated programs run in hardware-separated address spaces on
MMU-based targets. This applies to applications, matrices, and platform
providers alike. Shipping with the OS, using Omega, or passing compiler checks
grants no exemption. The privileged kernel enforces these boundaries and does
not require separate address spaces for its internal modules.

Separate programs may use explicitly authorized shared mappings, with
permissions and lifetimes enforced at hardware page granularity. Checked
shared-memory protocols and trusted providers do not give arbitrary native
writers sub-page isolation or justify merging independent protection domains.

Kernel page-table layout and side-channel policy are governed separately and
must preserve this isolation contract. The
[matrix lifetime](components_and_matrices.md#matrix-failure-and-subtree-lifetime)
and [execution budget](../resources/execution_budgets.md) contracts apply
independently of address-space separation.

## Future capability hardware

Single-address-space compartmentalization is outside MMU-based targets and would
require capability hardware such as CHERI. Before admission, any CHERI design
requires its own specification and evidence for compartments, authority,
scheduling, teardown, and interoperability.

## Translation cache optimizations (PCID)

On x86-64, PCID is an optional hardware optimization. With sound PCID allocation
and TLB invalidation, the kernel enables PCID automatically whenever CPUID
advertises support and falls back to standard `CR3`-flushing address-space
switches when the CPU or virtual machine does not expose PCID. PCID does not
alter the separate-address-space isolation boundary.
