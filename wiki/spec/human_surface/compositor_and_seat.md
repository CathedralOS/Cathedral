# Compositor and seat

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | Partial |
| Last reviewed | 2026-10-26 |

## Replaceable desktop programs

On 2026-10-23 the owner decided that everyday chrome, backgrounds and other
desktop programs are replaceable. Background is a program role; a monolithic
chrome need not render it internally. The system realm provides default
programs, and users can pick custom replacements within their granted authority.
Implementations may use override slots for configuration, but this contract sets
no slot names, locations, schema or precedence rules.

The distribution owns shipped defaults and presentation. Common platform
mechanisms enforce display/input authority and the protected recovery route.
This neither requires a second platform-owned desktop nor prevents a fork from
replacing the distribution's implementation.

## Protected outer recovery chrome

The shipped outer desktop keeps an OS recovery chrome opened by a long press of
the physical OS key. Selecting custom chrome hides the recovery chrome; it does
not remove it or let the replacement disable that gesture. Ordinary background
or chrome overrides cannot replace the protected recovery target. Recovery
chrome need not render while hidden.

The enclosing system must detect the long press outside the replaceable
desktop's input path and failure scope. No custom chrome, foreground app or
nested matrix can consume or suppress it. On invocation, the enclosing system
shows the recovery chrome and routes its input independently of the broken
replacement. Required ownership, execution resources and display/input access
must stay available when that replacement or its matrix hangs or crashes.

This recovers from a failed replaceable desktop, not from kernel failure or
failure of every underlying input/display provider. Press duration, recovery
controls, restart policy and protected presentation mechanisms remain open. This
contract requires availability, not a specific process-residency model.

## Session locking

On 2026-10-26 the owner separated session locking, execution suspension and
realm locking. Session locking blocks interactive access to the session at its
enclosing seat/input authority. The authorized unlock UI receives the input
needed to re-authenticate; the locked session must not receive credential input
or regain interaction by requesting focus.

Locking does not end the session, revoke storage grants, discard keys or re-seal
a realm. The session owner separately decides whether its programs keep running,
get throttled or get suspended within its scheduling authority; no single
execution policy is mandatory. If the owner suspends programs, the general
[owned-subtree rule](../resources/execution_budgets.md#owner-controlled-subtree-suspension)
applies to any program; a matrix has no special kernel status.

Unlocking restores authorized interaction and lifts any owner-imposed lock
suspension when policy calls for it, without clearing independent suspensions
or restoring revoked/expired grants. Explicit realm locking is a separate
storage-provider operation. This rule adds neither a temporary storage-grant
disable/restore protocol nor an automatic key lifecycle. Never infer logout,
teardown or storage sealing from a lock-screen transition. Authentication and
trusted-prompt protocols are separate work.

## Nested matrices

An inner matrix need not install recovery chrome. It may receive an authorized
copy of a system realm containing defaults and pick its own chrome, background
and overrides within its authority. Supplying that copy is optional; there is no
mandatory global system realm visible to all descendants.

Having those programs available grants no control over physical input or the
outer recovery route. An inner recovery UI, if present, controls only its own
authorized environment. The enclosing system always owns the outer OS-key escape
regardless of inner configuration.

## Evidence and limits

Related contracts cover the rest of the human surface:

- [Input](input.md): delivery, representations, accepted targets and mappings.
- [Focus](focus_routes.md): exclusive group control, recursive local selection
  and input transitions.
- [Presentation](rendering.md): placement ownership, rendering demand, scoped
  fullscreen, coherent accepted-layout hit-testing (not exact matching to
  displayed frames), masked capture output and pointer-target cursor preference.

Concrete view APIs and scene/hit-test commit wire protocols are separate work.

The [Rust distribution](../../../source-rs/distribution/README.md) runs separate
chrome and background programs and recursively hosted desktops. Its launcher
recovery and owner-mediated close prove part of the mechanism, but the protected
OS-key long-press recovery path is not yet implemented.

Out of scope here: general seat/pointer semantics, secure-prompt and
observation-indicator protocols, capture exclusions and a complete compositor
interface.
