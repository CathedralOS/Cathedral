# Memory budgets and allocator delegation

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | Partial |
| Last reviewed | 2026-10-26 |

## Scope and ownership

On 2026-10-25 the owner ratified hierarchical backing budgets, direct bounded
delegation, and optional allocator interposition. A matrix can divide its memory
authority among children without routing every allocation through its own
process. The kernel enforces grants, conservation, mapping rights, and lifetime;
userspace chooses allocation strategy and admission policy. The 2026-10-26
ordinary-backing contract below fixes observable allocation guarantees, not
syscall names, manifest fields, allocator algorithms, or wire protocols.

An allocator may live in a local library or in a separate service. A service can
manage a granted pool of physical backing and delegate slices of it without
holding a readable or writable mapping itself. Actual access must match the
promised custody: a provider cannot keep unrestricted write access while
granting exclusive client access. Hardware isolation follows
[IPC mapping granularity](../communication/ipc.md#shared-regions-and-capacity),
not byte-sized slices inside a single page.

## Ordinary backing allocation

A caller requests a positive minimum usable byte count. On success, the provider
returns at least that many bytes with its promised alignment and access;
otherwise it refuses explicitly. Supported requests are requirements, not hints,
though support never guarantees free capacity or admission under the caller's
budget. A zero-byte request fails without allocating. Libraries can represent
empty collections without backing, and this rule does not forbid zero-length
views or empty residual extents elsewhere in Omega.

The Omega-facing result is the existing linear `Extent`: `base: address` and
`length: u64`, carrying its actual backing, address-space, access, provenance,
and lifetime qualifications. `length` covers the entire usable range granted to
the caller, including any exposed rounding; hidden provider slack outside that
extent grants no access. Do not add a `MemoryBacking` wrapper with duplicate
size or alignment fields for the same range. Numeric geometry alone grants no
authority; see Omega's
[extent contract](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/resources/extents.md).

Ordinary backing uses the chosen provider's documented standard page alignment;
there is no single universal page size. When a provider offers specialized
alignments, it must actually support them and either satisfy or refuse each
request, never silently weaken it. Providers need not offer an arbitrary
power-of-two request API or a speculative enum of exotic alignments. Standard
alignment is guaranteed by contract, so callers need not validate successful
results to check whether the provider honored it. Callers can inspect concrete
alignment from `base`, though a stricter alignment proves neither huge-page
backing nor physical contiguity. Object allocators may place smaller aligned
objects within the granted range.

For example, a provider with 4,096-byte standard alignment may satisfy a
6,000-byte request with an aligned 8,192-byte extent. All 8,192 bytes are usable
under the returned rights, not an undocumented extra allowance. Rounding and
address-range arithmetic must check for overflow; overflow or unsupported size
or alignment refuses instead of wrapping, underallocating, or granting weaker
rights. Internal allocation size and rounding strategy remain provider choices.

Fresh ordinary allocations zero every byte across the entire usable extent
before exposing it, including exposed padding and rounded slack. Recycled
physical backing must satisfy the same rule; later writes by the recipient never
excuse leaking a prior owner's data. Ordinary backing is writable and
non-executable. Installing executable code requires its own authorized path;
allocation never silently grants execution or arbitrary sharing. These defaults
do not overwrite an existing buffer received through a resource grant, do not
describe imported or device memory, and do not require every local object
allocator to re-zero bytes it already holds.

Zero bytes do not prove arbitrary typed validity. Establishing a typed structure
still follows [typed establishment and custody](../communication/ipc.md#service-owned-layout-and-typed-establishment).
Backing and induced metadata stay funded under the rules below. A failed or
partial allocation must preserve conservation, release only discharged
reservations, and never publish an extent until its backing and zeroing hold.

## Conserved hierarchical budgets

A matrix's backing envelope bounds allocations charged to it and its
descendants. Delegation divides available funding; it never duplicates it. For
example, a 256 MiB envelope can assign 128 MiB to one child, 64 MiB to another,
and keep 64 MiB. Those are shares of the same envelope, not extra budget on top.
Descendant delegation obeys the same rule.

Accounting separates unused capacity, outstanding allocation reservations,
delegated capacity, and retained charges. The same capacity cannot fund
concurrent operations twice. Partial failure returns only resources actually
released and reservations no longer owed. Changing or retiring an account never
erases live obligations or lets another child spend them. Exhaustion refuses the
request without borrowing a sibling's grant or raising an ancestor's ceiling.

A ceiling alone promises neither physically reserved RAM, successful allocation,
nor bounded latency. A provider that promises a reserved pool must actually hold
the backing. Other independent limits may still refuse an allocation. This
partial contract fixes minimum usable size and honest returned geometry; exact
rounding, replenishment, and shrinking APIs remain out of scope.

## Direct grants and optional interception

A process with a direct bounded grant may call the corresponding kernel
operations without asking each ancestor matrix. The kernel checks the caller's
actual authority and funding on every call. Importing another library, knowing a
syscall number, or executing its instruction cannot bypass those checks.

A matrix that requires interception gives the child a connection to an allocator
provider and withholds direct allocation authority for that resource. The
provider spends its own admitted grants or delegated funding and transfers
backing through authorized handoffs; a request alone cannot charge an unrelated
account. Claims of complete interception must account for any alternate direct
grant or second provider; a wrapper library is not an enforcement boundary.

Routing through an intercepting process is still an IPC operation even when it
forwards unchanged. Direct delegation removes that intermediary from later
requests; forwarding every request does not. Broker discovery belongs in
connection setup, not on every allocation. Separate-process allocation and
recursive matrix forwarding are optional, not mandatory.

The [Matrix connection](../execution/components_and_matrices.md#scoped-application-bootstrap)
avoids allocator bootstrap recursion: at launch, the parent provisions initial
backing and notification rights from its own authority, and provisions the first
allocator connector when needed from admitted funding. Receiving an allocator
connection is not an ambient direct-allocation grant.

Ordinary allocators may fetch backing in chunks and allocate objects locally
within them. An external provider observes chunk requests, not every local
object allocation; finer instrumentation is extra work, not a feature of page
provisioning. A deployment may use interception for auditing, fault injection,
or policy without forcing that overhead onto every application.

## Retention and the accounting boundary

Sharing existing backing allocates no extra physical pages and creates no extra
funding. Dropping a handle, exiting, or losing a matrix does not refund a
retained charge. Accepted readers, live mappings, pending grants, and unfinished
safe reclamation keep their obligations alive until discharged. Retiring an
account must keep those charges; closing a channel does not revoke an
independently accepted memory grant.

Induced resources still need accounting: recipient mappings, page tables,
handles, kernel objects, and pending grant records are not free just because the
payload pages already exist. Do not advertise a backing-only ceiling as a total
memory bound. A total memory bound must also cover attributable metadata and
other induced memory through explicit charges or bounded funded reservations. No
unbounded kernel allocation may hide behind a bounded payload grant.

Mapping shared physical backing into another process does not double-charge the
physical pages, though that process's mappings and handles stay separately
bounded. An independently funded provider may supply already-charged backing;
accepting it adds no capacity to the recipient's budget. A backing budget bounds
sponsored allocations, not every byte reachable through independently supplied
mappings; stricter mapped-byte caps are separate admission limits.

This contract settles conservation and retained charging, not automatic
sponsorship transfer, forced revocation, shared-cache cost splitting, or exact
refund routing after owner death. None of these mechanisms may reclaim live
backing or drop its charge without discharging or explicitly transferring the
obligation. CPU accounting stays under the
[executing-program rule](execution_budgets.md).

## Implementation evidence and remaining work

The Rust [physical funding owner](../../../source-rs/kernel/core/user_tasks/resources/physical/README.md)
documents reserved frames, conserved descendant funding, allocation rollback,
and persistent charges after producer death. Its fixed sizing and arena limits
are lab policies, not the production allocator ABI. Kernel heap and IPC
reservations remain separate bounded costs; this does not prove a complete
total-memory budget.

The [shared-memory contract](../communication/ipc.md) owns grant acceptance,
mapping, and custody. The [initial root extent](root_extent.md) is an earlier
Omega boot milestone, not proof of this complete allocator path. The
[implementation outcome](../../../TASKS_RUST.md#memory-budgets-and-allocator-delegation)
tracks direct versus interposed execution and bypass/conservation acceptance.
This ratification requires no specialized malware-lab or optimizer service.
