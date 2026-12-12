# Notes save and nested Matrix close checks

Run from the Cathedral root on Linux x86-64.

```sh
omega run --psi-work-budget 1000000000 --target linux_x86_64 tools/hosted-notes/build.omg
omega build --target linux_x86_64 --build-dir build/hosted-notes tools/hosted-notes/build.omg
build/hosted-notes/omega-program
```

[The save test](main.omg) supplies an empty realm to the
[Notes state machine](../../source/distribution/applications/notes/app/main.omg).
It types `hi`, presses F1 and verifies the NTS1 bytes received by the peer.
In one run the save succeeds. In the other, the owner disconnects after the
peer receives the record. Notes parks on storage alone. The peer closes
its reply endpoint without sending a status. The kernel must complete the
receive with `PEER_CLOSED` before the adapter reports a transport error. The next
F1 must bind, list, head and read the committed note. Both runs must end
with the original text, one confirmed object and no unsaved changes.

The test uses the same [session transport](../hosted-session/kernel/transport.omg)
as [Colors](../hosted-colors/README.md). It deliberately picks a note small
enough for one message. Startup, storage metadata, and the read after the
lost acknowledgement use scripted replies. Large notes, object sealing and
native service connections need a guest.

[The nested check](survey.omg) starts a separate session with three slots.
The root Matrix sends LOSS and blocks. A nested Matrix receives the request,
asks Notes and blocks. Only its immediate parent can wake on the editor's
reply. Both levels run the [Matrix survey policy](../../source/distribution/matrix/service/children/control/main.omg).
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
