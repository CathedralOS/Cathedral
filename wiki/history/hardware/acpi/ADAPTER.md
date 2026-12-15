# Later Cathedral ACPI adapter contract (ACPI-007)

**Status: specification only.** This document defines the future adapter's requirements; it installs no provider, issues no grant, maps no memory, and touches no hardware. The existing [fixed-table](tables/fixed.PORT.md) and [topology](tables/topology.PORT.md) libraries still return plain copyable data. Proposed outcome names below are review terms, not implemented Omega declarations or grant constructors.

## Governing contracts and current implementation boundary

This adapter follows Cathedral's [capability model](../../../design/part_1_authority/00_capability_model.md), [capability lifecycle](../../../design/part_1_authority/01_capability_lifecycle.md), [hardware foundation profile](../../../design/part_0_foundations/03_hardware_foundation_profile.md), and [driver model](../../../design/part_5_lifecycle/02_driver_model.md). It uses Omega's contracts for [authority establishment](https://github.com/CathedralOS/Omega/blob/7c4e09cba19342a2669127454f8bb2636b6c51ec/wiki/spec/resources/authority.md), [extent conservation and mapping](https://github.com/CathedralOS/Omega/blob/7c4e09cba19342a2669127454f8bb2636b6c51ec/wiki/spec/resources/extents.md), [placed access](https://github.com/CathedralOS/Omega/blob/692a94b5d0922df484a433d81832357753b19a7d/wiki/spec/resources/placed_access.md), [device custody](https://github.com/CathedralOS/Omega/blob/7c4e09cba19342a2669127454f8bb2636b6c51ec/wiki/spec/resources/device_access.md), and [carry](https://github.com/CathedralOS/Omega/blob/9eca887cb51cae6282d6c5d49c2cc13f192f47cd/wiki/spec/resources/carry.md), reviewed at Omega `eaa7993a23623cd8fabf45350340479c5c9c7879`.

The [current root adapter](../../../../source/kernel/core/memory/extent.omg) satisfies `ExtentRootProvider::grant`; calling it directly does not create a grant. The [boot charter](../../kernel/charters.md#early-boot-scope) leaves occurrence-scoped ownership receipts, physical-space/right/backing facts, and full firmware handoff unfinished. Existing checked PIC/PIT/x2APIC helpers have `PortIo` or `MachineControl` reach, which is not a per-device grant. Neither bootstrap geometry nor a parsed ACPI address can fill those gaps by assertion.

The confined parser lives in `libraries/acpi` and takes initialized bytes. Future public broker interfaces belong in `contracts`, privileged issuance/mapping/IRQ lifecycle code in `core`, and device placement and protocols in `drivers`. This spec adds no dependency from libraries or drivers into `core` internals.

## Firmware identity

Apply the [firmware compatibility contract](../../../spec/boot/firmware_compatibility.md)
when installing the host objects for an AML namespace. The selected platform
profile supplies the name and verified interface groups before the first
initialization method runs. Individual device drivers cannot change these
answers. Keep the pinned interpreter's Windows responses out of generic
namespace construction.

Check native `_OS`, an unknown query, bare OS names and an unapproved
Windows version query. For each supported group, test both the affirmative
answer and the resulting device behavior. Include a fixture that hides a
required device unless the OS claims a foreign identity. Native qualification
must report that device as unsupported without changing identity.

The [hosted native profile](pipeline/PORT.md#native-identity) supplies
`"Cathedral"` and advertises no interface groups. Use the completed device
walk to check each required path. An unavailable path fails that requirement.
A failed walk retains its own error. Boot and live providers remain separate.

## Inputs that must remain separate

| Input | Establishes | Does not establish |
| --- | --- | --- |
| Parsed table snapshot and ordered facts | Checked bytes, lengths, checksums, and parser interpretation | Authentic firmware, resource ownership, device match, or permission |
| Broker's live platform/device record | Stable device instance, ownership lineage, configuration epoch, and supported profile | Permission for an arbitrary caller |
| Specifically named held parent grant | Its provider, principal, space, range, rights, lease, and derivation lineage after redemption | Rights outside that grant, or another grant found by search |
| Caller request and manifest ceiling | Requested operation and the principal's maximum allowed category | Held permission or automatic approval |
| Selected layout/access plan and provider supply | Compatible geometry, primitive ops, and observation rules once verified against the real resource | Device match or new ownership from plan construction alone |

A table address, APIC ID, PCI BDF, GAS address-space number, copied `ObservedBootApic { known: true, ... }`, checksum, or digest is plain data. Reconstructing it never recreates provider identity, routed qualification, a runtime instance, a lease, or a live generation. Checksums catch the parser's defined corruption class, not forgery.

The broker records the table's snapshot identity, source offsets, and interpretation profile beside the device/configuration epoch. These are audit coordinates, not bearer credentials; matching cached coordinates never skips rechecking the live provider record. CPU hotplug, device replacement, reset, rebalance, or resume can invalidate the association even when the same numeric ID or address returns.

## Discovery before granting device access

1. The boot/platform owner obtains table-read access through its real ownership path. An RSDP, RSDT, or XSDT pointer never authorizes the next read. Before following any pointer, check the entire requested range against a separately held source claim and the physical-address profile (distinct from virtual canonical-address checks).
2. Read the bounded header, check its advertised size against the 4096-byte profile and provider range, and take the full snapshot under the provider's coherence/version rules. Oversized tables fail explicitly; never return a truncated prefix as complete.
3. Parse private initialized bytes. A hostile writer requires a private copy or completed write revocation. Copying makes parsing memory-safe, but a possibly torn copy does not prove a coherent firmware version or device match; without that evidence, issue no grant.
4. Keep firmware ownership classes separate. ACPI reclaimable storage becomes reusable only through the owner's reclamation rules after all borrows and users end. NVS, runtime, and retained regions stay with their owners; parsing and checksums never reclaim source memory.
5. Emit candidate facts only. Root-table walks need bounded visits, duplicate/cycle handling, a copied-byte cap, and explicit failure when limits run out. Existing single-table parsers do not implement those traversal controls.

Discovery can use a narrow table-read grant without giving the parser register, controller, or broker issuance rights.

## Concrete attenuation transaction

Every derivation names one held parent capability (owned by the broker or an authorized delegator), one stable device instance and configuration epoch, and one operation. Never search the capability graph for an equivalent grant.

An ordinary driver need not own the broker's physical extent. It invokes a held, device-scoped broker capability while the broker supplies its own physical or I/O ownership. Both the redeemed request capability and the broker's source ownership bound the derived grant. The provider retains its source borrow and lifecycle dependency; delegating an operation handle never duplicates linear byte ownership. The grant ledger and provider record track both dependencies, and losing either blocks use. This spec authorizes no ambient request endpoint or new root issuer.

1. **Redeem and identify.** Authenticate the calling principal from its execution context, validate the named handle, lineage, lease, and live generation, and check the device instance and configuration epoch. Check the request against the principal's manifest ceiling at insertion. Unknown or stale candidates never trigger hardware probes.
2. **Normalize the complete footprint.** Record space, base, length, transfer width, alignment, observation mode, operation, and any implicit container or page footprint using nonwrapping interval arithmetic (including one-past-end). A GAS bit width, ECAM function base, or I/O-APIC base alone does not define all touched bytes; the device contract supplies the true footprint.
3. **Check containment and compatibility.** The full physical footprint must lie inside the held parent range in the same space and backing lineage. Requested rights, operations, reach, lifetime, and carry permissions must be subsets of the parent's supply and Cathedral policy. Reject oversized requests rather than widening or partially executing them; a smaller request may still succeed.
4. **Preserve conservation.** Use a permitted borrow for a call-scoped subrange. For transferred owned ranges, split the parent under exact content conservation and keep or return every complementary piece. Dropping rights never creates or discards byte ownership. Never merge ranges across different spaces, eras, providers, or mere numeric adjacency.
5. **Choose enforcement.** Use a mediated fallible broker call whenever a direct mapping cannot enforce the promised restriction. A direct mapped grant also needs destination virtual-space permission, exact source ownership, accepted translation/cache policy, completed activation, and a compliant lifetime model. Mapping metadata or a pure PTE check is only a candidate until the provider receipt confirms installation.
6. **Bind interpretation.** Create `Placed<P, T>` only over the verified range/borrow with provider-bound `ResourceProfile` supply and a separate schema-to-device match. Provider, plan, device instance, mapping era, and field/operation must agree. Omitted fields stay inaccessible; add no generic cast or public base-plus-offset primitive.
7. **Publish only completed grants.** Insert the derived grant at the receiver's authorized endpoint, recording the parent edge and restricted rights/lifetime only after provider setup finishes. Never return a proposal, pending mapping, or partial plan as a live capability.

Any page-rounded mapping brings the whole page into enforcement analysis; never borrow neighboring bytes by address coincidence. If hardware isolation exposes extra registers or operations, keep the mapping inside the broker and expose mediated operations, or reject. A foreign component with a writable MMIO page is not confined by an Omega accessor type it does not obey.

## Resource-specific admission

| Parsed fact | Additional evidence and initial restriction |
| --- | --- |
| SDT/RSDP physical table range | Read-only source ownership and coherent snapshot/version. No write, allocation, execute, or firmware-call rights. |
| GAS SystemMemory | Real device/register identity, full container footprint, and accepted External observation/width/alignment. GAS space zero does not mean Stable RAM. |
| GAS SystemIo | I/O-port parent and accepted port profile. Check the full interval against the target's port-space bound; never truncate a u64 GAS address to a port operand. Physical-memory grants cannot substitute. |
| GAS PciConfigSpace | Decode and validate device/function/register coordinates, then redeem the broker's matching segment/bus/function config permission. Never treat the packed GAS value as a physical address. |
| Other GAS spaces, including FFH and OEM | Keep as facts; return unsupported unless a separately accepted provider defines that exact space and operation. `gas_from_raw` recognition is not provider support. |
| MCFG region/function | Unique matching segment/bus interval, checked bus-zero-relative ECAM offset and full register span, parent config ownership, device match, and allowed operation class. Default to mediated reads/queries; BAR changes, bus mastering, reset, and routing writes stay separately gated. |
| MADT local APIC / x2APIC / I/O APIC / GIC | Match machine/controller profile and real CPU/device instance. x2APIC MSR access is not MMIO. Check duplicates, conflicting overrides, controller compatibility, and supported entries before building a live config (the current ordered extractor skips global checks). |
| MADT CPU and boot identity | Match table order/flags against an independently observed CPU identity. An enabled bit does not prove a CPU is running. Starting a CPU needs separate executable, stack, machine-control, and lifecycle grants. |
| MADT interrupt source/NMI | Translate GSI/polarity/trigger facts via an accepted routing policy. A GSI is not an installed vector or IRQ endpoint. Core owns NMI policy; never delegate NMI as an ordinary driver interrupt. |
| FADT PM timer / HPET | Preserve hardware-reduced suppression and device register semantics. Initially grant only counter/query reads; reading a timer never grants programming, interrupts, power transitions, or trusted-clock status. |
| Wake mailbox, FADT reset/sleep or SMI command | Facts only here. State-changing use needs separate system-control permission and a bounded protocol; discovering the address never enables it. |

MMIO or PCI config grants never imply DMA. DMA requires separate RAM ownership, direction, IOMMU confinement, and exact borrow/completion receipts. Never enable bus mastering before confinement, and never treat a completion bit alone as proof of device release. This spec adds no DMA operations or completion constructors.

External registers stay External. A destructive read needs a whole-container take/snapshot contract; a read-only grant never silently allows side effects. W1C, FIFO, selector/data pairs, and posted-write flushes need explicit device protocols. Never infer read-modify-write or Atomic rights from bitfield layout, exclusive borrows, or CPU fences.

## Example: narrow ECAM query

Suppose an MCFG record gives base `0x80000000`, segment `0x1234`, and buses `0x80..0xff`. Bus `0x80`, device 0, function 0 has base `0x88000000` (the range start is not subtracted). A 4-byte register at offset `0x100` touches `[0x88000100, 0x88000104)`.

The broker needs a live config-space parent covering that interval, a matching device/config epoch, and permission for that 4-byte read. Mapping the containing page `[0x88000000, 0x88001000)` needs separate mapping ownership. If direct mapping would expose forbidden control registers on that page, the broker performs the narrow read itself and returns detached data, giving the caller neither the rest of the page nor reset/DMA rights.

A pure zero-offset query can preserve a base at `u64::MAX`, but any multi-byte read past the address-space bound fails; checking only the first byte is not enough.

## FACS Global Lock exchange

The ACPI library computes an expected word, desired word and action from an
observed 32-bit FACS Global Lock. Acquire sets Owned and sets Pending if
firmware already owns the lock. Release clears both bits and returns the
notification action when Pending was set. Both preserve bits 2 through 31.

A provider holding the FACS authority must compare and exchange the full word
atomically. The reported action applies only after a successful exchange. On a
mismatch the provider must read the current word and recompute. Waiting for a
release, notifying firmware through PM1, AML-side mutex ownership and
reentrancy all belong to the provider. A proposed exchange itself grants no
access and changes no firmware state.

All four low-bit combinations matched the pinned Rust interpreter's two
original FACS operations for five reserved-bit patterns. A test-only accessor
in a scratch checkout supplied the initial value and observed the word and
Boolean returned by each operation on the upstream synthetic FACS.
[Exchange values](../../../../source/platform/libraries/acpi/tables/fixed/facs_lock.omg) · [Forty native checks](../../../../tools/checks/acpi/operator/fields/firmware_lock.omg)

The [pure ownership model](../../../../source/platform/libraries/acpi/tables/fixed/global_lock.omg) combines those word
transitions with a provider's serialized local state. A provider must identify
the caller from its own execution context. Keep the local mutex held while
waiting for firmware or retrying a compare. A matching acquire that found
Owned set has only requested a firmware release. Wait for that release and
retry before recording local ownership.

If the platform provider has established that the platform has no FACS,
`acquire_without_facs` and `release_without_facs` model only its local
reentrant mutex. The provider still serializes callers. An unavailable
mapping, an unreadable word or a failed exchange leaves the firmware path
unresolved. None establishes absence. Local-only and firmware-backed
ownership cannot be interchanged during a hold.

An acquisition by the current owner increases the local depth up to 64.
Releasing an inner acquisition also stays local. A different caller gets
`Timeout` on a poll or `WaitForOwner` with its supplied timeout. It cannot
release the lock. A final release requires an observed Owned bit. Only a
successful compare can return a new owner or a notification decision through
`after_exchange`. On `Retry`, discard the proposal and read the word again.
These decisions use plain data and do not implement synchronization.

## Lifetimes, revocation and recovery

Each grant records holder instance, parent chain, backing/device identity, source and destination spaces, allowed interval/operations, config/mapping era, expiry condition, and carry limits. Borrows cannot outlive their parent. Delegation stays subordinate to the parent; transfer uses atomic handoff. Restarts, saved handles, or identical replacement hardware never revive an old grant; reboot requires revalidating against the new platform instance.

Keep two enforcement modes explicit:

- **Mediated revocable operation.** The provider checks the live grant on every call or bounded chunk and returns a typed revoked/expired error before starting rejected work. In-flight effects follow the operation contract; revocation never pretends a committed physical write rolled back, and later calls never silently replay on a replacement device.
- **Direct placed view.** Its lease prevents asynchronous invalidation while live. Primitive accesses perform no per-access generation check and have no recoverable fault path. Polite revocation stops new borrows, requests retirement, and waits for active views and calls to finish. Grants needing asynchronous rejection must use a fallible provider protocol. Hard teardown of a hostile or failed domain is a fault containment boundary, not normal continuation through a live Omega view.

Retirement closes new requests, drains or contains users, resolves interrupt and DMA dependencies, ends placed borrows, tears down mappings, and waits for cross-core and IOMMU invalidation acknowledgements before reusing storage or IDs. CPU-affine grants keep their affinity; suspension or migration is allowed only when the carry contract and runtime preserve it. An interrupt root cannot inherit a blocking drain from ordinary task cleanup.

Invalidating a generation alone neither unmaps pages nor stops DMA. If release, reset, shootdown, or quiescence cannot be proved, retain the pending recovery ownership and quarantine the resource—never return a reusable range or report clean completion. Never recreate root, device, or session instances from an era integer after failure. Reset is a core containment operation, and shared reset domains can affect siblings.

Cathedral's capability model specifies lazy ancestor-generation checks, while one lifecycle section describes an eager subtree walk. This adapter requires transitive invalidation and the active mapped-resource teardown above without settling that doc mismatch or depending on a specific traversal cost.

## Rejection contract

Before touching hardware or issuing a grant, keep the candidate intact and return moved claims unchanged (or end exact borrows) on:

- malformed, oversized, or incomplete input, unsupported profile/provider, or exhausted walk budget;
- missing parent, wrong principal/device/space, expired/revoked lineage, or stale config;
- out-of-range or overflowing footprint, misalignment, ambiguous/overlapping region, or insufficient rights;
- unsupported observation/operation, schema/device mismatch, missing correspondence, or invalid carry/lifetime;
- missing virtual destination rights, incompatible page exposure, or incomplete mapping evidence.

Keep these ordinary data rejections distinct from provider trust violations and hardware faults. Reject static plan/supply mismatches at check or install time. An accepted primitive write commits its hardware effect; a physical fault follows its crash contract instead of inventing a transactional rollback. Failures mid-protocol keep live recovery inputs and report exact remaining cleanup steps rather than returning an untouched grant.

Missing a grant never falls back to a zero/null hardware access. Unknown ACPI entries may remain in the discovery report without granting access or being picked as supported devices.

## Integration gates and review evidence

The future implementation must pass these tests with a synthetic provider before touching live hardware; **none of these adapter tests has run in this specification milestone**:

| Required test | Observable acceptance criterion |
| --- | --- |
| Reconstructed grant/profile/receipt and cross-space substitution | No access event or live capability; original ownership returned |
| Exact subrange and rights reduction | Full footprint contained; complementary owned ranges conserved; child cannot regain dropped rights |
| Page/container expansion beyond grant | Mediation or rejection; no widened mapping |
| ECAM end overflow, malformed GAS port, overlap and stale device epoch | Typed rejection before access; no truncation, first-match fallback, or stale reprobe |
| Hostile snapshot mutation / firmware ownership change | No unproven coherent-version claim or premature reclaim |
| Revocation before operation / during in-flight protocol | Pre-start rejection or declared pending-effect recovery; no silent replay |
| Outstanding placed view, DMA loan or cross-core invalidation | No retirement or reuse until every pending requirement finishes |
| Reset failure, CPU affinity mismatch, unsupported unknown entry | Quarantine or explicit refusal without creating substitute rights |

Reviews must keep the source-table evidence, target/device profile, parent/child lineage, principal/manifest decision, provider and placement IDs, footprint, lease/era transitions, and success/rejection ownership outcome. Audit IDs never replace the evidence they index.

Remaining work covers real boot ownership handoff, broker interfaces and provider acceptance, device correspondence, full placement/lowering, mapping activation/teardown, IRQ setup, IOMMU/reset lifecycle, and integration tests. This document adds no placeholder schema whose fields could be mistaken for live capabilities.
