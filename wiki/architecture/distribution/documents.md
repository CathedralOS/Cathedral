# Document lifecycle

[Distribution guide](index.md) · [Specification](../../spec/README.md)

## Desktop clipboard

Within one installed desktop press **F8**, release it and press **C**
to copy from the focused app. Focus a recipient and press **F8**, then
**V** to paste. [Signal](../../tools/packaging/programs.md#build-in-a-separate-workspace)
offers its displayed switch position. [Notes](apps/notes.md) supports both
commands. Closing the source leaves a copy in that desktop's memory until
another successful copy or the end of the desktop instance. Nested desktops
have separate clipboards. Avoid copying secrets. The receiving app can
retain pasted text.

The [stock Matrix](../../../source/distribution/matrix/process/shared/view/clipboard_seat.omg)
observes key presses delivered from the parent seat to an app's input queue.
An app's local input producer cannot issue these gestures. Both presses must
reach the same focused app on the same stream and view. Each step expires
after 300 ticks. A different press, pointer click or input cancellation
interrupts the sequence. The broker checks the active slot, process
incarnation, grant epoch, stream, interruption cycle and Interaction import
at use. One gesture allows one request. A client cannot enumerate contents.

Implement this optional [Interaction convention](../../../source/distribution/desktop/documents/clipboard.omg)
using eight 64-bit words without attachments. The stock desktop uses the
following encoding.

| Word | Copy request | Paste request | Successful reply |
| --- | --- | --- | --- |
| 0 | `0x3159504f43504c43` | `0x3154534150504c43` | Zero |
| 1 | Current view epoch | Current view epoch | Requester's epoch |
| 2 | Byte length, 1–40 | Zero | Pasted length or zero for copy |
| 3–7 | Text | All zero | Pasted text or all zero for copy |

Pack printable ASCII bytes from the least significant byte of word 3
and zero all unused bytes. Check the status, epoch, length, character set
and padding before accepting text. A refused copy leaves the previous
clipboard intact. An absent copy, expired permission or unsupported owner
may deny the request. Leave the draft alone on failure and wait for a new
gesture. No path, storage identifier, service handle or application-specific
storage format travels with the text.

## Files and shared documents

[Source](../../../source/distribution/desktop/documents/)

### Browser

[Files](apps/files.md#files) connects to its owner over
Interaction. A separate role launch activates the [catalogue](../../../source/distribution/desktop/documents/browser.omg)
for exactly that client. The owner supplies all IDs, names and revisions.
An ordinary installation of the same bytes receives no role. The
[Files role specification](../../spec/human_surface/compositor_and_seat.md#files-role)
defines what may be listed and what needs separate approval.

* `LIST` returns an epoch, count and supported actions. Each `ITEM`
  at that epoch returns an ID, revision, kind, parent and up to 24
  bytes of printable ASCII. Zero denotes the root. Item IDs and epochs
  have meaning only to this owner and client. A `PROGRAM` is a launch
  offer. An `EXECUTABLE` is an ordinary file that may also support the
  same operations as `TEXT`. The owner checks the actual object, its
  edition and the current action before launching or changing it.
* `REQUEST` proposes one action against that epoch and revision.
  A pending request cannot be overwritten. Use `STATUS` with its ticket
  to distinguish pending, done and refused. Never repeat the operation
  to recover a reply. A changed catalogue requires fresh selection.
* The owner resolves sibling launches, validates proposed directory
  changes and grants an [editor session](#editing-one-shared-document) separately. No request
  transfers the browser's own role, private storage or a directory of
  readable documents. A receiver may keep a copy of the bytes it saw.

The [Windows owner](../../../tools/desktop/programs/broker.omg)
and [installed owner](../../../source/distribution/matrix/process/children/browser) can offer
different actions. The browser checks availability on each listing.
The [CINE tests](../../tools/hosted/folio.md) drive the
actual programs through these protocols.

### One-use requests

The [request lifetime](../../../source/distribution/desktop/documents/consent.omg) is shared by the Files and editor
protocols. Each Interaction peer has separate state for each protocol.
The serial starts at one, increases for every accepted proposal and never
wraps. A pending request freezes the target and payload in that session.
Its number alone cannot authorize a caller or answer a prompt.

After checking the live caller, current policy, exact scope and any
required user approval, the owner redeems that serial **before** issuing
the operation. The request stays pending until its receipt arrives.
During that interval a second redemption, withdrawal or replacement
proposal fails. A refused action needs a new proposal. Losing a reply
calls for `STATUS`, never a repeat of the operation.

A client can withdraw its own proposal before redemption. Send
`[WITHDRAW, serial, 0, 0, 0, 0, 0, 0]` on the same connection using the
opcode from the originating protocol. Files receives
`[0, REFUSED, 0, 0, 0, 0, 0, 0]`. The editor receives its ordinary
`DENIED` status and keeps the local draft. A stale serial, nonzero tail,
wrong protocol or already redeemed request returns an error. Withdrawal
cannot undo an operation already issued.

The [installed owner](../../../source/distribution/matrix/process/children/browser/review.omg)
binds the trusted bar's question number to the request serial, slot and
incarnation. Withdrawing removes only that question. The
[Windows owner](../../../tools/desktop/workspace/workspace.omg) cancels
unapproved requests down the affected branch when the owner changes its
keyboard or write grant, including in parked Matrices. Restoring access
does not revive the previous approval. Both owners drop the corresponding
session on retirement. Previously delivered copies can survive.

### Opening one saved note as a copy

[Transfer](../../../source/distribution/desktop/documents/transfer.omg) is a stock app convention shared by a launcher
and a receiving app. It uses their already granted Interaction connection.
It requires no new kernel call, CXE field or platform service. An ordinary
launch does not depend on it.

The Windows published Notes reader runs inside the workspace owner, which can
preview published Notes. A replacement [Files program](../../spec/human_surface/compositor_and_seat.md#files-role)
needs separate authority for previews. This transfer carries one approved
copy and grants no browsing rights.

[Review](../../../tools/desktop/programs/services/share.omg)
contains the record index, published revision, installation catalogue
generation and chosen slot. Cancel, focus changes and permission changes
invalidate the proposal. The owner checks those facts again at approval
and launches only a closed, available target. The approved app may retain
the bytes. Nothing in this convention lets the recipient enumerate, fetch
another revision, write back to Notes or use the source's Storage connection.

Before executing the first instruction, the owner puts one bounded copy
in that instance's session. The second argument `OPEN_COPY` invites a
read. It conveys no authority on its own. After acquiring Interaction
and before its first view or poll the app can request eight words
`[READ, offset, 0, 0, 0, 0, 0, 0]`. The first offset is zero. A successful
reply is `[0, length, offset, data0, …, data4]` with up to 40 little-endian
bytes, zero-padded in the last chunk. The length includes the four-byte
NTS1 header and cannot exceed 244. The owner discards the offer after
the last chunk, an invalid read, a view or poll, or process retirement.
There is no retry by object number or title.

[Folio](../../../source/distribution/applications/folio/process/incoming.omg) checks the entire
record, opens a fresh draft and preserves its existing directory. It
refuses an incomplete copy, invalid format or full directory. Save uses
its own ordinary storage protocol. [Process checks](../../tools/hosted/folio.md)
cover both delivery and ordinary launches. The QEMU desktop currently
uses the ordinary launch path.

## Editing one shared document

[Source](../../../source/distribution/desktop/documents/)

The [edit session](../../../source/distribution/desktop/documents/edit.omg) belongs to one freshly launched Interaction
peer. The owner selects a document and retains its identity. The editor
receives a snapshot and its revision. It cannot browse the source
directory, change the target or access a Storage connection through
this protocol. A separate [Open copy](#files-and-shared-documents) launch grants no
publication requests.

### Launch

The owner installs the selected NTS1 body as a [one-use offer](../../../source/distribution/desktop/documents/transfer.omg)
and opens the edit session at a nonzero revision before the first
instruction. The second entry argument `EDIT` invites the editor to fetch
that offer using the ordinary `READ` requests. The argument alone grants
nothing. [Folio](../../../source/distribution/applications/folio/process/incoming.omg) accepts
a complete, valid NTS1 document and an initial `READY` status with
sequence zero. A missing body or edit session ends this launch.

### Messages

Each request and reply carries eight 64-bit words over Interaction.
No handles accompany them. These opcodes are local desktop conventions.
Offsets and lengths count bytes, including the four-byte NTS1 header.

| Request | Effect |
| --- | --- |
| `[STATUS, 0, 0, 0, 0, 0, 0, 0]` | Read the current decision without consuming it. |
| `[WRITE, length, offset, data0, …, data4]` | Append the next 40 bytes or the remaining tail. Start at zero. Use little-endian words and zero padding. |
| `[PUBLISH, expected_revision, next_sequence, 0, 0, 0, 0, 0]` | Freeze the complete candidate for owner review. |
| `[WITHDRAW, sequence, 0, 0, 0, 0, 0, 0]` | [Withdraw](#one-use-requests) that pending proposal before redemption. A successful withdrawal discards the upload and returns `DENIED`. |

A successful reply is
`[0, outcome, revision, sequence, uploaded, 0, 0, 0]`.
A nonzero first word means the request failed. Length must stay fixed
between 4 and 244. Malformed or incomplete uploads cannot be submitted.
The first publication uses sequence 1. The sequence advances once per
accepted proposal, including proposals the owner later declines.
While a decision is pending, further writes and submissions fail and
leave the pending bytes intact.

### Decision and recovery

The owner checks the document codec, current grant, editor instance,
target, revision and exact candidate when processing a decision. The
owner redeems that sequence once before publishing. Only a successful
conditional update for the redeemed sequence can produce `SAVED`. The owner signals
the editor to read status when the decision changes.

| Outcome | Editor behavior |
| --- | --- |
| `READY` | Start at the offered revision. |
| `PENDING` | Keep the submitted bytes and guard against closing. Allow further local edits. |
| `SAVED` | Require the matching sequence and a newer revision. Confirm exactly the submitted bytes. |
| `DENIED` | Retain the draft. A new Save can submit a fresh proposal. |
| `CONFLICT` | Keep local changes. The source has changed and a new grant is required. |
| `REVOKED` | Discard staged bytes on the owner side. The editor keeps its local draft and cannot submit again. |

[Folio's publisher](../../../source/distribution/applications/folio/process/outgoing.omg) checks
status on wake. An ambiguous publication stays protected until a matching
decision arrives. It never retries a publication automatically. An
approval during typing advances the confirmed snapshot while preserving
the current text, selection and undo history.
