# Installed app scenarios

Run `omega-apps-test` with the [boot harness](../../../../tools/boot-harness-rs/README.md)
to test native startup, IPC, control and cleanup in one QEMU boot. From the
Cathedral root with a built harness, an absolute compiler path and QEMU on
the machine, run the following command.

```sh
build/tools/harness/omega-program --boot "$PWD" "$OMEGA_BIN" linux_x86_64 omega-apps-test 120000 256 /usr/bin/qemu-system-x86_64 -
```

The [profile](../../../../tools/boot-harness-rs/profiles/omega-apps.json)
starts a [supervisor](../supervision/process/scenarios/apps.omg). The
[Colors fixture](colors/main.omg) borrows only the Colors launch. The
[Notes fixture](notes/main.omg) gets only Notes after the first subtree
is collected. The [Background fixture](background/main.omg) then gets
only Background. Each starts the same native program as the desktop.

[Application admission](support/application.omg) installs the Matrix connector
before spawn. The app receives zero startup endpoints, opens owner control
and requests services through the runtime. The fixture supplies controlled
providers. The guest kernel issues the native
gate and enforces task, memory and IPC authority.

| Program | Scenario | Required observations |
| --- | --- | --- |
| [Colors](../../applications/colors/README.md) | Hold the save, accept the record and return an I/O error. Send Enter to reconcile. In a separate round, close owner control and reject the save. | The peer sees one MC01 mutation per round. Owner queries progress during the save. The screen stays blue with a red indicator until readback confirms amber. |
| [Notes](../../applications/notes/README.md) | Load and edit a short record, repeat with owner disconnect, then edit a 239-byte document. | The published NTS1 bytes include the edit. A pending save preserves the dirty state. The fixture checks owner responses, image contents and wake behavior. |
| [Background](../../applications/background/README.md) | Grant interaction alone and resize from 640 × 480 to 320 × 200. Repeat with owner disconnect during the second poll. | The runtime refuses storage. Each grant gets a new surface painted at the granted dimensions. The app answers owner queries during held polls, parks after painting and wakes on notification. |

The [Colors storage fixture](colors/storage.omg) starts with blue
at revision 1. It checks the scoped publish request and all six MC01 bytes
plus zero padding. In the first round it retains the submitted bytes as
revision 2 even though the caller receives `IO_ERROR`. After another Enter,
Colors must bind, list and read again. With the read still outstanding,
HEALTH must report blue at revision 1 and LOSS must still report the error.
Only after the reply can the indicator clear and HEALTH report amber at
revision 2. The fixture refuses any second publish.

Each fixture cancels the live app, collects it and compares resource, physical
memory and notification budgets after each case. The supervisor requires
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

## Rebuilding one fixture

The [Colors wrapper](native-colors/build.omg) selects the provider in
[`colors/`](colors/build.omg) and the [Notes wrapper](native-notes/build.omg)
selects the provider in [`notes/`](notes/build.omg). The
[Background wrapper](native-background/build.omg) selects the provider in
[`background/`](background/build.omg). All three use
[shared admission and test helpers](support/build.omg). The other five
[lab providers](process/main.omg) can change independently of these apps.

After a warm run, change a Colors assertion and repeat `omega-apps-test`.
The harness should compile only the Colors fixture and still execute all three
apps. Check `inputs.tsv` and `receipt.json` under
`build/omega-component/distribution/lab/omega-harnesses/native-notes/`.
The inputs should include `notes/` and `support/`, and the receipt should
keep its modification time. An edit under `support/` invalidates all three fixtures.
