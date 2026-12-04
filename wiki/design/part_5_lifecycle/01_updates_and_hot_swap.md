# Chapter 01: Updates And Hot Swap

> Cathedral owns the policy for replacing a live provider. Omega supplies
> checked contracts, artifacts, resource demands, ownership and liveness facts,
> and admitted boundary operations—not a replacement keyword or component
> manager.

The accepted [installation and activation contract](../../spec/execution/updates.md)
separates publishing new executable versions from live adoption. The updater
installs artifacts, updates launch or boot references, and sends authorized
notifications; it neither coordinates running instances nor waits for readiness.
Owners choose whether to defer, restart, or live-replace. The mechanisms below
apply only when an owner chooses live replacement, not to every install, and
describe target design rather than shipped code.

## Terms

A **package** groups source and dependencies. A **requirement** is a behavioral
contract. A **provider realization** is code and state satisfying that contract.
A Cathedral **component** is a provider chosen for independent deployment or
replacement, plus the closed graph of code, state, resources, and metadata it
owns.

A component is neither a package nor an arbitrary machine by definition.
Cathedral may start by accepting only whole-package closures, a temporary
restriction; lifting it only admits more valid closures.

Calls inside a component target concrete machines and inline normally. External
calls into a replaceable component target a requirement contract, which another
build can satisfy statically. Omega has no `slot` keyword or hot-swap syntax;
Cathedral's loader and runtime manage the replaceable binding.

## Division of labor

Omega owns:

- normalized identities for requirements, providers, calling plans,
  representations, artifacts, and eras;
- historical data shapes and checked conversion machines;
- candidate stack, structural-work, and machine-state demands;
- closure and leak checks, plus two-sided import/export validation;
- liveness pins and installation, visibility, and quiescence facts; and
- admitted executable loading with no arbitrary bytes-to-code path.

Cathedral owns:

- which providers deploy or replace independently;
- stack and storage provisioning, plus peak-coexistence admission;
- the binding-era protocol and live-era ledger;
- drain, cancellation, coexistence, migration, restart, health, rollback, and
  eviction policy;
- device quiescence and authority transfer; and
- loader mappings and reclamation by lifetime cohort.

Inside Cathedral, platform services and component owners orchestrate
replacement. The kernel enforces admission, execution, mapping, and authority
transitions; observing processes does not make it own replacement policy. Each
component's protocol tracks completion and readiness without an updater-wide
live-adoption report.

`boundary` marks a trust, ABI, or external entry boundary—never a replacement
point.

## Local dispatch does not cross the replacement boundary

Omega's `dyn Trait` is local dispatch inside one compiled artifact: a borrowed
value pairs an instance pointer with a dispatch-table pointer, and requirement
bounds stay compile-time rather than adding runtime words. A local descriptor
never crosses a replaceable boundary because its table assumes artifact-local
calling conventions and its code or state may be reclaimed.

Across a replaceable boundary, callers hold a boundary-trait value naming
Cathedral's active binding, entering through its published ABI plan and era
protocol. An application wanting a local `dyn` interface over a replaceable
provider wraps the binding in a local proxy that makes real boundary calls. That
concentrates ABI, effect, lease, and replacement cost at one named seam instead
of smuggling a local table across it.

Bindings follow Omega's normal multiplicity rules: affine unless the boundary
trait permits copying or requires linear release. A rebindable binding resolves
the current era on each call; a pin is a separate linear value holding one era
open. Each binding publishes its entry cost ceiling, which Cathedral's entry
protocol must satisfy.

Provider-issued session claims can hold an old era open after new calls move on.
Each claim tracks its original issuer separately from its current holder;
custody changes only via checked transfer to a named receiver, a boundary
receipt, or a move. Replacement reports name what retains the old era instead of
just saying "not quiescent."

Live replacement supports up to three tiers:

1. **drain/coexist.** New calls route to the new era while old sessions finish
   or keep the old provider alive.
2. **explicit migration.** Caller and provider cooperate to swap existing
   sessions.
3. **stable object identity.** An object table redirects handles without caller
   help, given a proved state migration and a rule for racing calls.

Indirection alone does not provide Tier 3, and short-lived sessions do not need
it.

## Replacement protocol

Live replacement is a component-owned state machine over admitted providers:

```text
validate candidate
    -> provision candidate and peak coexistence
    -> prepare reversible state work
    -> publish new binding era / close old era
    -> dispose of the old population
    -> reclaim empty lifetime cohorts
```

Before publishing the new era, the plan declares:

- its point of no return;
- its drain policy—bounded cancellation backed by a contract, or accepted
  indefinite coexistence and its retention cost;
- the fate of owned state, live activations and stacks, registrations,
  authorities, and device claims; and
- enough capacity for every retained era plus the candidate.

Before the point of no return, Cathedral can abort and discard the candidate.
Afterward, recovery rolls forward or runs a separately admitted reverse
replacement. Timeouts never excuse dropping an obligation; cancellation must
belong to the contract and release owned resources.

## Era-safe entry

Cutover is not an instant pointer swap: a caller can read the old binding and
get descheduled before entering it. Cathedral's entry protocol enforces one
linearization rule:

```text
acquire current era
    -> resolve the entry for that era
    -> execute
    -> release the era
```

Closing an era while publishing its successor places every racing caller in one
bucket: counted in the old era or routed to the new one. RCU, active counters,
hazard references, or another admitted scheme can realize this.

Code visibility and binding-era quiescence are distinct facts:

- visibility proves future callers see the new code bytes;
- quiescence proves no reader can enter the old provider again.

They may share completion machinery, never the same fact or token type.

## Complete disposition, not universal migration

Every live item in the old era takes one explicit path:

- finish on the old era;
- coexist on the old era;
- migrate through checked code;
- restart or cancel under contract;
- redirect to another owner; or
- transfer to a named receiver that accepts the obligation.

The sender stays responsible until the receiver accepts. Cathedral may use era
counts or conservative summaries rather than listing every activation, but
reclamation requires proof that nothing in that cohort remains live.

A parked activation keeps its fixed stack and normally pins its code, unwind
metadata, session claims, and state era. It must resume and drain, cancel
cleanly, migrate through a validated activation/state transform, or retain that
era indefinitely. Timer preemption is not a lifecycle transition and cannot
substitute for any of these paths.

"New routing is active" and "the old era is reclaimed" are distinct milestones.

## Resource admission

Semantic compatibility does not freeze resource usage. Every candidate reports
its target-specific demand, which Cathedral checks against current capacity.

A larger `StackPlan` is legal for new activations if Cathedral provisions
matching fixed stacks before publication. Existing activations keep their old
stacks and code era until exit; live stacks never resize underneath them. A
requirement fixes a budget only when policy promises replacement without
reprovisioning, such as a pre-allocated hard-root class.

Admission covers peak coexistence, not just the candidate: old and new code,
state pools, activation metadata, stacks, and device claims may all stay live
during drain.

The live-era ledger keys eras by identity under a bounded maximum. Starting with
a two-era limit is valid; raising it only admits more concurrent replacements.

## Mapping and reclamation

Memory reclaims by lifetime cohort, not source section or whole component. Code,
read-only data, mutable state, unwind metadata, and stack pools can outlive one
another, so independently unmapped objects cannot share a page.

Nothing outside a component may hold an untracked code address or raw pointer
into a reclaimable cohort. Cross-component calls use requirement identities, and
state crossing the edge uses validated representations with version-aware
ownership.

Checked Omega eras never spawn private ambient runtimes. Allocators, output,
cleanup, failure handlers, and other services arrive as capabilities or
process-static services outside the component, keeping coexisting eras in
separate owned subtrees. Shared process-static services publish era-aware
contracts: queued work and callbacks retain their allowed era, registrations
remain tracked claims, and each service specifies whether duplicate logical keys
reject, version, coexist, or transfer atomically.

Admission checks each candidate's executable TCB manifest before publication.
While eras coexist, the live report merges their entries and keeps the weakest
completeness and containment evidence. Process-static platform providers stay in
the deployment baseline rather than belonging privately to either era.

An uncontained opaque library private to a component cannot safely hot-swap: its
hidden threads, callbacks, TLS, loader state, native pointers, and globals sit
outside Omega's quiescence proof and can collide across versions. Replaceable
components therefore run checked Omega, verified portable IR on Cathedral's
trusted path, or code inside a containment boundary Cathedral can retire.
Foreign callbacks into replaceable Omega code must target a process-lifetime
gateway unless an accepted unregister-and-quiesce contract proves direct entries
unreachable.

Virtual-address reuse follows one rule: Cathedral reuses retired addresses only
after proving no live authority reaches them. Because inert `address` and sealed
inert `Ptr<T>` values cannot forge memory or execution access, a fully checked
graph can reuse addresses right after quiescence. After a poisoned or incomplete
drain—or if an opaque holder may exist—the range stays reserved and unmapped so
stale accesses trap until a wider isolation domain exits. Quarantine catches
stale calls without releasing locks, claims, or protocol obligations; repeated
poisoned replacements report the lost address space.

## Devices

Software quiescence does not prove hardware quiescence. Replacing a driver must
also settle:

- in-flight DMA and IOMMU loans;
- interrupt sources and pending acknowledgements;
- device queues and firmware state;
- cross-core mapping invalidations; and
- reset scope, including collateral siblings when reset is not isolated.

A driver may drain, reset and restart, coexist, or defer. If reclamation cannot
finish, its owner records why and keeps the open obligations—without delaying
installation or requiring an updater-wide adoption report.

## Remaining implementation work

- concrete era-acquisition implementation;
- replacement-plan, migration, and disposition receipt schemas;
- maximum-live-era and eviction policy;
- outbound calls from old activations;
- activation migration across stack plans;
- crash recovery across a committed replacement; and
- device-specific quiescence protocols.

Each item belongs to the component or runtime that needs it, not a universal
updater or blanket blocker. Unresolved trust or visible semantic choices still
need specification before use, but they do not call for Omega replacement
syntax, a package-equals-component rule, or compiler-owned OS lifecycle types.
Ordinary installation does not wait for this list.

## Related

- [[component_model]] — component, instance, task, and service identities.
- [[versioned_state_and_migration]] — checked historical shapes and state
  transformations.
- [[memory_and_persistence]] — crash recovery during replacement.
- [[package_system]] — delivery of candidate artifacts.
- [[driver_model]] — the hardware-quiescence customer.
- [[capability_lifecycle]] — authority transfer and revocation.
