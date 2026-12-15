# Ask and Terminal

[Tools](../index.md) · [Source](../../../tools/desktop/)

Click the centered sparkle field on the [Windows desktop](overview.md) or
press **Ctrl+Space** to open Ask.
Type `could you show me my files please` and press **Enter**. Check that
the proposed action says **Open Files**, then choose **Allow once** or
press **Enter** again. **No** or **Backspace** drops the request.
**Esc** closes the panel.

Click the **>_** icon or press **Ctrl+grave** (the backtick key) to see
short commands next to the actions. Both panels use the same small,
local phrase matcher. They have no connection to an AI service, the
network or a host shell.

| In Ask | In Terminal | What you can approve |
| --- | --- | --- |
| `take a note` | `run notes` | Open or focus Notes |
| `open colors` | `run colors` | Open or focus Colors |
| `open folio` | `run folio` | Open or focus [Folio](../../architecture/distribution/apps/folio.md#folio) when installed here |
| `open a nested matrix` | `nest` | Open Nested |
| `show my documents` | `ls` | Open Files |
| `show settings` | `settings` | Open Settings |
| `open task manager` | `ps` | Open Tasks |
| `show system monitor` | `top` | Open Monitor |
| `maximize this window` | `maximize` | Maximize the focused window |
| `restore this window` | `restore` | Restore the focused window |
| `minimize this window` | `minimize` | Minimize the focused window |

Only actions offered by the current workspace appear in the list.
Click a row to review it, or use the arrow keys with an empty prompt
and press **Enter**. Holding **Enter** never confirms a request.
A double click on the submit arrow lands on **No**.

### Installed applications

Both panels accept an exact title, `open` followed by the title, or
`run` followed by the title. Case does not matter. The
[guest and Windows title matcher](../../../source/distribution/applications/chooser/policy/interaction/titles.omg)
checks the whole request. A duplicate or a conflict with a built-in
action such as Files leaves the request unapproved. Pick a specific row
to disambiguate. The number beside an installed title identifies its
local installation slot. Check that number and the title before allowing
the request. An app can choose its own title.

The owner offers installed titles only when the current Matrix can
show their metadata, the title record is valid, and the task owner can
open or focus the program. Apps with punctuation in their titles can
still be selected from the list. Ask does not search other Matrices,
host files, or a remote catalogue.

### Commands and history

Use **F1** or type `help` to see the list. `history` shows the last eight
decisions in this Matrix, newest first. Choosing a previous action starts
a fresh request. `clear` returns to the list and keeps the decision log.
`ask` and `terminal` switch views. `exit` closes the panel.

The prompt accepts up to 56 letters, digits and spaces. Each request
must match one phrase. For example, `open notes and delete files` is
refused in full. A submitted request clears the prompt.

## How approval works

1. The [workspace](../../../tools/desktop/workspace/desk.omg) supplies an offer and a nonzero focus
   generation. Each Matrix keeps a separate [command state](../../../tools/desktop/command.omg)
   and [broker](../../../tools/desktop/workspace/actions.omg). Neither commands nor history navigate to
   another Matrix's windows.
2. The planner maps text to a single operation ID. A planner can suggest
   an operation without supplying a program, target handle, path, input
   event or capability. Discovery and selection both use `offered`.
3. `propose` admits at most one pending request and binds it to the offer
   and generation. A new proposal cannot replace a pending one. For an
   installed program the owner records the local slot, catalogue revision
   and running instance ticket. Review shows the offered title.
4. Owner input calls `decide` with the reviewed request ID. A matching
   decision consumes the request before returning an operation. A changed
   offer or generation invalidates the approval. Closing the panel revokes
   the request. The caller checks the returned action again through the
   ordinary desktop admission path. Changing the catalogue or replacing a
   running instance expires an installed-app proposal, even if a new app
   has the same title and slot.
5. History records a local sequence number, operation, catalogue revision
   and decision. Changing the catalogue hides previous installed actions. A
   refusal omits the operation. The panel hides names that are no longer
   offered. Approval records permission to try an action. A launch can
   still fail. Prompt text and decisions are excluded from saved installs.

This prototype runs in the desktop owner. A future external planner
would need its own [principal](../../design/part_1_authority/06_agents_as_principals.md)
and scoped requests. Keep [input channels](../../spec/human_surface/input_channels.md),
[focus routing](../../spec/human_surface/focus_routes.md), the broker
and confirmation UI under owner control. Request IDs are local sequence
numbers and confer no authority on their own.

[Regression checks](../../../tools/desktop/checks/action_checks.omg) cover phrase matching, terminal
aliases, pointer and keyboard review, repeated keys, stale offers, replay,
revocation and the bounded decision log. The [desktop checks](../../../tools/desktop/check.omg)
also exercise a catalogue refresh during review and launch a CXE through Terminal.
