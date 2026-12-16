# Boot Matrix and user session

[Distribution guide](index.md) · [Specification](../../spec/README.md)

## Boot Matrix

[Source](../../../source/distribution/matrix/boot/)

The [desktop profile](../../../source/distribution/profile.json) starts this program first. Follow
[native/main.omg](../../../source/distribution/matrix/boot/native/main.omg) into [process/main.omg](../../../source/distribution/matrix/boot/process/main.omg)
and the [supervision loop](../../../source/distribution/matrix/boot/process/session.omg).

- [Admission](../../../source/distribution/matrix/boot/process/admission/admission.omg) starts the display service,
  [user session](#user-session) and physical input. A failed
  attempt must return its resources before another attempt.
- [Audio](../../../source/distribution/matrix/boot/process/audio.omg) starts the optional AC'97 driver and mixer.
  Only the driver receives the device grant.
- [Display](../../../source/distribution/matrix/boot/process/supervision/display.omg) and [input](../../../source/distribution/matrix/boot/process/supervision/input.omg)
  reconnect failed providers to the existing session when possible.
- [Session replacement](../../../source/distribution/matrix/boot/process/admission/reconnect.omg) handles the other
  direction. Boot Matrix keeps private [endpoint senders](../../../source/platform/libraries/user-runtime/ipc/handoff.omg)
  to the [compositor](../../../source/platform/services/display/process/compositor.omg),
  [input source](../../../source/platform/services/input/process/matrix.omg) and
  [mixer](../../../source/platform/services/audio/process/server.omg). Only Boot Matrix
  can give them new session endpoints. The session receives its normal launch
  arguments and has no access to the replacement channels.
- [Storage](../../../source/distribution/matrix/boot/process/storage/turn.omg) checks readiness before user selection
  and health afterwards. The [watchdog](../../../source/distribution/matrix/boot/process/storage/persistence.omg)
  retains its budget across sessions.
- [Sign-in](../../../source/distribution/matrix/boot/process/signin/turn.omg) dispatches the active interaction.
  The [picker](../../../source/distribution/matrix/boot/process/signin/picker.omg) waits for readiness,
  [handoff](../../../source/distribution/matrix/boot/process/signin/handoff.omg) switches to the selected user and
  [lock](../../../source/distribution/matrix/boot/process/signin/lock.omg) coordinates suspension and unlock.
- [Recovery](../../../source/distribution/matrix/boot/process/admission/recovery.omg) draws the terminal restart
  screen through a new display connection if the session retry is exhausted.

[Session state](../../../source/distribution/matrix/boot/process/lifetime.omg) names what must be cleared on replacement.
[Probe entries](../../../source/distribution/matrix/boot/probes) select fault scenarios at build time. The ordinary
entry has no fault injection enabled. See the
[session failure contract](../../spec/human_surface/compositor_and_seat.md#boot-matrix-and-session-failure).

## User session

[Source](../../../source/distribution/desktop/session/)

[Boot Matrix](#boot-matrix) starts this service with display,
input and storage connections and optional playback setup. It holds the task
ticket and the owner connection. The [native build](../../../source/distribution/desktop/session/native/build.omg) selects
`UserSessionProvider` in the [shared process](../../../source/distribution/matrix/process/program/main.omg).

[Startup](../../../source/distribution/matrix/process/program/startup.omg) checks the supplied
connections. [Seat policy](../../../source/distribution/matrix/process/program/seat.omg) fixes two
slots. Slot zero presents the picker or protected UI. Slot one hosts the
selected user's Matrix at the full granted extent. The picker leaves when
the user takes over. The user's own Matrix manages apps and desktop chrome.

This service shares the Matrix process machinery for input, presentation,
storage and child lifetime. Installed and nested programs enter through the
[ordinary Matrix build](../../../source/distribution/matrix/native/build.omg) and choose their own layout.
The [trace build](../../../source/distribution/desktop/session/trace-storage/build.omg) keeps the session policy while
measuring storage latency.

## Live update notices

The [seat owner](../../../source/distribution/matrix/boot/process/activation.omg)
can submit an update notice through its control connection to the user
Matrix. It supplies an application slot, request ID, target version and
optional object. [Forwarding](../../../source/distribution/matrix/process/children/forward/updates.omg)
returns either a submission failure or the current child incarnation
without waiting for the application. A later status query matches the
request, incarnation, version and object before reporting a decision.

[Notes](../../../source/distribution/applications/notes/process/services/control.omg)
opts in on its owner connection. It defers activation until natural exit,
preserving the current document and draft. A notice never triggers a save
or a restart. [Offline installation](installation.md) publishes the next
launch reference without a running guest.

The [live probe](../../../source/distribution/matrix/boot/process/supervision/update_probe.omg)
offers a test version first to an empty slot and then to a running Notes
instance. It observes submission and deferral separately before allowing
the session suspension test to proceed.

## Protected desktop recovery

Hold either physical OS key for 150 ticks (about 1.5 seconds) while the
desktop is active. **Enter** or the **Return** button restores the current
desktop. **F2** displays a warning about unsaved work. **F3** on that
screen signs out, while **Enter** or **Cancel** returns without closing
the session. A hold alone never stops a program. The gesture cannot unlock
a locked session.

The [keyboard decoder](../../../source/platform/services/input/keyboard.omg)
keeps the two OS keys distinct. Neither belongs to the application key mask.
The [session's physical source](../../../source/distribution/matrix/process/connections/source.omg)
recognizes the controls before routing input. Its
[hold timer](../../../source/distribution/matrix/process/connections/seat_keys.omg)
uses the session clock, ignores repeat events and cancels on release, device
reset or disconnect. When the deadline passes the session gates slot one
before reporting the request to the Boot Matrix.

The [seat owner](../../../source/distribution/matrix/boot/process/signin/turn.omg)
uses the [protected slot](../../../source/distribution/matrix/boot/process/signin/lock.omg)
and the boot-bundled [recovery program](../../../source/distribution/desktop/recovery/process/recovery.omg).
Drawing and input stay with the session and its providers. The selected
user's Matrix has no role in opening, presenting or dismissing the card.
Only a confirmed sign out from this mode can stop the user subtree.
A failed card relaunches without carrying over a pending confirmation.

## Sign-in and launcher recovery

[Source](../../../source/distribution/desktop/recovery/)

[process/main.omg](../../../source/distribution/desktop/recovery/process/main.omg) enters [process/recovery.omg](../../../source/distribution/desktop/recovery/process/recovery.omg),
which orders local input, screen publication and owner control replies.
[process/screen.omg](../../../source/distribution/desktop/recovery/process/screen.omg) owns the retained card and button
geometry, and [process/pointers.omg](../../../source/distribution/desktop/recovery/process/pointers.omg) tracks per-stream
left-button press edges. [native/](../../../source/distribution/desktop/recovery/native/main.omg) builds the normal boot-bundled
ELF; [native-probes/](../../../source/distribution/desktop/recovery/native-probes/main.omg) enables the F7/F8 launcher-fallback
termination probes for harness tests.

The distribution profile bundles this executable in the boot catalogue. The
[startup owner](../../../source/distribution/matrix/process/realm/picker.omg)
runs it in root slot 0 when the stored picker cannot start or dies, and while
the storage provider starts. It receives a scoped service broker, local matrix
interaction and a wait-only notification, with no device grants, executable
catalogue or descendant budget. Control setup completes before service
acquisition. Drawing commands and immutable card images use one retained shared
interaction connection; there are no copied payload calls. The current
boot-catalogue grant still offers storage, but the owner never binds a realm to
it and this screen never acquires it. Launcher fallback admission offers only
interaction and explicitly verifies that storage acquisition is unavailable.

While storage opens, **STARTING...** has no active button. Clicking **TRY AGAIN**
after failure, or Enter with focus, sets one pending retry. On the
owner-only control stream, HEALTH returns that bit in word 1 and clears it;
LOSS returns nothing to lose. [process/protocol.omg](../../../source/distribution/desktop/recovery/process/protocol.omg)
defines STATUS for the owner to switch between starting and failed presentation.
The owner revokes the old input lease and grants a fresh one around that change,
so clicks made during readiness cannot become queued retries. The pending retry
bit is cleared too. This distribution-private use of HEALTH is read only while
the owner knows slot 0 contains this program. The screen cannot restart processes
or widen its own grants. A dead/stalled screen is not a retry.

The owner retains this screen through path lookup, then stops it before admitting
the real picker. Failed admission returns here. Retrying never creates names,
formats storage or repairs programs. Display/input/root startup must already
have succeeded. Storage opens asynchronously with a 3,000-tick readiness bound;
failure cancels/collects that exact task and retires its control endpoints.
An explicit retry funds one attempt, preserving the automatic restart counter.
