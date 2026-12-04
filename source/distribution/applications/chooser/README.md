# Chooser: Omega login picker and desktop taskbar

The installed chooser is a standalone Omega process. [native entry](native/main.omg) invokes [process/main.omg](process/main.omg), which acquires interaction and storage links, runs the app, and cleans up. Its manifest requests required imports without granting authority. The startup argument picks login-picker or taskbar mode and names the launcher's scoped object.

The app takes named `State` and `Exchange` values and returns a `Command`. `Exchange` holds the frame, 4,080-byte payload (one directory page or raster chunk), transport result, startup argument, and wait request; `Phase` names the active continuation. No host opcode or 4,096-word packet appears in this app API.

Start at [app/main.omg](app/main.omg), then [session/session.omg](app/session/session.omg): acquire services, list the realm, refresh state, poll, dispatch input, render, and wait (with an optional 100-tick idle refresh to observe task exits after surface notices). Responsibilities:

- [Catalogue](app/catalogue/catalogue.omg): streams `ENTRIES` pages, resolves hidden roles, and lists visible items.
- [Input](app/session/input.omg): tracks pointer edges per channel and routes clicks to tasks, settings, confirmations, or tiles.
- [Actions](app/session/actions.omg): runs launch, copy, and close intents and handles replies; [Management](app/management.omg) ties force-stop confirmation to the observed task ticket and cancels on replacement.
- [Settings](app/settings/settings.omg): holds layout edits; [persistence](app/settings/persistence.omg) resolves `Matrix`, reads a pinned revision, rejects concurrent edits, reads back uncertain saves before retry, applies geometry separately, and reports dirty/uncertain drafts to owner `LOSS`.
- [Rendering](app/rendering/rendering.omg): updates retained surfaces and full images; [Images](app/rendering/images.omg) stages chunks and [pixels](app/rendering/pixels.omg) rasterizes tiles and panels. Epoch changes rebuild surfaces without losing app state.

The [policy map](policy/README.md) mirrors Rust's `chooser/policy/` and `chooser/session/` split, passing named values directly with no 128-word local policy packet (wire formats still decode at the session boundary).

## Native boundary and ownership

The [process reading path](process/README.md) separates app dispatch, service exchange, storage decoding, image ownership, and waiting over the [Omega user runtime](../../../platform/libraries/user-runtime/README.md). Transport handles stay in the process adapter while the app sees plain observations and emits commands; owner HEALTH/LOSS keeps answering during pending service calls.

`ENTRIES` returns up to 51 80-byte rows; the adapter checks bounds, metadata, and ascending cursors, copies those bytes, and releases the reader before resuming the app. The chooser collects up to 51 executable candidates while resolving named roles. `HEAD`/`READ` are inline, `COPY_TREE` sends a name, settings `PUBLISH` sends 104 bytes, and images stage in 4,080-byte chunks up to 64 KiB. No raw handles, PIDs, global locators, or devices reach app code. Existing grants cover settings panels with no kernel or matrix quota changes.

Retained [bridge/app/main.omg](bridge/app/main.omg) and [bridge/component/main.omg](bridge/component/main.omg) support host tests and Rust fixtures (`ChooserApp`, legacy packet, nine private pages). `rust-probes` selects the old Rust session for recovery/fault fixtures via [bridge/native/main.omg](bridge/native/main.omg), while [bridge policy entrance](bridge/policy/main.omg) decodes the temporary 128-word probe packet into the same Omega policy. Normal F5 uses neither Rust session.

## Verification

`cargo test --locked -p cathedral-chooser --lib` tests both compiled exports on Windows across startup/roles, paging, copy/launch, settings loss/reconciliation, concurrent edits, task switching before close, confirmation replacement, image epoch races, and attachment bounds. `tools/omega-user/chooser_test.py` tests the standalone binary against stalled/malformed peers, images, refresh, and budget refunds. QEMU acceptance covers F5 login, taskbar close, settings/lost-save recovery, cold boot, and four nested desktops ([the handoff](../../../../TASKS_RUST.md)).
