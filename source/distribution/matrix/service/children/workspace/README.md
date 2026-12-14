# Stock workspace selection and windows

[Catalogue](catalogue.omg) gives each running instance its own monotonic
ticket, even when two instances use the same program. Only placed chrome
can list or select those local tickets. Selection stays with a surviving
instance when another exits. If the active app leaves, the first occupied
slot becomes active. Ticket exhaustion prevents new publication.

## Layout requests

[Workspace](../../../process/children/workspace.omg) checks the current
controller, incarnation and epoch before accepting an APPLY_LAYOUT request.
The following forms reserve all geometry fields and trailing words as zero.

| Request | Effect |
| --- | --- |
| `[16, epoch, 0, 0, 0, 1, 0, 0]` | Tile the live apps in this workspace |
| `[16, epoch, 0, 0, 0, 2, 0, 0]` | Show just the selected app |

[Windows](windows.omg) computes local columns for one to three instances
in slot order. Empty slots consume no width. Each gutter takes eight pixels
and the last column absorbs the remainder. The mode lasts for the current
desktop. Switching modes preserves each app's process and private storage,
the standing workspace, and all launch and surface budgets.

## Publication and input

[Arrangement](../../../process/children/arrangement/windows.omg) previews
geometry in World. [Selection](../../../process/children/selection.omg)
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
The [desktop workload](../../../../../../tools/boot-harness-rs/desktop-runner/workloads_core.omg)
checks three live Notes drafts, an edit to the middle pane and Single mode
retaining the focused draft.
