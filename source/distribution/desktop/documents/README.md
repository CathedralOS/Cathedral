# Files and shared documents

## Browser

[Files](../../applications/files/README.md) connects to its owner over
Interaction. A separate role launch activates the [catalogue](browser.omg)
for exactly that client. The owner supplies all IDs, names and revisions.
An ordinary installation of the same bytes receives no role. The
[Files role specification](../../../../wiki/spec/human_surface/compositor_and_seat.md#files-role)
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
  changes and grants an [editor session](edit.md) separately. No request
  transfers the browser's own role, private storage or a directory of
  readable documents. A receiver may keep a copy of the bytes it saw.

The [Windows owner](../../../../tools/native-desktop/broker.omg)
and [installed owner](../../matrix/process/children/browser/) can offer
different actions. The browser checks availability on each listing.
The [CINE tests](../../../../tools/hosted-folio/README.md) drive the
actual programs through these protocols.

## One-use requests

The [request lifetime](consent.omg) is shared by the Files and editor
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

The [installed owner](../../matrix/process/children/browser/review.omg)
binds the trusted bar's question number to the request serial, slot and
incarnation. Withdrawing removes only that question. The
[Windows owner](../../../../tools/native-desktop/workspace.omg) cancels
unapproved requests down the affected branch when the owner changes its
keyboard or write grant, including in parked Matrices. Restoring access
does not revive the previous approval. Both owners drop the corresponding
session on retirement. Previously delivered copies can survive.

## Opening one saved note as a copy

[Transfer](transfer.omg) is a stock app convention shared by a launcher
and a receiving app. It uses their already granted Interaction connection.
It requires no new kernel call, CXE field or platform service. An ordinary
launch does not depend on it.

The Windows published Notes reader runs inside the workspace owner, which can
preview published Notes. A replacement [Files program](../../../../wiki/spec/human_surface/compositor_and_seat.md#files-role)
needs separate authority for previews. This transfer carries one approved
copy and grants no browsing rights.

[Review](../../../../tools/native-desktop/share.omg)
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

[Folio](../../applications/folio/process/incoming.omg) checks the entire
record, opens a fresh draft and preserves its existing directory. It
refuses an incomplete copy, invalid format or full directory. Save uses
its own ordinary storage protocol. [Process checks](../../../../tools/hosted-folio/README.md)
cover both delivery and ordinary launches. The QEMU desktop currently
uses the ordinary launch path.
