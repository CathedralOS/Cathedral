# Components and matrices

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | Partial |
| Last reviewed | 2026-10-26 |

## Scope

This contract defines matrix policy ownership and authority delegation,
following the owner's 2026-10-18 clarification. It omits a universal matrix
configuration format, the complete component lifecycle, and realm encryption or
locking protocols.

The [installation and activation contract](updates.md) separates installing new
executables from replacing live instances. A matrix owns its children's update
policy within its parent's grant; installing a package adds no lifecycle power.

## A matrix is an ordinary program

A matrix is an ordinary program that hosts children and restricts what they can
do. Its parent sets its authority ceiling; the matrix chooses what slice of that
authority to grant each child. Hosting a matrix uses the same authority boundary
as hosting any other program.

The [program isolation contract](isolation.md) requires hardware address-space
separation on current targets; neither platform providers nor matrices get a
proof-based exemption.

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

On 2026-10-23 the owner fixed matrices as hard lifetime boundaries: when a
matrix crashes or exits, the system tears down its children and every
descendant. No descendant survives as an orphan for a replacement matrix to
adopt. The enclosing system must enforce teardown without relying on the failed
matrix or cooperative child shutdown. This is a containment rule, not just a
desktop convention.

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

### Storage access is demand-driven

On 2026-10-25 the owner barred parents from sending automatic storage requests
through a child's binding to pre-warm permission or containment checks. Granting
a realm allows access without requiring the child to use it. Launch and grant
installation must never fabricate a storage request as if the child sent it.

Run permission and containment checks when an actual child storage request needs
them. Services may cache passing checks keyed to the exact binding, scopes, and
validity conditions, invalidating them on revocation, replacement, or relevant
changes. Cached containment never lets a service skip the operation's own
authorization checks. This does not block admission validation or a parent's own
authorized storage requests under its own binding. Future cache optimizations
must keep request attribution intact and justify themselves instead of assuming
every grant gets used.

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
admission. Integration is pending, and post-launch registration does not stop a
second process from starting. Copying a realm remains an explicit storage
operation, and ordinary realm access implies no extra launch-identity
restriction.

## Scoped application bootstrap

On 2026-10-25 the owner chose on-demand syscall lookup for a process's
launch-established **Matrix connection**—the child's canonical link to its
environment. "Broker" names the service-resolution role behind that interface,
not a required separate process; the owning matrix may serve it directly or
assign an authorized provider. This need not be the child's only IPC link.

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
interface/version compatibility; concrete registration formats remain
engineering work.

Repeated lookups return the same logical Matrix connection, never a fresh
connection or extra authority. The client library keeps and coordinates that
connection, including request correlation. Handle layout and synchronization are
engineering choices, but concurrent or repeated lookups must never allocate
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

The Rust [bootstrap contract](../../../source-rs/platform/contracts/services/README.md)
tracks the startup-endpoint prototype, which must move to on-demand retrieval;
its current main wrapper is not final. Privileged programs establishing brokers
still need direct startup grants; this design neither adds a kernel registry nor
eliminates explicit handles.

## Privileged startup

Privileged startup coordinates resource owners and hands out initial service
connections. It need not be one matrix executable, and the login picker is not
the root of authority. Drivers, storage, credential providers, and other
services remain independently owned components.

A root Warden may hold hardware-backed authority outside user matrices. A matrix
may instead provide a Warden backed by its own authority, or a contained
synthetic one. Holding a Warden interface grants no access to the root Warden or
its credentials.

## Claims not yet established

This contract omits object kinds or names, aliases, copy/reference rewriting, a
mandatory executable-to-realm link, copy-on-write realm semantics, and the trust
and installation format of boot composition. It also omits Warden wire
operations, key custody, authentication, and clearing plaintext from running
processes when a realm locks. Those topics stay with their design and
specification owners.

## Implementation evidence

- The Rust [supervision model](../../../source-rs/kernel/core/user_tasks/lifecycle/supervision/supervision.rs)
  kills owned children on supervisor exit or fault without running user
  destructors, with no orphan adoption or production cooperative cancellation.
  The [recursive admission lab](../../../source-rs/distribution/lab/channels/README.md#recursive-child-admission)
  tests subtree reclamation and returns lent budgets to the nearest surviving
  lender; that refund path is lab evidence, not an accepted general sponsorship
  rule.
- [Declared service imports](../../../source-rs/platform/contracts/imports/README.md)
  implement bounded required/optional binding and owner withholding. Its record
  and endpoint bundle are prototypes, not a frozen manifest format.
- [Matrix requests](../../../source-rs/platform/contracts/matrix.rs) and
  [child admission](../../../source-rs/distribution/matrix/service/children/children.rs)
  test owner ceilings, restricted launches, and recursive hosting.
- The [distribution owner](../../../source-rs/distribution/desktop/session/shell/shell.rs)
  grants the user ceiling and requests startup. The
  [stock matrix](../../../source-rs/distribution/matrix/service/children/configuration/configuration.rs)
  reads its `Matrix` configuration, resolves the launcher path in its realm, and
  installs child budgets and placement within its ceiling. Startup requires
  empty slots. The launcher includes a bounded editor for saved strip width and
  outer spacing using its user-realm grant; without live reconfiguration, saving
  bytes does not alter running children.
- Warden, encrypted realms, and authentication are absent from the Rust
  reference OS; the user picker selects an unencrypted subtree.

Broader design owners:
[components](../../design/part_2_components/00_component_model.md),
[configuration](../../design/part_4_storage/02_configuration_and_policy.md),
[secrets](../../design/part_1_authority/04_secrets_and_keys.md), and
[sessions](../../design/part_1_authority/07_sessions_and_login.md).
