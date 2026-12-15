# Placement and selection

Historical implementation record. Use the [current architecture](../../architecture/repository_layout.md) for active paths.

## Stock matrix configuration

[Source](../../../source/distribution/matrix/service/children/configuration/)

Start at [main.omg](../../../source/distribution/matrix/service/children/configuration/main.omg) for live layout: check authority, reject a busy
owner, validate the request, then plan placements by role. Its inputs and results
are named values. [wire.omg](../../../source/distribution/matrix/service/children/configuration/wire.omg) decodes the actual eight-word IPC request;
[placement.omg](../../../source/distribution/matrix/service/children/configuration/placement.omg) checks the bottom bar and workspace geometry with
bounded arithmetic. Chrome takes the bottom bar, app positions take the workspace,
and background takes the full extent. Only standing app placements are remembered.

[Workspace](../../../source/distribution/matrix/process/children/arrangement/workspace.omg) also handles two
[window mode requests](#stock-workspace-selection-and-windows) on the same controller endpoint.
These preserve the standing workspace. The [arrangement transaction](../../../source/distribution/matrix/process/children/arrangement/arrangement.omg)
rechecks the controller, incarnation, epoch and World placements before
committing the local change. A regular geometry request returns to Single mode.

Saved settings enter through [encoding.omg](../../../source/distribution/matrix/service/children/configuration/encoding.omg), with canonical names
in [name.omg](../../../source/distribution/matrix/service/children/configuration/name.omg). The chooser calls this codec directly. CTHMAT02 is the
stock distribution's file format, not a universal platform configuration or a
source of authority. Rust's public representation remains in distribution
contracts for installer/tools and as an independent compatibility oracle.

The [native adapter](../../../source/distribution/matrix/bridge/policy/configuration/main.omg) translates the
Rust host's temporary packets. Native operation numbers, word offsets and numeric
status codes belong there; they do not shape the service's domain API.

Compiled conformance tests compare every single-byte mutation, resource and
legacy bounds, UTF-8 names, and 100,000 placement combinations plus u64 overflow
boundaries. Live-layout tests cover refusal precedence and role placements. Guest
`settings_test.py` checks saved/live application, retained drafts, later launches
and cold persistence. The default Rust host tests include the compiled policy on
Windows; other hosts must not silently substitute Rust for the native export.

## Stock workspace selection and windows

[Source](../../../source/distribution/matrix/service/children/workspace/)

[Catalogue](../../../source/distribution/matrix/service/children/workspace/catalogue.omg) gives each running instance its own monotonic
ticket, even when two instances use the same program. Only placed chrome
can list or select those local tickets. Selection stays with a surviving
instance when another exits. If the active app leaves, the first occupied
slot becomes active. Ticket exhaustion prevents new publication.

### Layout requests

[Workspace](../../../source/distribution/matrix/process/children/arrangement/workspace.omg) checks the current
controller, incarnation and epoch before accepting an APPLY_LAYOUT request.
The following forms reserve all geometry fields and trailing words as zero.

| Request | Effect |
| --- | --- |
| `[16, epoch, 0, 0, 0, 1, 0, 0]` | Tile the live apps in this workspace |
| `[16, epoch, 0, 0, 0, 2, 0, 0]` | Show just the selected app |

[Windows](../../../source/distribution/matrix/service/children/workspace/windows.omg) computes local columns for one to three instances
in slot order. Empty slots consume no width. Each gutter takes eight pixels
and the last column absorbs the remainder. The mode lasts for the current
desktop. Switching modes preserves each app's process and private storage,
the standing workspace, and all launch and surface budgets.

### Publication and input

[Arrangement](../../../source/distribution/matrix/process/children/arrangement/windows.omg) previews
geometry in World. [Selection](../../../source/distribution/matrix/process/children/arrangement/selection.omg)
also stages a fresh partition during launch and retirement while tiled.
The old scene stays active during publication. A failed proposal leaves
the old placements intact. A late cancellation after remote commit restores
the old scene before releasing the request.

On acceptance, resized apps receive fresh view epochs and redraw. Hidden
apps lose captures, held input and frame demand. A fresh routed press
updates the catalogue and chrome management target independently of World's
per-group keyboard routing. App names and nesting depth have no role in
placement.

Run `omega run --psi-work-budget 100000000 tools/omega-user/matrix-policy-test/build.omg`
from the repo root for placement, sparse slots, bounds and wire syntax.
The [desktop workload](../../../tools/boot-harness-rs/desktop-runner/workloads_core.omg)
checks three live Notes drafts, an edit to the middle pane and Single mode
retaining the focused draft.

## Native configuration adapter

[Source](../../../source/distribution/matrix/bridge/policy/configuration/)

[main.omg](../../../source/distribution/matrix/bridge/policy/configuration/main.omg) dispatches the temporary Rust call envelope to
[bytes.omg](../../../source/distribution/matrix/bridge/policy/configuration/bytes.omg) or [layout.omg](../../../source/distribution/matrix/bridge/policy/configuration/layout.omg). The service owns the actual
[saved format](../../../source/distribution/matrix/service/children/configuration/encoding.omg),
[IPC syntax](../../../source/distribution/matrix/service/children/configuration/wire.omg) and
[layout decisions](../../../source/distribution/matrix/service/children/configuration/main.omg).

The native envelope has 128 u64 words. Operation 1 normalizes 104 file bytes
stored one per word starting at 16. Operation 2 takes margin/bar/gap/width/height
in words 1-5 and returns chrome/workspace rectangles in 16-23. Both return 1 on
success and 0 on refusal.

Operation 18 accepts host-authenticated authority/busy facts in 2-3, extent in
4-5, standing positions in 6 and the original IPC words in 16-23. It returns a
native status, with accepted chrome/app/background rectangles in 32-51 and
remembered app positions in 52. Exact caller, epoch and resource custody stay
with the Rust host. This envelope is a migration detail, not another IPC protocol.

## Native workspace codec

[Source](../../../source/distribution/matrix/bridge/policy/workspace/)

Start at [main.omg](../../../source/distribution/matrix/bridge/policy/workspace/main.omg): route catalogue operations to
[catalogue.omg](../../../source/distribution/matrix/bridge/policy/workspace/catalogue.omg) and switch operations to
[selection.omg](../../../source/distribution/matrix/bridge/policy/workspace/selection.omg). These files translate the Rust host's opaque
words, query tags and command numbers. The actual policies live under
[service/children/workspace](#stock-workspace-selection-and-windows).

The catalogue codec preserves the monotonic ticket counter, selected position
and three app records. The switch codec preserves the operation ticket, first
refusal and ready/waiting command. A fatal failure cannot complete into a
successful finish. Neither codec owns tasks, grants, scene resources or the
host's authenticated connection checks.

The unchanged Rust catalogue and switch adapters exercise these codecs in the
compiled matrix tests and ordinary desktop. See the service README for the
pending-switch and late-commit guest fixtures.
