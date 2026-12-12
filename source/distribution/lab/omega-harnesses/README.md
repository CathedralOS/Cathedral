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
[Colors fixture](process/colors.omg) borrows only the Colors launch. The
[Notes fixture](process/notes.omg) gets only Notes after the first subtree
is collected. Both start the same native programs as the desktop.

[Application admission](process/application.omg) installs the Matrix connector
before spawn. The app receives zero startup endpoints, opens owner control
and acquires interaction and storage through the runtime. The fixture owns
synthetic storage, display and input. The guest kernel issues the native
gate and enforces task, memory and IPC authority.

| Program | Scenario | Required observations |
| --- | --- | --- |
| [Colors](../../applications/colors/README.md) | Hold the save, query the owner interface and send an I/O error. Repeat with owner control closed before the reply. | The peer sees one MC01 mutation. Owner queries progress during the save. Image backing, idle and wake behavior and the retained color are checked. |
| [Notes](../../applications/notes/README.md) | Load and edit a short record, repeat with owner disconnect, then edit a 239-byte document. | The published NTS1 bytes include the edit. A pending save preserves the dirty state. The fixture checks owner responses, image contents and wake behavior. |

Each fixture cancels the live app, collects it and compares resource, physical
memory and notification budgets after each case. The supervisor requires
both fixtures to return zero. Read `serial.log` in
`build/boot-harness-rs/omega-apps-test` for failures. Suite 3 identifies
Colors and suite 4 identifies Notes. The runner accepts diagnostics between
the two pass lines.

Use [hosted Colors](../../../../tools/hosted-colors/README.md) and
[hosted Notes](../../../../tools/hosted-notes/README.md) for deterministic
lost replies and reconciliation. The guest cases above reject a pending
save explicitly. Use `desktop-colors` and `notes-test` for cold persistence
and the desktop display.
