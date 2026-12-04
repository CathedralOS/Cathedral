# Split: an ordinary nested matrix

From F5, enter a user and pick **Split** to run two persistent Notes windows side by
side. Click either to type; each owns its X and dirty-close dialog. Split's upper-right X
checks both children for unsaved drafts and shows **UNSAVED NOTES** until drafts are
saved, discarded, or closed. F1 saves either note across close and reboot, and outer
Settings can resize Split without restarting its Notes children.

**AUTO** starts a separate input participant: a yellow cursor appears over the right
note, types `bot`, and keeps moving. You can click and type in the left note at the same
time because each input group tracks its own selection. **STOP** or resizing ends the
run and removes its cursor; clicking AUTO starts a fresh run. F1 still saves either note.
This is a fixed demo script, not a general automation API.

**HIDE RIGHT / SHOW RIGHT** hides and restores the right note's surfaces. While hidden
during AUTO, the right note keeps editing without drawing, then shows the updated text
when restored. Hidden views ignore new pointer hits, while AUTO's already-selected
keyboard stream keeps delivering. The button appears when Split is at least 384 pixels
wide; hiding neither stops the app nor changes its dimensions (unlike stock taskbar
switching, which explicitly deactivates input).

**CAPTURE / CLEAR** starts and stops a viewer of the right note, able to capture fresh
frames even while hidden without raising it or altering input. Split supplies a 200x104
crop with the text area blacked out before pixels reach the viewer, previewed over the
left column. This fixed mask is a demo, not a privacy editor, and requires at least 512
pixels of width plus available capacity.

Start at [main.rs](main.rs), then [session/session.rs](session/session.rs): it acquires
interaction and storage services, launches children, handles upstream wakes, surveys loss
asynchronously, and dispatches verified requests.

- [Children](session/children/children.rs) reads `Notes` from Split's realm, checks its
  sealed import record, reserves two tasks, and starts them with interaction and separate
  scoped storage connections over sibling `Left` and `Right` realms. Neither child gets
  the parent realm, its sibling realm, devices, or child-launch rights; closing returns
  its reservation.
- [Storage](session/storage/storage.rs) refreshes the upstream binding, validates and
  stamps scopes with the same platform `Scopes` used by stock matrix, and runs one
  exchange at a time without blocking interaction. Attachments forward unmapped. Upstream
  binding changes invalidate child revisions, restoring grants only if the new realm
  matches. Transport timeout retires the stream without reusing late replies.
- [Rendering](session/rendering/rendering.rs) lays out two columns. Platform `World<4>`
  owns clipping, local handles, focus, and grant invalidation. Forwarding keeps sealed
  image readers unmapped; capture briefly maps source readers to rasterize a masked crop.
- [Producer lifecycle](session/producer/producer.rs) negotiates upstream capacity, starts
  the sealed [Producer program](../../../../source/distribution/applications/input-demo/native/main.omg) with an explicit input offer, and
  owns its cursor surface. [requests.rs](session/producer/requests.rs) verifies the
  broker and producer endpoints; the producer cannot draw or access storage. Two channels
  and a private group use the same routing rules as physical input, with slot 3 holding
  this non-rendering participant alongside two Notes.
  [Cursor rendering](session/producer/rendering.rs) tracks the producer's hover/capture
  target, while [inherited preferences](session/rendering/cursors.rs) propagate
  separately so hiding one pointer leaves others visible and active (Notes F6 toggles its
  keyboard group).
- [Capture lifecycle](session/capture/capture.rs) launches the viewer in slot 4, funds
  one pending output, requests a frame, and releases demand on completion or error.
  [requests.rs](session/capture/requests.rs) verifies broker and capture endpoints.
  [Raster integration](session/rendering/capture.rs) pins the local scene for one
  dispatch, masks it, and freezes the output before transfer. The viewer has no storage,
  input-production, or private-pixel rights; source/viewer loss or resize ends the demo.
- [Requests](session/requests.rs) separates owner control from child streams.
  [Loss](session/loss.rs) keeps serving children while surveying; missing or bad replies
  block close, and a timed-out control stream stays uncertain until that child exits so a
  late reply cannot authorize a later close.

Split imports no stock matrix code or desktop contracts (enforced by the layout checker).
It installs under the user realm with `Notes` beneath it, and both instances load that
same binary with independent drafts and saved notes.

Scope is intentionally limited: no dynamic app chooser, restart policy, or presentation
batches. Unsupported child requests fail. Losing parent transport ends the subtree; a
revoked view withdraws child views until re-granted. Read-only images stay shared across
hops, and capacity or transport errors do not yet have a full recovery UI.

`python tools/boot-harness-rs/desktop_test.py --nested` tests Split in F5: focus
isolation, cross-scope denial, dirty close, live resize, repeated teardown, and cold
boot. Host `World` tests separately cover parent revoke/regrant.

**DEEPER** checks both children for unsaved work, closes clean children, and launches
another Split under a `Nested` realm. Code copies by name as immutable content, and
missing `Notes`, `Left`, and `Right` subtrees copy atomically one by one. Interrupted
setup resumes by name without overwriting existing nested data, stays private until
launch, and creates snapshots rather than auto-updating installs. Reopening Split opens
the normal two notes; DEEPER reopens the nested workspace.

The desktop lends Split up to 16 surfaces (leaving room for siblings while funding AUTO
and CAPTURE). Split lends nine surfaces and two child slots to its nested Split, whose
own DEEPER reports **NO ROOM** while keeping live notes. Split requests 38
channel/notification allowances and four descendants (18 for two Notes, two for its own
interaction/storage, and five queues plus two notifications per side for each optional
child). Producer reserves 18 private and two reader pages; viewer reserves two private
and 34 reader pages, with capture output funded by Split until all readers drop it.
Before launching the viewer, Split requests any missing frames via `FUND`, keeping its
own load and private-page headroom; owner refusal leaves existing apps running and shows
CANNOT CAPTURE. Inner Split receives 122 private pages, reader pages (below), and 25
channel/notification allowances (no room for AUTO beside two Notes), covering two 41-page
Omega Notes, two 14-page headers during replacement, and mailbox writers, plus six reader
pages and two notifications per Notes. Ordinary desktop app grants cap at 168 private and
384 reader pages for descendant-capable apps (128 for leaves), set by distribution
policy. No child gets devices or ambient code/storage rights; each Notes creates its own
interaction and storage notifications on owner-supplied queues.

Split pre-enables shared child storage and keeps one persistent upstream storage Client
across local reads and forwarded child calls so request IDs never reset when a temporary
Scope drops. Forwarding yields on IPC lifetime, notification, storage, and attachment
deadlines, retiring on parent failure without replay. Broker and interaction share one
persistent `Services` client owned by Output. All eight child slots use shared transport
(two interaction, two storage, producer broker/data, capture broker/data); producer and
viewer each keep separate broker and service Clients. Capture dispatch briefly selects
the viewer's world slot then restores the broker slot before replying so transport
correlation stays exact. Input wakes use wait-only notifications with owner-held
signal/control rights. [Child control](session/children/control.rs) opens shared control
asynchronously while startup continues; LOSS uses exact transport IDs, leaving timed-out
children uncertain until exit without killing them or reusing late replies. Nested Split
and its stock owner also use shared control. Slot removal drops shared state before
closing leftover endpoints, tolerating only BAD_HANDLE on already-closed names.

Scope checks fold only after upstream containment proofs under one shared absolute
deadline (see [delegation contract](../../../platform/libraries/matrix/world/storage/README.md)),
lifting the packet depth cap without promising unbounded resources or uncached speed.

`Left` and `Right` use atomic named creation (content, edge, indexes, quota together),
resolving collisions by name and reconciling after transport errors on next launch.
`python tools/boot-harness-rs/desktop_test.py --deep --trace-storage` tests same-code
nesting, independent edits, dirty close, capacity refusal, teardown, and cold reboot.

`python tools/boot-harness-rs/desktop_test.py --participants --trace-storage` tests AUTO,
independent focus, confined cursor, repeated stop/start, resize revocation, saved edits,
and cold reopen. Custom cursors, suppression, participant discovery, and more than four
channels stay outside this demo.

`--participant-fault hold`, `disconnect`, and `pressure` use instrumented images to test
receiver retirement during held input, disconnect, and overflow during a three-second
stall—verifying another channel on the same app survives, the left app stays usable,
fresh input works after cancel, retired IDs never repeat, and cold-reopen edits match
(using logged flood/stall order rather than timing assumptions). Ordinary F5 excludes
these probes.

AUTO labels its channels `AUTO pointer` and `AUTO keys`, sent once before input while
events keep compact tags. Probes check both those labels and inherited
`Pointer`/`Keyboard` rows in the scoped directory; these are advisory labels, not
verified participant identities.

`python tools/boot-harness-rs/desktop_test.py --render-demand` uses disposable observers
to verify editing while Notes sees no frame demand, zero right-child publications during
that window, left-side editing, no pointer hits on hidden views, restored pixels,
relaunch, and cold text. Visibility replays per surface rather than atomically, and
capture demand/masks stay outside this check.

The manifest requests 43 channel/notification allowances and four descendants: each Notes
gets 42 private pages, seven reader pages, and three notifications (including control);
nested Split gets 122 private pages, reader pages for Notes code and both children plus
service links, and 25 channel/notification allowances, leaving the kernel's notification
handle cap unchanged. The deep test checks shared control for every leaf and nested Split
alongside visible close and persistence checks.
