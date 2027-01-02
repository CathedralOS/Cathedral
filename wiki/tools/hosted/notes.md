# Notes save and nested Matrix close checks

[Tools](../index.md) · [Source](../../../tools/hosted/apps/notes/)

Run from the Cathedral root on Linux x86-64.

```sh
omega run --psi-work-budget 1000000000 --target linux_x86_64 tools/hosted/apps/notes/build.omg
omega build --target linux_x86_64 --build-dir build/host/replay-notes tools/hosted/apps/notes/build.omg
build/host/replay-notes/cathedral_hosted_notes
```

[The save test](../../../tools/hosted/apps/notes/main.omg) supplies an empty realm to the
[Notes state machine](../../../source/distribution/applications/notes/app/main.omg).
It types `hi`, presses F1 and verifies the NTS1 bytes received by the peer.
In one run the save succeeds. In the other, the owner disconnects after the
peer receives the record. Notes parks on storage alone. The peer closes
its reply endpoint without sending a status. The kernel must complete the
receive with `PEER_CLOSED` before the adapter reports a transport error.

F1 must bind, list, head and read the committed note. The first read
returns the submitted bytes with revision 27 although HEAD specified 28.
Notes must retain the draft, the error and its unconfirmed revision zero.
Another F1 repeats the lookup without a second create. Only revision 28
can confirm the note. Both runs must end with the original text, one
confirmed object and no unsaved changes.

The failed-switch check supplies F4 with a stale read for the next tab.
It then removes the original object from the listing and retries F1. Notes
must keep the original selection and draft. When that object returns at a
different index, F1 must request its ID and commit the new selection only
after reading the matching revision.

The test uses the same [session transport](../../../tools/hosted/session/kernel/transport.omg)
as [Colors](colors.md). It deliberately picks a note small
enough for one message. Startup, storage metadata, and the read after the
lost acknowledgement use scripted replies. Large notes, object sealing and
native service connections need the [installed Notes scenarios](../../architecture/distribution/labs/apps.md#notes-readback).

[The nested check](../../../tools/hosted/apps/notes/survey.omg) starts a separate session with three slots.
The root Matrix sends LOSS and blocks. A nested Matrix receives the request,
asks Notes and blocks. Only its immediate parent can wake on the editor's
reply. Both levels run the [Matrix survey policy](../../../source/distribution/matrix/service/children/control/main.omg).
The fixture checks waiting, duplicate answers, the final close decision and
collection. It exercises these cases.

| Editor | Nested recovery | Expected root decision |
| --- | --- | --- |
| Unsaved draft | No | Refuse close |
| Confirmed save | No | Allow close |
| Confirmed after reconciliation | Yes | Refuse close |

This replays control traffic with the real scheduler, IPC operations,
document change predicate and Matrix policy. The host supplies the child
topology and recovery input. It does not launch three installed programs or
exercise Matrix admission and hardware isolation.
