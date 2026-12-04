# Installation and component-owned activation

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | None |
| Last reviewed | 2026-10-25 |

## Scope

The owner ratified independent installation and component-owned activation for
applications, distribution services, platform services, and kernel artifacts.
Installing a new version does not promise every running instance switches to it,
and Cathedral requires neither a universal hot-swap engine nor a global
live-adoption tracker. This contract defines ownership and observable outcomes,
not a package format, syscall ABI, migration algorithm, or updater
implementation.

## What the updater completes

An authorized updater stages and validates candidate artifacts under
installation policy, installs immutable new versions, and publishes updated
launch or boot references. It never overwrites executable backing beneath a
running instance. Old and new versions coexist, while live execution, mappings,
and other obligations keep old backing pinned until safe reclamation.

Published references always select an admitted complete artifact, never a
partial download. Failures before publication leave the prior version usable.
Installing a candidate and selecting it are separate outcomes, so the system may
retain an installed candidate without making it the launch default. An OS update
needs no single transaction spanning every package.

The updater reports installed artifacts, updated references, and authorized
update notifications submitted or failed. Submitting a notification proves
neither receipt, preparation, migration, health, nor live switchover. The
updater must never hide a notification failure or mark an installed artifact
absent because notification failed, and it does not wait for running instances
to reply before completing.

Installation stays bound by integrity, trust, authority, and compatibility
admission. Separating installation from activation neither bypasses admission
nor lets installer code run arbitrary application migrations with ambient
privilege.

## Control requests and authority

A user gesture in OS chrome may authorize an update, but permissions stay
explicit. Installing artifacts, changing launch references, managing instances,
signalling a control connection, and observing lifecycle are separate rights.
Writing a new executable grants an installer no right to terminate or migrate
running instances.

Instance owners—typically matrices or supervisors—receive new version notices
and apply their own activation policy. An application opts into an ordinary
update-control connection with explicit notification rights: the owner sends,
and the app receives. The [notification facility](notifications.md) supplies
remembered signals and parking; Cathedral has no update-specific kernel signal,
implicit subscription, or injected handler in interrupted code. Shared protocol
data names the request and target version because a coalescing wake cannot
encode every requested update.

An application need not be parked when notified; it handles the request when it
services its connection. Unresponsive or nonparticipating apps never fail a
completed installation. Owners choose retry and deferral policy, and silence
never implies readiness.

## Activation belongs to the component owner

An owner may leave a running instance until natural exit, ask it to save and
restart, or run a live module-replacement protocol the component actually
supports. It may also prompt the user. Forced termination needs separate
authority and must never be reported as clean state preparation.

For a whole executable, a cooperative update may look like:

```text
owner -> old instance: prepare to stop for update
old instance -> owner: ready with checkpoint, or not ready
owner: stop old instance; observe actual exit
owner: launch selected new executable with authorized saved state
new instance -> owner: ready, if this service contract requires readiness
```

These lines show protocol roles, not fixed message spellings. Acknowledgements
bind to the exact connection, process incarnation, and request so stale replies
cannot complete another replacement. App readiness is an attributable claim from
the app, not something the kernel infers from saved bytes. Neither a global
updater acknowledgement nor a per-instance convergence metric is required.

For live module replacement, the component's loader or coordinator owns entry
control, in-flight calls, state migration, dispatch cutover, and retirement.
Retaining an arena's bytes proves neither handle validity, callback lifetime,
nor sound migration. The kernel observes its own admission and execution events;
it does not verify that module state and traffic migrated cleanly.

The [matrix lifetime rule](components_and_matrices.md#matrix-failure-and-subtree-lifetime)
still holds: stopping or restarting a matrix tears down its owned subtree.
Installing a new matrix executable never stops the running one, adopts its live
children into a replacement, or carves out an exception. Instances update
independently only where their actual ownership boundaries allow.

## Compatibility and deferral

Apps and distribution or platform services are normally expected to stay
compatible across independent activations. Versioned wire protocols must support
the allowed mixed-version population; sharing an encoding does not guarantee
compatibility. Persistent storage formats and independently held resources must
stay usable by every version still permitted to access them.

A breaking coupled change needs an explicit bridge, compatible coexistence, or a
coordinated restart or migration scoped to the affected set (possibly at
reboot), never silently broken clients. That coordinated workflow is separate
from ordinary installation, not a global quiescence phase.

Kernel modules and kernel images share this boundary. Live replacement is
optional: when a safe transition cannot run, keep the old execution active and
defer activation to a later boot. Installing a kernel artifact proves neither
live-kernel replaceability nor that reboot solves an incompatible durable-state
migration.

## Enforcement and orchestration

Ordinary platform services and lifecycle owners handle orchestration. The kernel
provides the privileged mechanisms enforcing system invariants, not
application-specific migration or update policy.

| Work | Orchestration owner | Enforcement boundary |
| --- | --- | --- |
| Install / load | Updater and loader services prepare and select candidates | Admission, authorized executable mappings, and task creation |
| Replace a live component | Lifecycle owner coordinates drain, state, and traffic | Execution control, mapping/entry lifetime, and authorized grant changes |
| Storage transaction / recovery | Storage service coordinates records and durable publication | Admitted storage rights and any explicitly required kernel transition |
| Attestation | Authorized service assembles the report | Authentic measurements, protected keys, and authoritative kernel observations |

Moving orchestration out of the kernel does not automatically remove it from the
TCB. Trust follows the authority held and claims enforced; admission cannot
treat an unprivileged service's assertion as proof of enforcement. Report kernel
trust and privileged platform trust separately. Exact provider and ABI shapes
remain engineering work inside this boundary.

Every live replacement must keep old code and backing valid while usable, honor
consumer contracts, and define a recovery or shutdown path. Traffic redirection,
standby buffers, and preemption are mechanisms, not proof of quiescence. If
preparation fails before cutover, the old instance stays usable. Once a declared
irreversible step commits, the component's recovery contract governs; the
updater promises no universal rollback.

This creates no atomic transaction spanning durable storage and kernel
authority. Workflows needing one must define their own commit, custody, and
recovery rules rather than treating separate successful calls as atomic.

## Implementation acceptance

Existing loader, immutable-image admission, notification, and lifecycle work are
prerequisites, not proof this update workflow runs.
[The implementation outcome](../../../TASKS_RUST.md#independent-installation-and-component-owned-activation)
must show a new launch running v2 while v1 stays valid, authorized control
notification without mandatory acknowledgement, safe old-version reclamation,
and independent instance deferral. Optional module or kernel live replacement is
not required to accept this ordinary update path.
