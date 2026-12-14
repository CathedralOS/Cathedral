# Compositor and seat

## Replaceable desktop programs

Everyday chrome, backgrounds and other desktop programs are replaceable.
Background is a program role; a monolithic chrome need not render it internally.
The system realm provides default programs, and users can pick custom
replacements within their granted authority. Implementations may use override
slots for configuration, but this contract sets no slot names, locations, schema
or precedence rules.

The distribution owns shipped defaults and presentation. Common platform
mechanisms enforce display/input authority and the protected recovery route.
This neither requires a second platform-owned desktop nor prevents a fork from
replacing the distribution's implementation.

### Files role

The stock desktop assigns a bundle of capabilities to the Files role.
When the user selects a replacement, the host grants it the same bundle
on launch within the current matrix's limits. Installing the program or
launching it outside the role confers no such authority. The replacement
does not inherit the previous instance's additional grants or approvals.

* **Browse.** Files can list and query metadata in the user's granted
  view before a file is selected. The owner's view can include private
  entries where the host grants private enumeration. [Listing](../storage/realms_and_objects.md#names-and-media-types-are-hierarchy-metadata)
  alone grants no preview, content read, write, delete or unlock rights.
* **Launch.** Files can ask its host to launch an authorized program.
  The host launches it as a sibling with its own grants. The program
  receives no Files capabilities merely because Files launched it.
* **Open with.** A trusted selection can authorize the host to grant the
  previewer or chosen app read access to that object. This gives Files
  no standing access to file contents.

Files can [request additional authority](../execution/components_and_matrices.md#capability-requests)
like any other app. For example, a one-time [delete](../storage/deletion_and_erasure.md#service-boundary)
approval covers only the selected reference and approved retention policy.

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

The gesture assumes working underlying input and display services. Its duration,
controls and protected presentation mechanism remain implementation choices.

## Boot Matrix and session failure

The shipped distribution starts the Boot Matrix as its initial program. It
starts and supervises the programs with hardware authority and the user session
service. Supervision belongs in the Boot Matrix itself. The kernel supplies
ordinary process ownership, resource limits, termination and collection.

The session service presents sign-in and hosts the selected user's Matrix.
Only one of the picker, an authorized lock or recovery screen, and the user's
desktop is interactive at a time. The user Matrix decides how to compose its
own view. A nested Matrix can make its own choices within the view it receives.

If the session service exits unexpectedly, its owned subtree ends with it.
The Boot Matrix collects the failed session and replaces it once per boot.
Healthy display, input, storage and audio services keep their device access
and process lifetimes. The Boot Matrix alone can supply replacement session
connections. Each provider must discard the old client's state before serving
the next one. This includes displayed content, held input and audio streams.
Discarding a session does not require resetting the hardware.

Return to sign-in with a warning that unsaved work may have been lost. Never
restore a selection, unlocked state or grants from the failed session. Durable
data remains available through normal sign-in.

If the replacement also fails, stop retrying and show a protected restart
screen when display is available. This policy covers loss of the session
service. Failure of the initial program itself is a distinct boot failure.

## Session locking

Session locking, execution suspension and realm locking are distinct operations.
Session locking blocks interactive access to the session at its enclosing
seat/input authority. The authorized unlock UI receives the input needed to
re-authenticate; the locked session must not receive credential input or regain
interaction by requesting focus.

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
trusted-prompt protocols are separate contracts.

## Nested matrices

An inner matrix need not install recovery chrome. It may receive an authorized
copy of a system realm containing defaults and pick its own chrome, background
and overrides within its authority. Supplying that copy is optional; there is no
mandatory global system realm visible to all descendants.

Having those programs available grants no control over physical input or the
outer recovery route. An inner recovery UI, if present, controls only its own
authorized environment. The enclosing system always owns the outer OS-key escape
regardless of inner configuration.
