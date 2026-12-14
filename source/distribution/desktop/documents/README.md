# Opening one saved note

[Transfer](transfer.omg) is a stock app convention shared by a launcher
and a receiving app. It uses their already granted Interaction connection.
It requires no new kernel call, CXE field or platform service. An ordinary
launch does not depend on it.

The Windows Files panel runs inside the workspace owner, which can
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
