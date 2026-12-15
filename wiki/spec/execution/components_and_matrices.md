# Components and matrices

## Scope

This contract defines matrix policy ownership and authority delegation. It omits
a universal matrix configuration format, the complete component lifecycle, and
realm encryption or locking protocols.

The [installation and activation contract](updates.md) separates installing new
executables from replacing live instances. A matrix owns its children's update
policy within its parent's grant; installing a package adds no lifecycle power.

## Ordinary programs can act as a matrix

A matrix is a role that one or more ordinary programs perform together. They
coordinate the environment for their children and choose what authority to
delegate within their own grants. Each program has the same authority boundary
as any other program. Membership in the suite confers no rights.

At boot, the startup grants determine which programs have exclusive access to
hardware. A parent may run the same programs as a nested matrix wherever it
can supply their required interfaces and grants. Only the grants for that
launch apply. A program that needs direct device access still requires the
corresponding grant even if it normally runs at boot. The shipped
[Boot Matrix and session policy](../human_surface/compositor_and_seat.md#boot-matrix-and-session-failure)
places supervision in the initial program and sign-in in a separate session.

The [program isolation contract](isolation.md) requires hardware address-space
separation for independently isolated programs; neither platform providers nor
matrices are exempt.

A matrix may express policy in compiled code, configuration, or both. Custom
matrices need not follow the distribution desktop's settings schema. They may
deny a service, delegate a restricted operation, interpose their own provider,
or supply a synthetic implementation. Implementing the same interface gives a
synthetic service no authority over the real resource.

Delegation does not require every ancestor to proxy every call. Providers may
enforce delegated grants directly, while a matrix interposes only when its
policy demands mediation. Both paths must enforce the same limits.

The [memory-budget contract](../resources/memory_budgets.md) illustrates this:
backing budgets partition the parent's allowance, the kernel enforces direct
grants, and a matrix may withhold direct grants to interpose its own allocator.
Ancestors never have to forward each allocation hop by hop.

## Remote peer identity

The naming authority for an environment decides which peer a name denotes.
When a child relies on its matrix for that decision, the matrix may
answer directly, delegate resolution, or consult its own parent under the
same rule. It may change its bindings or supply entirely synthetic peers.
Cathedral imposes no global mapping from names to principals.

An assertion carries the authority of its source. A child whose only source
is its matrix has no independent evidence about the outside world. If the
child already holds a capability to a particular endpoint, changing a name
or replacing the network provider cannot retarget that capability. Only the
authority governing that binding can authorize a change. The matrix can
still deny or redirect traffic within its control. It cannot produce another
principal's proof of identity by editing its own table.

Resolving a name grants no network access. Delivery of application data
requires both a live communication grant and authentication of the peer
specified by that grant. If the caller also requires an independent binding,
the caller or its trusted verifier must check it before releasing the data.
A provider-local service number alone proves no remote identity.

The same delegation rules apply to local and remote grants. A provider may
retain the grant record and select it through an authenticated channel or
a reference scoped to the caller. The caller need not carry a self-contained
credential. The provider must still identify the specific grant and enforce
its rights and lifetime.

## Native gate issuance and hosted execution

The [native executable contract](executables.md) lets a compatible host
launch the same program image as an installed kernel. The environment
and its grants are chosen separately for each launch.

A matrix may provide a virtual kernel to its descendants. A compatible
foreign host may also implement the Cathedral syscall ABI. Both can choose
the results of virtual operations, create local objects and supply synthetic
services, even a complete environment in which the child has root authority.
This policy can be selected at launch. It gives the child no right to
discover the enclosing environment.

A virtual handle resolves in the issuing environment. Crossing into the
enclosing environment requires a real grant and the enclosing authority's
checks. In particular, a virtual identity cannot impersonate another task
at an independent endpoint. An enclosing scheduler charges real work and
memory to the subtree and retains control of suspension and teardown.
A simulated successful operation must preserve the ABI's safety guarantees.
For example, a provider reporting a successful mapping must supply valid
backing for the promised lifetime.

The execution boundary that enforces isolation establishes the gate at
startup. In an installed Cathedral task, that boundary is the Cathedral
kernel. It may mediate virtual operations while using the executable's
read-only trap table unchanged. The kernel identifies the actual caller
even on direct traps. In a foreign runtime the host must enforce containment
even if a program bypasses the supplied table. Selecting a provider confers
no right to inject code into an independently isolated child, manufacture
trusted Omega values or replace an already installed gate.

### Virtual clock at launch

A parent may shift the origin of the monotonic clock its child observes.
The shift is relative to the launching task, composes through descendants
and expires with the instance. A new launch with no shift inherits its
current launcher's clock. Clock access still requires a grant. A shift
changes neither the rate nor the CPU charged for execution.

The tick and microsecond views advance by the same nominal duration.
Absolute deadlines in that clock use the caller's local coordinates.
The kernel converts them once to the enclosing clock before comparing
or queuing them. Arithmetic wraps at 64 bits and the half-range validity
rule still applies. Exchanging absolute timestamps across different clock
origins requires agreement between the parties.

### Virtual diagnostic output

A launcher may direct diagnostic writes to an explicitly transferred send
endpoint. The kernel applies the child's current IPC rights and queue limits
to each write. Failure, loss of the endpoint and oversized writes never
fall back to an enclosing console. Each write is one message. A recipient
must treat it as ordinary untrusted data. A child of a redirected process
without its own sink has no diagnostic output. The launch policy transfers
no new ability to read another process's memory.

## Supplied interfaces do not reveal upstream construction

A child sees only the observations and operations its granted interfaces allow,
not how its enclosing environment was built. Service access gives no right to
inspect upstream providers, host topology, hidden participants, or whether the
environment is physical, virtual, or synthetic. Extra disclosure requires an
explicit grant; Cathedral offers no ambient bypass for anti-cheat, automation
detection, or sandbox detection.

This applies equally to an ordinary desktop, remote session, accessibility
setup, or malware-analysis sandbox. Providers must honor their interface
contracts, not expose the machinery behind them. The rule does not promise
perfect indistinguishability against timing or other authorized observations.
Owners may keep private enforcement state and draw their own authorized UI
without exposing either to children. The
[input provenance rule](../human_surface/input.md#upstream-provenance-is-not-input-metadata)
is one instance of this boundary.

## Matrix failure and subtree lifetime

Suspension is separate from failure or termination. Under the
[execution-budget contract](../resources/execution_budgets.md#owner-controlled-subtree-suspension),
suspending any program pauses its owned subtree while preserving grants and
custody. Matrices have no special suspension class. Session locking may choose
suspension, but locking implies neither suspension nor realm sealing.

Matrices are hard lifetime boundaries: when a matrix crashes or exits, the
system tears down its children and every descendant. No descendant survives as
an orphan for a replacement matrix to adopt. The enclosing system must enforce
teardown without relying on the failed matrix or cooperative child shutdown.
This is a containment rule, not just a desktop convention.

Restarting creates a new matrix and new child instances under newly admitted
authority. Children may reopen durable state via authorized storage, but saved
task IDs, handles, or registrations never resurrect the old subtree or control
another live process. Persisted activation records specify what to start, not
surviving descendants to reclaim.

Services owned outside the failed matrix may keep running. Granting a child an
external provider interface does not make that provider a descendant, and a
child cannot outlive its matrix by opening IPC or registering externally. Being
coordination's first participant does not make an app a lifetime owner. There is
no implicit promotion, adoption on failure, or operation to move a live
descendant out of its matrix.

Subtree teardown never rolls back completed external work or destroys backing
still owed to an authorized surviving reader. Reclamation must honor those
obligations while halting all further execution in the dead subtree. Budget
refund routing and in-flight external request outcomes belong to separate
accounting and service contracts.

## Policy ownership and persistence

The enclosing owner sets a matrix's granted capabilities and resource ceiling.
Within that ceiling, the matrix controls its own arrangement: launcher choice,
startup children, placement, service bindings, and child budget splits.

When a matrix saves this arrangement, that data is ordinary program state in
authorized storage. A matrix may delegate editing to a settings app, but being a
child grants no right to edit a parent's configuration. Access to configuration
data is separate from authority to alter live grants.

Configuration requests authority; it never mints it. Any setting asking beyond
the parent's grants or budgets must be refused rather than silently widening
access. Parent ceilings hold regardless of what the matrix's code or saved
configuration requests.

Saving configuration changes the arrangement for future launches. Applying
changes to running children is a separate, explicitly authorized operation that
validates transitions and handles affected children and unsaved work. Saving
alone never silently kills children or alters live grants. A UI may explicitly
trigger save and apply together; this contract prescribes neither UI controls
nor an application protocol.

## Supplied services and storage

Programs declare required and optional interfaces; the owner chooses which
capabilities to grant at launch. An unsatisfied required import blocks launch;
an optional import may be absent. Neither a manifest declaration, persisted
service name, nor caller-supplied PID grants access. A scoped locator, if
provided, is itself a capability, not ambient reach to every provider.

Executable identity, storage access, and permission to unlock sealed storage are
separate. Running a matrix does not unlock a sealed realm, and a storage view
never reaches beyond its granted scope. A matrix need not receive the subtree
beneath its executable, and this contract does not specify how a view mounts as
`/`.

Secret-backed services authorize restricted operations, not extraction of raw
credential bytes—an app can invoke a credential-backed operation without holding
the secret. This does not claim every trusted implementation runs without
in-memory key material or that an authorized caller cannot misuse an allowed
operation within its limits. Unlocking a realm grants content access without
handing its encryption key to the matrix.

### Capability requests

Programs declare the capabilities they anticipate requesting. The host
evaluates additional requests separately from the program's role grants
and the launcher's own permissions. A declaration grants no authority. A required
launch import must still be satisfied before startup. An optional feature
can wait until use to request access through a supplied interface.

The host may decide at launch or at runtime within its delegated authority.
It can deny, mediate, supply a service or forward a request to its owner.
A request alone cannot force a prompt. When seeking confirmation, the
trusted surface must identify the actual operation, target and scope.
A one-time grant may be redeemed only once for the approved request.
Prompt timing and presentation are host policy.

### Storage access is demand-driven

Parents must not send automatic storage requests through a child's binding to
pre-warm permission or containment checks. Granting a realm allows access
without requiring the child to use it. Launch and grant installation must never
fabricate a storage request as if the child sent it.

Run permission and containment checks when an actual child storage request needs
them. Services may cache passing checks keyed to the exact binding, scopes, and
validity conditions, invalidating them on revocation, replacement, or relevant
changes. Cached containment never lets a service skip the operation's own
authorization checks. This does not block admission validation or a parent's own
authorized storage requests under its own binding. Cache optimizations must keep
request attribution intact rather than assuming every grant gets used.

## Multiple instances over one realm

The system may launch the same program multiple times with access to the same
realm, subject to normal authority and budget admission. A second launch neither
clones the realm implicitly nor fails just because another instance exists. This
applies to both matrices and leaf apps.

Each program chooses whether to run concurrently or reject another instance;
sharing a realm does not serialize operations or private state. The
[self-coordination service](../communication/ipc.md#scoped-participation-and-identity)
provides identity-restricted live registration, introductions, and
app-controlled acceptance or refusal. Its tuple pairs executable or location
restrictions with an endpoint name, not a shared secret: at least one identity
restriction is required, and the endpoint names the rendezvous without granting
admission. Post-launch registration does not stop a second process from
starting. Copying a realm remains an explicit storage operation, and ordinary
realm access implies no extra launch-identity restriction.

## Scoped application bootstrap

A process retrieves its launch-established **Matrix connection**—its canonical
link to its environment—through an on-demand syscall lookup. "Broker" names the
service-resolution role behind that interface, not a required separate process;
the owning matrix may serve it directly or assign an authorized provider. This
need not be the child's only IPC link.

A manifest lists required and optional imports; the launching owner resolves the
authority ceiling before launch. When a child receives a Matrix connection,
launch allocates and initializes funded backing for the standard Matrix protocol
and installs the child's mapping and notification rights before startup. The
lookup syscall exposes those pre-installed resources rather than an endpoint
forcing the child to allocate before communicating—on-demand retrieval, not
first-use allocation. An absent connection reports unavailable; requesting one
never creates authority or switches environments.

The launcher funds setup from memory authority or an allocator connection it
already holds. Likewise, the parent or provider sets up the child's first
allocator connection with existing authority so the child need not call the
allocator to reach it. Costs may draw from the child's admitted connection
budget, never unrelated accounts, bottoming out at privileged startup's initial
memory authority. Zeroed connector bytes never create notifications or install
rights. See [connection setup](../communication/ipc.md#matrix-access-and-connection-setup).

The Matrix protocol covers only this environment link, not every acquired
service: each service defines its own shared-memory layout, direction,
synchronization, and lifetime rules. Services may use reusable transport
libraries without imposing rings, atomic headers, or replies on one-shot or
unidirectional handoffs.

The kernel enforces access to each process's authorized bootstrap connection; it
does not parse a rendering or storage catalog or resolve platform imports. The
broker runs in userspace (often inside the owning matrix) and authenticates the
established connection, never a claimed PID or manifest in request bytes.
Service acquisition then uses ordinary IPC and returns connections preserving
the owner's mediation and authority ceiling.

Acquisition names a declared import from the child's admitted contract, not an
ambient string lookup across arbitrary services. Friendly configuration names
grant no authority and never let another provider hijack a binding by claiming
the same name. Third-party providers need explicit authorized selection and
interface/version compatibility; concrete registration formats are outside this
contract.

Repeated lookups return the same logical Matrix connection, never a fresh
connection or extra authority. The client library keeps and coordinates that
connection, including request correlation. Handle layout and synchronization are
implementation choices, but concurrent or repeated lookups must never allocate
unbounded connections, reset protocol state, or revive a closed or revoked link.
Individual service connections follow their own acquisition rules for creation,
sharing, and transfer.

Authored `main` functions need no broker parameter, reserved argument prefix, or
special startup wrapper. Do not keep a second broker-discovery route through
startup arguments as a speculative optimization. Ordinary arguments and explicit
authority injection remain supported; this rule defines no universal argument
schema and does not alter Omega's entry adaptation. Bootstrap and service
protocols version independently.

A portable library may acquire a permitted service during subsystem startup and
keep that connection so callers avoid threading a broker handle everywhere. Its
platform binding performs acquisition, while tests or embedders may inject a
provider directly. Neither convenience nor a matching interface grants
authority. Routine operations reuse the acquired connection without another
broker lookup, without promising automatic provider startup or perpetual
availability.

Privileged programs establishing brokers still need direct startup grants; this
contract neither adds a kernel registry nor eliminates explicit handles.

### Standardized console byte streams

Console byte streams (`stdin`, `stdout`, and `stderr`) are a pure userspace
formality built on Matrix launch and service acquisition—never a kernel
primitive or ambiently inherited file descriptor.

When a parent launches a child through a portable console-process library, the
parent allocates capability-scoped IPC byte-stream channels for whichever
streams it opts to attach and binds them on the child's bootstrap connection
under a standard console-streams service contract (with distinct parts for
input, output, and error). A child that imports Omega's portable `Console` or
`StandardError` interfaces acquires those parts over its bootstrap Matrix
connection via `ACQUIRE`: granted parts connect directly to the parent's IPC
channels, while ungranted parts report unavailable (behaving as EOF on read
and closed/discarded on write). Applications that do not use console streams
never import or acquire them and incur no startup or channel overhead.

## Privileged startup

Privileged startup coordinates resource owners and hands out initial service
connections. It need not be one matrix executable, and the login picker is not
the root of authority. Drivers, storage, credential providers, and other
services remain independently owned components.

A root Warden may hold hardware-backed authority outside user matrices. A matrix
may instead provide a Warden backed by its own authority, or a contained
synthetic one. Holding a Warden interface grants no access to the root Warden or
its credentials.

## Exclusions

This contract omits object kinds or names, aliases, copy/reference rewriting, a
mandatory executable-to-realm link, copy-on-write realm semantics, and the trust
and installation format of boot composition. It also omits Warden wire
operations, key custody, authentication, and clearing plaintext from running
processes when a realm locks. Those topics belong to separate contracts.
