# Colors on a hosted kernel session

[Tools](../index.md) · [Source](../../../tools/hosted/apps/colors/)

Run from the Cathedral root on Linux x86-64.

```sh
omega run --psi-work-budget 1000000000 --target linux_x86_64 tools/hosted/apps/colors/build.omg
omega build --target linux_x86_64 --build-dir build/host/replay-colors tools/hosted/apps/colors/build.omg
build/host/replay-colors/cathedral_hosted_colors
```

Both runs should print

```text
COLORS_HOST open d18b35
COLORS_HOST toggle 315ca8
COLORS_HOST reopen 315ca8
PASS: Colors d18b35 -> 315ca8 -> 315ca8
PASS: Colors closed reply, reload without a second write
PASS: Colors held save, owner queries and disconnect
```

The trace records the submitted background covering (13, 18) before
the adapter checks its value. [Compare one run with QEMU](../boot/harness.md#comparing-colors-with-the-desktop)
to find the first differing step. A successful comparison covers only
these three observations. Keep the individual suite results.

The installed process and this executable share the
[resumable driver](../../../source/distribution/applications/colors/process/driver/application.omg)
and [owner protocol](../../../source/distribution/applications/colors/process/driver/owner.omg).
Starting from a fresh process, [main.omg](../../../tools/hosted/apps/colors/main.omg) dispatches the pending
command and gives its completion back to the driver. Each run allows 40
commands. Unexpected commands, incomplete scenarios and extra writes fail.

- [Display](../../../tools/hosted/apps/colors/display.omg) feeds real input events and checks submitted
  rectangles at the coordinates sampled by
  [desktop-colors](../../../tools/boot/qemu/checks/qmp_colors_suites.omg).
  Enter turns amber into blue. Close by clicking the glyph. Start a fresh
  process and session with only the revision and six bytes received by
  storage. The first frame must be blue, with no second write.
- [Storage](../../../tools/hosted/apps/colors/storage.omg) can commit the six bytes and close the reply
  endpoint. The kernel wakes Colors on the storage channel. The adapter
  observes `PEER_CLOSED` and reports a transport error. Require amber with
  a red indicator at revision 27 while the peer holds blue at revision 28.
  Enter reloads the peer's bytes. Require blue at revision 28, a cleared
  error, exactly two reads including startup, and one publish in total.
- The peer can also hold the single publish. Slot 0 blocks on its
  reply and owner traffic. Slot 1 asks for LOSS and HEALTH in turn.
  [Owner](../../../tools/hosted/apps/colors/owner.omg) checks both replies, including BUSY and the original
  revision. Reject the save and require a red error indicator over the
  unchanged amber document. With a live owner, query LOSS again through the
  app's idle control path and require IO_ERROR. In the other run, close both
  owner endpoints before rejecting the save. Both runs require confirmation
  before close.
- [Transport](../../../tools/hosted/session/kernel/transport.omg) uses two tasks and four bootstrap channels on
  the [hosted session fixture](session.md). It checks the
  scheduled caller, blocking event, resumed task, readiness index, delivered
  payloads, empty queues and final grant and channel accounting.

This is a source-level test. Input, acquisition, storage metadata and
presentation acknowledgements are scripted. The test sends the small
document directly through IPC. It bypasses the installed storage object's
mapping, startup, native gate and service handshakes. No kernel-issued gate
is constructed on the host. An actual compositor, guarded disk and cold
boot still need the [guest suite](../boot/harness.md).

## Why expose the pending command?

The process holds one outstanding command while its adapter waits. This
keeps a shared read-only gate in the installed adapter and a mutable session
in the host. It needs no new authority or language feature.

A second experiment passed the adapter as a static callback across packages.
Omega `e1d91b054fd` and `a2c7dfc721a` both rejected this reduced case. In a package
named `lane_driver`, put these declarations in `wait.omg`.

```omega
public data Wait = machine(caller: u64) -> u64;
public machine resume<const Park: Wait>(caller: u64) -> u64 {
    Park(caller)
}
```

Give a Linux application a direct dependency on that package and bind this
entry in its build plan.

```omega
use {lane_driver}/wait.omg;

machine poll(caller: u64) -> u64 { caller }

machine entry() crashes? Trap {
    let chosen: u64 = |wait|::resume::<poll>(1);
    transition chosen == 1 { true -> {}, false -> { crash Trap; } }
}
```

`omega run --target linux_x86_64 build.omg` reports that the specialized
driver selected the caller's package “without direct dependency authority”.
The driver names only the parameter. See Omega's
[package selection rules](https://github.com/CathedralOS/Omega/blob/main/wiki/spec/packages/boundaries.md#selection-versus-carrying-a-type).
Resolving the compiler issue would leave the
[native gate contract](../../spec/execution/components_and_matrices.md#native-gate-issuance-and-hosted-execution)
intact. Hosted Colors still needs its own adapter.
