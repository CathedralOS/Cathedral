# Hosted desktop policy tests

[Tools](../index.md) · [Source](../../../tools/hosted/matrix/bridge/)

This program links the shipping Background, Chooser, Colors and Notes Omega applications for a Linux host. It supplies protocol replies directly to each application's state machine. The assertions exercise Background handling unavailable storage, Notes using a temporary document and encoding NTS1, and Chooser acquiring services in picker mode and wrapping keyboard selection.

The [Chooser cases](../../../tools/hosted/matrix/bridge/chooser.omg) also check title and artwork parsing,
bitmap and shape sampling, stale revisions, wrong objects and refusal on
catalogue refresh. A duplicate task and an off-page task must keep distinct
targets. Replacing a task row after drawing must leave the old ticket on
the close request.

The Colors cases reopen an MC01 document, press Enter, and inspect the exact write and expected revision. They cover an acknowledged commit, rejection before commit and loss of a reply after commit. After either failure, Enter reloads the document. Each case counts every emitted write and requires exactly one.

The [Background cases](../../../tools/hosted/matrix/bridge/background.omg) check a resize and refusal during
surface creation or painting. A hidden view parks the app for 100 ticks.
The next wake must poll for a replacement. The test checks the new surface,
dimensions and color and rejects an extra repaint on a repeated grant.
If the grant stays unchanged after a refused paint, the app must report the
original provider error and stop. Use [`omega-apps-test`](../../architecture/distribution/labs/apps.md#installed-app-scenarios)
to check the corresponding service frames, live owner and task exit.

Run both backends from the Cathedral root with the current Omega compiler.

```sh
omega packages update --project tools/hosted/matrix/bridge --target linux_x86_64
omega run --target linux_x86_64 tools/hosted/matrix/bridge/build.omg
omega build --target linux_x86_64 --build-dir build/desktop-policy-test tools/hosted/matrix/bridge/build.omg
build/desktop-policy-test/cathedral_desktop_policy_test
```

An assertion failure raises Trap. Both programs exit with status zero when all assertions pass. These tests run on the host. The independent process and UEFI system tests use the Cathedral user ABI.
