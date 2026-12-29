# Chooser catalogue replay

[Tools](../index.md) · [Source](../../../tools/hosted/apps/chooser/)

From the Cathedral root with the [boot harness](../boot/harness.md#choosing-a-hosted-check)
built, run the picker on Linux x86-64.

```sh
build/host/harness/cathedral_harness --hosted "$PWD" "$OMEGA_BIN" chooser both
build/host/harness/cathedral_harness --hosted "$PWD" "$OMEGA_BIN" chooser cached
```

The first command runs the same assertions in Psi and a fresh native build.
The second checks the inputs and binary before reusing an existing cached
build. For a tight loop on **unchanged** code, run
`build/host/replay/chooser/cathedral_hosted_chooser` directly. That skips all input checks.

Expect `PASS: Chooser requested User once and refused five malformed catalogues`.
[The driver](../../../tools/hosted/apps/chooser/main.omg) uses a fresh [picker](../../../source/distribution/applications/chooser/app/main.omg)
for every case. It passes replies through the app's typed exchange, leaving
its state private.

1. Acquire interaction and storage. Bind realm 17 and require the first
   ENTRIES request at cursor zero with room for 4,080 bytes.
2. Feed a [shared page](../../../source/distribution/lab/omega-harnesses/chooser-cases/catalogue.omg)
   through the same [row validator](../../../source/platform/contracts/reference/storage/entries.omg)
   the installed adapter uses. Require acceptance of exactly the valid case.
3. On success require a continuation at 51. After the empty final reply,
   send Enter and expect one launch request for User (object 2). Give back
   receipt 99, require a status query for that receipt and answer running.
4. On invalid padding, UTF-8, ordering, row count or cursor, report an I/O
   error to the picker. Enter must reach display setup without a continuation
   or launch. Both paths must request the first surface for display 77.

The host scripts acquisition, time, service replies and input. It uses no
kernel gate. Run [`omega-chooser-test`](../../architecture/distribution/labs/apps.md#chooser-catalogue)
for the same catalogues in sealed pages, process startup, IPC, owner replies,
image transfer, refresh and budget recovery. Both providers record the
launch request. A real launch and display need the desktop suite.
