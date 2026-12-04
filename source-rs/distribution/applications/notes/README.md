# Private notes

The installed Notes editor lives in
[Omega Notes](../../../../source/distribution/applications/notes/README.md).
[main.rs](main.rs) declares scoped imports and calls the shared
[platform host](../../../platform/libraries/omega-app/README.md). Omega implements editor
behavior; Rust handles runtime transport and buffer ownership. The Rust session below
remains only for `rust-probes` fault, admission, producer, and render fixtures.

The [probe session](session/session.rs) opens owner control before acquiring shared
interaction and optional shared storage. Rendering, immutable images, cursor requests,
and input-directory reads share that interaction client; management-denial probes use
the separate connections. An acquired storage client moves into `Scope` without reopening
or resetting IDs. The probe manifest funds three shared connections, or four when the
disposable producer feature requests its separate connection. Ordinary Notes never
requests producer rights.

The [producer fixture](session/producer_probe.rs) acquires endpoints through the broker.
Its partial mode keeps only the send half and tries an early copied message to test
interrupted handoff, not a second transport. Its complete mode opens a shared producer
connection, verifies wrong-service, forged-group, and stale-grant refusals, then closes
it while interaction and storage keep working.

Press **F5**, choose a user, click **Notes** in its taskbar, and click the note to focus
it. The CLI equivalent is:

```powershell
python tools/boot-harness-rs/run.py --release --window
```

The [notes fixture](../../../../tools/boot-harness-rs/profiles/notes.json) runs two
instances with separate private roots, one inside a nested matrix, to test isolation and
recovery. Neither instance knows its screen position, siblings, disk provider, or root
diagnostics.

Type letters, digits, spaces, or Enter for a newline; Left/Right move the cursor and
Backspace deletes. **F1** saves. **F3** duplicates a saved note and switches to the copy;
**F4** switches to the next note. Green means the text matches confirmed storage, amber
means an unsaved draft, and red means storage needs reconciliation. On red, F1 reads
storage while keeping the draft; another F1 saves any remaining difference. **F2**
reloads and discards the draft only after a successful read; a failed read keeps the
draft. Duplicate and switch work only on a clean saved note.

**F6** toggles cursor hiding for pointers already delivered in that keyboard's local
input group. Input keeps working while hidden. Leaving the note restores the next
target's cursor setting; returning can reuse the note's setting. Stream cancellation or
view replacement resets it. The
[cursor client](../../../../source/distribution/applications/notes/app/session/cursors.omg)
uses only local aliases, even beneath nested matrices.

Below the text, a bar shows up to eight notes in the realm: dim for inactive notes and
bright for the current one.

Notes owns the **X** in the upper-right corner. A clean note closes immediately. Unsaved
work opens **SAVE / DISCARD / CANCEL** and pauses typing until resolved. Cancel keeps
the draft. Save closes only after a successful write (or reconciliation confirming the
draft); a failed save keeps the dialog and draft. Discard exits without saving. Normal
exit lets the matrix release surfaces, input, and the launch slot without a sibling-close
request.

When the owner withholds optional storage, Notes starts empty with a purple base and
**TEMP NO SAVE** instead of the note bar. X offers Discard/Cancel; F1 and F2 cannot save
or discard. The normal F5 launcher grants storage;
`desktop_test.py --service-imports undeclared` tests the no-storage case. A failing
storage service differs from an omitted grant: failed saves keep the reconciliation flow
above. After automatic recovery runs out, the launcher's **RETRY SAVES** lets the user
try one more provider restart.

Each note is one private object of up to 240 ASCII characters in the realm reported by
its storage binding. That limit is the editor's choice, not a storage cap. Notes cannot
tell a subtree from a full root or see anything outside its realm; on the desktop its
realm is its own program object, so notes live under the code that edits them. Notes
writes child documents and never modifies that root object. Split instead gives each
instance a separate Left/Right container. Duplicating uses the store's copy operation: a
new object points to the same content without reading, hashing, or rewriting text, and
editing one copy leaves the other unchanged. Shift, keyboard layouts, selection,
clipboard, and IME are not implemented; the diagnostic font draws uppercase glyphs.

## Follow execution

Start at [Omega main](../../../../source/distribution/applications/notes/app/main.omg),
then its session, document, storage, and rendering modules. Notes uses only
matrix-supplied services and validates document data before replacing a draft. The host
can drop the optional control link while wake and input keep working; kernel parent-death
teardown still removes the whole subtree.

The [Rust session](session/session.rs), [document](document.rs),
[closing](session/closing.rs), [storage](session/storage.rs), and [view](session/view.rs)
belong to the old fixture, not the installed app.

Storage IPC goes through the parent's
[storage coordinator](../../../distribution/matrix/service/parent/storage/storage.rs) to
the [object provider](../../../platform/services/storage/service.rs). The
[distribution supervisor](../../desktop/session/persistence/persistence.rs) handles
provider restarts and re-grants. Notes tracks only its local binding and optimistic
revision. Another app's new grant never revives this app's cached binding: the first
failed save keeps the draft, and F1 reconciles the new binding.

The Omega renderer publishes the same sealed 180x64 text image and three retained
decorations. The app host reserves nine private pages for opaque state and the packet,
and stages the 12-page text object in two chunks within existing app budgets. Bulk reads
are checked before mapping and released after copying into the packet. Matrix and display
reader budgets fund retained images at every hop. Background, close, and tab surfaces
stay retained; normal edits replace only the text bitmap. Detailed `trace-input` editor
markers stay in the Rust fixture; native transport supports `trace-storage`.

## Proofs

```powershell
python tools/boot-harness-rs/desktop_test.py
python tools/boot-harness-rs/matrix_database_test.py --release --notes
python tools/boot-harness-rs/matrix_database_test.py --release --notes-recovery
```

The desktop test types into F5 Notes, saves, duplicates, edits the copy, switches back,
cold-boots the same disposable disk, and verifies every glyph, status color, and bar
segment. An independent host model checks the retained records on a copy of the disk:
four installed programs, two notes sharing one manifest for the duplicated text, Colors'
color, exact heads, edges, history, and quota, and nothing in the ungranted root. The
notes fixtures drive two instances with physical key events across several lengths,
middle edits, draft discards, and focus isolation, then check exact text and status after
a cold boot. The recovery test stalls after the first commit before its reply; supervision
restores grants and F1 reconciles without an extra revision while the sibling keeps its
unsaved draft across binding replacement.

Normal F5 starts with a fresh disk. CLI boots without `--fresh` keep
`build/boot-harness-rs/cathedral-storage.raw`. The notes fixture keeps
`notes-storage.raw`. Killing QEMU does not simulate physical device-cache loss.

Live layout changes retire old drawing handles. The session keeps the document, cursor,
save uncertainty, and close dialog, rebuilding only its view. A drawing refusal triggers
a fresh VIEW check: a changed or revoked epoch lets Notes rebuild, while a refusal under
the same live epoch stays an error instead of looping. Input press tracking resets on
rebind. Chooser and Colors use the same rule. Normal Colors no longer runs adversarial
surface probes; those stay in its lab build.

`render-probes` selects the Rust fixture and enables two Notes-only yield gates in
[render_probe.rs](session/render_probe.rs). Settings' `--render-race` mode triggers each
gate before resizing to prove partial surface creation and interrupted bitmap publication
recover without reloading the document. The default desktop never enables these gates.

The view uses four surfaces in either mode: base, text, tabs/status, and close. Tabs are
one small bitmap, keeping persistence independent of surface budgets.
