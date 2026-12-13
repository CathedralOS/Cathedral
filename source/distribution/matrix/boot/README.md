# Boot Matrix

The [desktop profile](../../profile.json) starts this program first. Follow
[native/main.omg](native/main.omg) into [process/main.omg](process/main.omg)
and the [supervision loop](process/session.omg).

- [Admission](process/admission/admission.omg) starts the display service,
  [user session](../../desktop/session/README.md) and physical input. A failed
  attempt must return its resources before another attempt.
- [Audio](process/audio.omg) starts the optional AC'97 driver and mixer.
  Only the driver receives the device grant.
- [Display](process/supervision/display.omg) and [input](process/supervision/input.omg)
  reconnect failed providers to the existing session when possible.
- [Session replacement](process/admission/reconnect.omg) handles the other
  direction. Boot Matrix keeps private [endpoint senders](../../../platform/libraries/user-runtime/ipc/handoff.omg)
  to the [compositor](../../../platform/services/display/process/compositor.omg),
  [input source](../../../platform/services/input/process/matrix.omg) and
  [mixer](../../../platform/services/audio/process/server.omg). Only Boot Matrix
  can give them new session endpoints. The session receives its normal launch
  arguments and has no access to the replacement channels.
- [Storage](process/storage/turn.omg) checks readiness before user selection
  and health afterwards. The [watchdog](process/storage/persistence.omg)
  retains its budget across sessions.
- [Sign-in](process/signin/turn.omg) dispatches the active interaction.
  The [picker](process/signin/picker.omg) waits for readiness,
  [handoff](process/signin/handoff.omg) switches to the selected user and
  [lock](process/signin/lock.omg) coordinates suspension and unlock.
- [Recovery](process/admission/recovery.omg) draws the terminal restart
  screen through a new display connection if the session retry is exhausted.

[Session state](process/lifetime.omg) names what must be cleared on replacement.
[Probe entries](probes/) select fault scenarios at build time. The ordinary
entry has no fault injection enabled. See the
[session failure contract](../../../../wiki/spec/human_surface/compositor_and_seat.md#boot-matrix-and-session-failure).
