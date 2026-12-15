# Installed app scenarios

[Distribution guide](../index.md) · [Specification](../../../spec/README.md)

[Source](../../../../source/distribution/lab/omega-harnesses/)

Run `omega-apps-test` with the [boot harness](../../../../tools/boot-harness-rs/README.md)
to test native startup, IPC, control and cleanup in one QEMU boot. From the
Cathedral root with a built harness, an absolute compiler path and QEMU on
the machine, run the following command.

```sh
build/tools/harness/omega-program --boot "$PWD" "$OMEGA_BIN" linux_x86_64 omega-apps-test 120000 256 /usr/bin/qemu-system-x86_64 -
```

The [profile](../../../../tools/boot-harness-rs/profiles/omega-apps.json)
starts a [supervisor](../../../../source/distribution/lab/supervision/process/scenarios/apps.omg). The
[Colors fixture](../../../../source/distribution/lab/omega-harnesses/colors/main.omg) borrows only the Colors launch. The
[Notes fixture](../../../../source/distribution/lab/omega-harnesses/notes/main.omg) gets only Notes after the first subtree
is collected. The [Background fixture](../../../../source/distribution/lab/omega-harnesses/background/main.omg) then gets
only Background. Each starts the same native program as the desktop.

[Application admission](../../../../source/distribution/lab/omega-harnesses/support/application.omg) installs the Matrix connector
before spawn. The app receives zero startup endpoints, opens owner control
and requests services through the runtime. The fixture supplies controlled
providers. The guest kernel issues the native
gate and enforces task, memory and IPC authority.

| Program | Scenario | Required observations |
| --- | --- | --- |
| [Colors](../apps/desktop.md#colors-in-omega) | Hold the save, accept the record and return an I/O error. Send Enter to reconcile. In a separate round, close owner control and reject the save. | The peer sees one MC01 mutation per round. Owner queries progress during the save. The screen stays blue with a red indicator until readback confirms amber. |
| [Notes](../apps/notes.md#notes-in-omega) | Edit a short record, repeat with owner disconnect, then extend a 239-byte document to 240 bytes. | One publish per run. A stale reply preserves the draft and the error. A matching readback clears both the error and the unsaved flag. |
| [Background](../apps/desktop.md#replaceable-background) | Grant interaction alone. Replace the display after painting, during creation or during painting. Repeat a refusal under the same grant. | The runtime refuses storage. A changed grant gets a new surface. Refusal under an unchanged grant returns the provider error. |

The [Colors storage fixture](../../../../source/distribution/lab/omega-harnesses/colors/storage.omg) starts with blue
at revision 1. It checks the scoped publish request and all six MC01 bytes
plus zero padding. In the first round it retains the submitted bytes as
revision 2 even though the caller receives `IO_ERROR`. After another Enter,
Colors must bind, list and read again. With the read still outstanding,
HEALTH must report blue at revision 1 and LOSS must still report the error.
Only after the reply can the indicator clear and HEALTH report amber at
revision 2. The fixture refuses any second publish.

The [Background fixture](../../../../source/distribution/lab/omega-harnesses/background/main.omg) starts with a 640 × 480
view at epoch 77. Its first two runs replace that view after painting,
once with the owner still connected and once after owner disconnect.
In round 2 it refuses surface creation. In round 3 it refuses a paint and
withdraws the view at the recheck. Background must stay idle until a
notification. All four paths must paint a 320 × 200 replacement on
surface 12 at epoch 78 and keep responding to the connected owner.
Round 4 refuses a paint and reports epoch 77 again. The fixture allows
600 ticks to collect the exact `DENIED` return. A timeout, cancellation,
fault or different error fails the case.

Each fixture cancels any remaining live app, collects the child and compares
resource, physical memory and notification budgets after each case.
The supervisor requires
all three fixtures to return zero. Read `serial.log` in
`build/boot-harness-rs/omega-apps-test` for failures. Suite 1 identifies
Background, suite 3 identifies Colors and suite 4 identifies Notes.
The runner accepts diagnostics between ordered pass lines.

Use [hosted Colors](../../../../tools/hosted-colors/README.md) and
[hosted Notes](../../../../tools/hosted-notes/README.md) for deterministic
reply endpoint closure and reconciliation. The supervised guest keeps
the storage connection open and returns an explicit error. Use
`desktop-colors`, `notes-test` and `notes-recovery-test` for cold
persistence, live provider replacement and the desktop display.

### Notes readback

The [Notes provider](../../../../source/distribution/lab/omega-harnesses/notes/storage.omg) exposes object 42 in realm 17.
It verifies the scoped requests, revision, lengths, NTS1 bytes and zero
padding. It retains the submitted page and reports `IO_ERROR` after the
only publish. The [driver](../../../../source/distribution/lab/omega-harnesses/notes/main.omg) requires a red paint. The
owner-disconnect case stops there.

With an owner, the app must answer LOSS and HEALTH during the held save
and again after the error. The fixture waits for idle, signals a wake and
sends F1. Notes must bind, list, head and request exactly the revision and
length advertised by HEAD. While that read is held, the owner must still
see revision 1, the edited length, the error and unsaved changes.

For the 240-byte draft, the first readback deliberately reports revision 1
on the new bytes despite a request for revision 2. Notes must keep the
error, wait for another wake and repeat the lookup on F1. Only the
matching readback can yield a green paint, revision 2 and a clean owner
report. The [hosted check](../../../../tools/hosted-notes/README.md)
tests the same mismatch after an uncertain create.

### Chooser catalogue

Run `omega-chooser-test` to check the installed [Chooser](../apps/chooser.md#chooser-omega-login-picker-and-desktop-taskbar).
Four fixture and app pairs would need eight launch grants in the shared
suite. The planner allows seven. This [profile](../../../../tools/boot-harness-rs/profiles/omega-chooser.json)
starts the [Chooser fixture](../../../../source/distribution/lab/omega-harnesses/chooser/main.omg) directly with one launch.

```sh
build/tools/harness/omega-program --boot "$PWD" "$OMEGA_BIN" linux_x86_64 omega-chooser-test 120000 256 /usr/bin/qemu-system-x86_64 -
```

The fixture admits a fresh picker with startup argument 1 in each round.
It holds the first directory reply while checking owner LOSS and HEALTH.
The [hosted test](../../../../tools/hosted-chooser/README.md) uses the
same [catalogue data](../../../../source/distribution/lab/omega-harnesses/chooser-cases/catalogue.omg). Here the fixture
[seals the page](../../../../source/distribution/lab/omega-harnesses/chooser/catalogue.omg) before transfer.
On a valid 51-row page, the picker must request
the continuation at cursor 51, receive end of directory, skip Template and
request exactly one launch of User (object 2) on Enter. The fixture answers
that request itself.

Five more rounds change one property each. The fixture supplies nonzero
name padding, a UTF-8 surrogate, a duplicate object ID, a count of 52 or
a cursor past the last ID. Each must stop at the first page and issue no
launch request. In every round the fixture checks image data and padding,
queries LOSS during the image transfer, waits for a new poll, then cancels
the picker and checks that the budgets recover.

Look for `Omega chooser catalogue/control/images PASS` followed by
`Returned(0)` in `build/boot-harness-rs/omega-chooser-test/serial.log`.
On failure, suite 2 reports the step and the zero-based round.

### Rebuilding one fixture

The [Colors wrapper](../../../../source/distribution/lab/omega-harnesses/native-colors/build.omg) selects the provider in
[`colors/`](../../../../source/distribution/lab/omega-harnesses/colors/build.omg) and the [Notes wrapper](../../../../source/distribution/lab/omega-harnesses/native-notes/build.omg)
selects the provider in [`notes/`](../../../../source/distribution/lab/omega-harnesses/notes/build.omg). The
[Background wrapper](../../../../source/distribution/lab/omega-harnesses/native-background/build.omg) selects the provider in
[`background/`](../../../../source/distribution/lab/omega-harnesses/background/build.omg) and the [Chooser wrapper](../../../../source/distribution/lab/omega-harnesses/native-chooser/build.omg)
selects [`chooser/`](../../../../source/distribution/lab/omega-harnesses/chooser/build.omg). All four use
[shared admission and test helpers](../../../../source/distribution/lab/omega-harnesses/support/build.omg). The other four
[lab providers](../../../../source/distribution/lab/omega-harnesses/process/main.omg) can change independently of these apps.

After a warm run, change a Colors assertion and repeat `omega-apps-test`.
The harness should compile only the Colors fixture and still execute all three
apps. Check `inputs.tsv` and `receipt.json` under
`build/omega-component/distribution/lab/omega-harnesses/native-notes/`.
The inputs should include `notes/` and `support/`, and the receipt should
keep its modification time. An edit under `support/` invalidates all four fixtures.
